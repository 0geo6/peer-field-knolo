"""Local-only pack/retrieval verification. No model calls. --build regenerates portable receipts."""
import argparse, hashlib, json, os, pathlib, select, shutil, subprocess, tempfile
R=pathlib.Path(__file__).resolve().parent
BIN=R/'node_modules/.bin'
def load(p): return json.loads(p.read_text())
def save(p,v): p.write_text(json.dumps(v,indent=2)+'\n')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def cmd(home,bin,*args):
    p=subprocess.run([str(BIN/bin),*map(str,args)],env={**os.environ,'HOME':str(home)},text=True,capture_output=True,timeout=45)
    if p.returncode: raise RuntimeError(f'{bin}: {p.stderr} {p.stdout}')
    return json.loads(p.stdout)
def events():
    tr=load(R/'experiment3-results/trace.json')
    d=next(x for x in tr['transfers'] if x['transfer']=='13-A-D')
    assert d['recovered']==tr['events']
    return d['recovered'],d
def token(e): return 'PFNODE'+e['id'].replace('-','').upper()
def fetch_event(sc,event):
    matches=[]
    for h in sc['hits']:
        for line in h['excerpt'].splitlines():
            if line.startswith('EVENT_JSON='):
                v=json.loads(line.removeprefix('EVENT_JSON='))
                if v['id']==event['id']: matches.append(v)
    assert matches==[event],(event['id'],matches)
def run(build=False):
    ev,d=events()
    with tempfile.TemporaryDirectory(prefix='peer-field-verify-') as td:
        tmp=pathlib.Path(td); pub=tmp/'pub'; rec=tmp/'rec';pub.mkdir();rec.mkdir()
        if build:
            (pub/'managed').mkdir()
            shutil.copytree(R/'skills',pub/'skills')
            cfg=pub/'box.json'
            cmd(pub,'knolo-box','init','--config',cfg,'--skills',pub/'skills','--managed-skills',pub/'managed','--agent','publisher')
            cmd(pub,'knolo-box','build','--config',cfg)
            export=cmd(pub,'knolo-box','export','--config',cfg,'--out',tmp/'export','--license','Apache-2.0','--scope','skills')
            assert export['ok'] and not export['findings'] and len(export['images'])==1
            for name in ('skills.v5','policy.json','pins.json'): shutil.copyfile(pub/'.knolo/box'/name,R/'pack'/name)
            assert sha(R/'pack/skills.v5')==sha(tmp/'export/skills.v5')
            export['images'][0]['path']='pack/skills.v5'
            save(R/'evidence/export.json',export)
        image=R/'pack/skills.v5'; pin=sha(image)
        verified=cmd(rec,'knolo','verify',image); assert verified['verified']
        root=verified['stateRoot']
        if build:save(R/'evidence/pin.json',{'sha256':pin,'stateRoot':root,'license':'Apache-2.0'})
        else:assert load(R/'evidence/pin.json')=={'sha256':pin,'stateRoot':root,'license':'Apache-2.0'}
        # Verify the archived inherited image directly, using its own Knolo pin, then re-query all nine events.
        inherited=R/'experiment3-results/images/13-A-D.knolo'
        assert sha(inherited)==d['sha256']
        assert cmd(rec,'knolo','verify',inherited)['stateRoot']==d['state_root']
        mapping={'id':'i','author':'a','kind':'k','metric':'m','value':'v','scope':'s','samples':'x','parents':'p'}
        for e in ev:
            q=cmd(rec,'knolo','query',f'FROM chunk SEARCH "{e["id"]}" LIMIT 20','--pack',inherited,'--json')
            h=[x for x in q['hits'] if x['source']==e['id']+'.txt' and x['snippet'].startswith('FIELD_EVENT ')]
            assert len(h)==1
            wire=json.loads(h[0]['snippet'][12:])
            assert {k:wire[v] for k,v in mapping.items() if v in wire}==e
        cfg=rec/'mount.json'; cmd(rec,'knolo','mount','add','sha256:'+pin,'--path',image,'--policy',R/'pack/policy.json','--config',cfg,'--id','skills','--agent','receiver','--audit-dir',rec/'audit')
        p=subprocess.Popen([str(BIN/'knolo-mcp'),'--config',str(cfg)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env={**os.environ,'HOME':str(rec)})
        ids=iter(range(1,100)); proof=[]; count=0
        def send(v):p.stdin.write(json.dumps(v)+'\n');p.stdin.flush()
        def call(method,params):
            i=next(ids);send({'jsonrpc':'2.0','id':i,'method':method,'params':params})
            if not select.select([p.stdout],[],[],20)[0]:raise RuntimeError('MCP timeout')
            v=json.loads(p.stdout.readline());assert v['id']==i and 'error' not in v,v
            return v['result']
        def tool(name,args):
            x=call('tools/call',{'name':name,'arguments':args});assert not x.get('isError'),x
            return x['structuredContent']
        try:
            init=call('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'peer-field-reviewer','version':'1.0'}})
            send({'jsonrpc':'2.0','method':'notifications/initialized'})
            assert any(t['name']=='knolo_search' for t in call('tools/list',{})['tools'])
            for e in ev+[{'id':'handoff'}]:
                eid=e['id']; query='PFHANDOFF' if eid=='handoff' else token(e)
                out=R/'evidence'; bundle=out/(eid+'.receipt.json')
                if build:
                    sc=tool('knolo_search',{'query':query,'limit':6});save(out/(eid+'.query.json'),sc)
                    rid=sc['receipts'][0]['receiptId']
                    cmd(rec,'knolo','receipt','export',rid,'--config',cfg,'--out',bundle,'--redact')
                sc=load(out/(eid+'.query.json'))
                v=cmd(rec,'knolo','receipt','verify',bundle,'--pack',image)
                c=cmd(rec,'knolo','receipt','cite',bundle,'--pack',image)
                assert v['ok'] and v['byteSha256']==pin and v['stateRoot']==root
                assert c['pack']['byteSha256']==pin and c['pack']['stateRoot']==root
                assert v['receiptId']==sc['receipts'][0]['receiptId']==load(bundle)['receipt']['receiptId']
                assert [{k:h[k] for k in ('objectId','start','end')} for h in sc['hits']]==load(bundle)['receipt']['returned']
                checked=[]
                for h in sc['hits']:
                    r=tool('knolo_get',{k:h[k] for k in ('imageId','objectId','stateRoot','start','end')})
                    assert r['content']==h['excerpt'] and r['objectId']==h['objectId'] and r['stateRoot']==root
                    checked.append({'excerpt':r['content']});count+=1
                if eid=='handoff':assert any('PFHANDOFF' in h['excerpt'] and 'abstain' in h['excerpt'] for h in checked)
                else:fetch_event({'hits':checked},e)
                if build:save(out/(eid+'.verify.json'),v);save(out/(eid+'.cite.json'),c)
                else:assert v==load(out/(eid+'.verify.json')) and c==load(out/(eid+'.cite.json'))
                proof.append({'id':eid,'query':query,'receiptId':v['receiptId'],'bundleSha256':c['bundleSha256'],'verifiedRanges':len(checked)})
        finally:p.terminate();p.wait(timeout=10)
    result={'pin':pin,'stateRoot':root,'inheritedImageSha256':d['sha256'],'inheritedStateRoot':d['state_root'],'eventsRequeried':len(ev),'receiptBundles':len(proof),'liveRanges':count,'proof':proof}
    if build:save(R/'evidence/manifest.json',result)
    else:assert result==load(R/'evidence/manifest.json')
    print(json.dumps(result,indent=2))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--build',action='store_true');run(ap.parse_args().build)
