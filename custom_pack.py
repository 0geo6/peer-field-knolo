"""Build and independently verify a local Knolo image from a shared Peer Field JSON ledger.
No external agent calls, no publishing, no network after dependency installation.
Pass --license only if you have the right to use that license; scope is not consent.
"""
import argparse, json, os, pathlib, select, shutil, subprocess, tempfile, hashlib, sys
R=pathlib.Path(__file__).resolve().parent
BIN=R/'node_modules/.bin'
if not __debug__:raise RuntimeError("Run without Python optimization; verification assertions are required")
def save(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def call(home,tool,*args):
    p=subprocess.run([str(BIN/tool),*map(str,args)],env={**os.environ,'HOME':str(home)},capture_output=True,text=True,timeout=45)
    if p.returncode:raise RuntimeError(f'{tool} {args[0]} failed: {p.stderr[:900]} {p.stdout[:900]}')
    return json.loads(p.stdout)
def ledger_cli(action,path):
    p=subprocess.run(['node',str(R/'ledger-cli.js'),action,str(path)],capture_output=True,text=True,timeout=20)
    if p.returncode:raise ValueError(p.stderr.strip())
    return json.loads(p.stdout)
def normalize(path):return ledger_cli('shareable',path)
def query_token(n):return f'PFLEDGERNODE{n:03d}'
def filename(n):return f'event-{n:03d}'
def proof_check(out,home,build):
    ledger=normalize(out/'ledger.json')
    # The canonical saved ledger, state output and image are separate; no inference in receipts.
    assert load(out/'ledger.json')==ledger
    expected_states=ledger_cli('check',out/'ledger.json')
    if build:save(out/'states.json',expected_states)
    else:assert load(out/'states.json')==expected_states
    pack=out/'pack/skills.v5'; pin=sha(pack)
    verified=call(home,'knolo','verify',pack);assert verified['verified']
    root=verified['stateRoot'];cfg=home/'mount.json'
    call(home,'knolo','mount','add','sha256:'+pin,'--path',pack,'--policy',out/'pack/policy.json','--config',cfg,'--id','skills','--agent','receiver','--audit-dir',home/'audit')
    proc=subprocess.Popen([str(BIN/'knolo-mcp'),'--config',str(cfg)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env={**os.environ,'HOME':str(home)})
    ids=iter(range(1,10000));matches=[];ranges=0
    def send(v):proc.stdin.write(json.dumps(v)+'\n');proc.stdin.flush()
    def rpc(method,params):
        i=next(ids);send({'jsonrpc':'2.0','id':i,'method':method,'params':params})
        if not select.select([proc.stdout],[],[],20)[0]:raise RuntimeError('MCP response timeout')
        line=proc.stdout.readline()
        if not line:raise RuntimeError('MCP process ended')
        r=json.loads(line);assert r['id']==i and 'error' not in r,r
        return r['result']
    def tool(name,args):
        r=rpc('tools/call',{'name':name,'arguments':args})
        assert not r.get('isError'),r
        return r['structuredContent']
    try:
        rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'peer-field-custom-ledger','version':'1.0'}})
        send({'jsonrpc':'2.0','method':'notifications/initialized'})
        assert any(x['name']=='knolo_search' for x in rpc('tools/list',{})['tools'])
        for n,e in enumerate(ledger['events'],1):
            stem=filename(n);token=query_token(n);d=out/'evidence';bundle=d/(stem+'.receipt.json')
            if build:
                q=tool('knolo_search',{'query':token,'limit':6})
                assert len(q['receipts'])==1
                save(d/(stem+'.query.json'),q)
                call(home,'knolo','receipt','export',q['receipts'][0]['receiptId'],'--config',cfg,'--out',bundle,'--redact')
            q=load(d/(stem+'.query.json'))
            v=call(home,'knolo','receipt','verify',bundle,'--pack',pack)
            c=call(home,'knolo','receipt','cite',bundle,'--pack',pack)
            assert v['ok'] and v['byteSha256']==pin and v['stateRoot']==root
            assert c['pack']['byteSha256']==pin and c['pack']['stateRoot']==root
            rb=load(bundle)['receipt'];assert v['receiptId']==q['receipts'][0]['receiptId']==rb['receiptId']
            assert [{k:h[k] for k in ('objectId','start','end')} for h in q['hits']]==rb['returned']
            found=[]
            for h in q['hits']:
                a=tool('knolo_get',{k:h[k] for k in ('imageId','objectId','stateRoot','start','end')})
                assert a['content']==h['excerpt'] and a['objectId']==h['objectId'] and a['stateRoot']==root
                for line in a['content'].splitlines():
                    if line.startswith('EVENT_JSON='):found.append(json.loads(line.removeprefix('EVENT_JSON=')))
                ranges+=1
            assert found==[e],(e['id'],found)
            if build:save(d/(stem+'.verify.json'),v);save(d/(stem+'.cite.json'),c)
            else:assert v==load(d/(stem+'.verify.json')) and c==load(d/(stem+'.cite.json'))
            matches.append({'eventId':e['id'],'token':token,'receiptId':v['receiptId'],'bundleSha256':c['bundleSha256'],'ranges':len(q['hits'])})
    finally:proc.terminate();proc.wait(timeout=10)
    result={'sha256':pin,'stateRoot':root,'eventCount':len(matches),'liveRanges':ranges,'proof':matches,'scope':'Retrieval integrity only; ledger status is a separate deterministic evaluation'}
    if build:save(out/'manifest.json',result)
    else:assert result==load(out/'manifest.json')
    return result
def build(source,out,license):
    ledger=normalize(source)
    if out.exists():raise ValueError('Output already exists; choose a new path')
    if not out.parent.is_dir():raise ValueError('Output parent must exist')
    # Build in a temporary local directory. Move to the requested path only on complete success.
    with tempfile.TemporaryDirectory(prefix='peer-field-custom-',dir=out.parent) as td:
        t=pathlib.Path(td);pub=t/'pub';rec=t/'rec';result=t/'result'
        for d in (pub/'skills',pub/'managed',rec,result/'pack',result/'evidence'):d.mkdir(parents=True)
        save(result/'ledger.json',ledger)
        for n,e in enumerate(ledger['events'],1):
            name='ledger-'+filename(n);token=query_token(n);d=pub/'skills'/name;d.mkdir()
            raw=json.dumps(e,separators=(',',':'),ensure_ascii=False)
            (d/'SKILL.md').write_text(f'---\nname: {name}\ndescription: Peer Field ledger event {token}. Local synthetic or user-provided evidence; retrieval is not validation.\n---\n\n# {token}\n\nEVENT_JSON={raw}\n',encoding='utf-8')
        cfg=pub/'box.json'
        call(pub,'knolo-box','init','--config',cfg,'--skills',pub/'skills','--managed-skills',pub/'managed','--agent','publisher')
        call(pub,'knolo-box','build','--config',cfg)
        export=call(pub,'knolo-box','export','--config',cfg,'--out',t/'export','--license',license,'--scope','skills')
        assert export['ok'] and not export['findings'] and len(export['images'])==1 and export['images'][0]['scope']=='skills'
        for name in ('skills.v5','policy.json','pins.json'):shutil.copyfile(pub/'.knolo/box'/name,result/'pack'/name)
        assert sha(result/'pack/skills.v5')==sha(t/'export/skills.v5')
        export['images'][0]['path']='pack/skills.v5'
        save(result/'evidence/export.json',export)
        shutil.copytree(pub/'skills',result/'skills')
        m=proof_check(result,rec,True)
        if out.exists():raise ValueError("Output appeared during build; choose a new path")
        shutil.move(str(result),str(out))
    return m
def verify(out):
    with tempfile.TemporaryDirectory(prefix='peer-field-custom-check-') as td:
        return proof_check(out,pathlib.Path(td),False)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest='action',required=True)
    b=sub.add_parser('build');b.add_argument('source',type=pathlib.Path);b.add_argument('--out',type=pathlib.Path,required=True);b.add_argument('--license',required=True)
    v=sub.add_parser('verify');v.add_argument('output',type=pathlib.Path)
    a=ap.parse_args()
    try:
        m=build(a.source.resolve(),a.out.resolve(),a.license) if a.action=='build' else verify(a.output.resolve())
        print(json.dumps(m,indent=2))
    except (ValueError,RuntimeError,AssertionError) as e:
        print(f'Custom verification failed: {e}',file=sys.stderr);sys.exit(1)
if __name__=='__main__':main()
