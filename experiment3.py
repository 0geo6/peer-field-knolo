import base64, hashlib, json, socket, subprocess, tempfile, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CLI=ROOT/'node_modules/.bin/knolo'
def run(*args, **kw):
    p=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=30,**kw)
    if p.returncode: raise RuntimeError(p.stderr or p.stdout)
    return p.stdout.strip()
def knolo(*args): return run(CLI,*args)
def dump(path,obj): path.write_text(json.dumps(obj,indent=2)+'\n')
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0)); return s.getsockname()[1]
def run_experiment(out):
    checks=[]; transfers=[]; procs=[]; journal=[]; known={n:{} for n in 'ABCD'}
    def check(name,truth):
        assert truth,name
        checks.append({'name':name,'passed':True})
    with tempfile.TemporaryDirectory(prefix='peer-field-') as temp:
        t=Path(temp)
        ports={n:port() for n in 'ABCD'}
        while len(set(ports.values()))!=4: ports={n:port() for n in 'ABCD'}
        keys=[]
        for n in 'ABCD':
            (t/n).mkdir()
            run('openssl','genpkey','-algorithm','ED25519','-out',t/n/'identity.pem')
            run('openssl','pkey','-in',t/n/'identity.pem','-pubout','-outform','DER','-out',t/n/'pub.der')
            public=(t/n/'pub.der').read_bytes()[-32:]
            keys.append({'principal':n,'keyId':n+'-demo','publicKey':base64.b64encode(public).decode()})
        dump(t/'keyring.json',{'keys':keys}); dump(out/'public-keyring.json',{'keys':keys})
        run('openssl','req','-x509','-newkey','rsa:2048','-nodes','-sha256','-days','1','-subj','/CN=127.0.0.1','-addext','subjectAltName=IP:127.0.0.1','-keyout',t/'tls-key.pem','-out',t/'tls-cert.pem')
        for n in 'ABCD':
            peers=[p for p in 'ABCD' if p!=n]
            dump(t/n/'exchange.json',{'identity':{'principal':n,'keyId':n+'-demo','privateKeyPath':'identity.pem','keyringPath':'../keyring.json'},'listen':f'127.0.0.1:{ports[n]}','tls':{'key':'../tls-key.pem','cert':'../tls-cert.pem','ca':'../tls-cert.pem'},'store':'server-store','peers':{peer:{'principal':peer,'keyId':peer+'-demo','url':f'https://127.0.0.1:{ports[peer]}'} for peer in peers},'policy':{'receive':{'senders':peers,'kinds':['knowledge-image'],'maxBytes':1000000,'namespaces':[]},'adopt':'deny'}})
        try:
            for n in 'ABCD':
                p=subprocess.Popen([str(CLI),'exchange','serve','--config',str(t/n/'exchange.json'),'--home',str(t/n/'home')],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                procs.append(p)
                # No connection to any real service; wait for our own server to announce its bound address.
                import select
                ready,_,_=select.select([p.stdout],[],[],10)
                if not ready: raise RuntimeError('Local exchange server not ready')
                line=p.stdout.readline().strip()
                if not line.startswith('https://127.0.0.1:'): raise RuntimeError('Local exchange server could not start: '+line+' '+(p.stderr.read() if p.poll() is not None else ''))
            def emit(o): print(json.dumps(o,separators=(',',':')),flush=True)
            def record(cmd,result):
                journal.append({'command':cmd,'result':result,'knowledge':{n:list(known[n]) for n in known}})
                dump(out/'journal.json',journal)
            def put(n,e):
                assert e['scope']=='shared' and e['author']==n and e['id'] not in known[n]
                assert all(p in known[n] for p in e.get('parents',[])),(n,e)
                known[n][e['id']]=e
            def ship(sender,receiver,ids):
                assert ids and len(ids)==len(set(ids)) and sender!=receiver
                events=[known[sender][i] for i in ids]
                assert all(e['scope']=='shared' for e in events)
                num=len(transfers)+1; runid=f'{num:02d}-{sender}-{receiver}'
                mapping={'id':'i','author':'a','kind':'k','metric':'m','value':'v','scope':'s','samples':'x','parents':'p'}
                path=t/sender/runid; path.mkdir()
                sources=[]
                for e in events:
                    wire={v:e[k] for k,v in mapping.items() if k in e}
                    assert len(wire)==len(e)
                    p=path/(e['id']+'.txt'); p.write_text('FIELD_EVENT '+json.dumps(wire,separators=(',',':'))+'\n');sources.extend(['--source',p])
                image=path/(runid+'.knolo')
                built=json.loads(knolo('research','package','--question','F-17 controlled knowledge exchange','--agent',sender,'--out',image,*sources,'--json'))
                offer=knolo('exchange','offer',image,'--to',receiver,'--config',t/sender/'exchange.json')
                raw=knolo('exchange','pull',offer,'--from',sender,'--config',t/receiver/'exchange.json','--home',t/receiver/'home')
                fields=dict(line.split(': ',1) for line in raw.splitlines());cache=Path(fields['cache'])
                verify=knolo('exchange','inspect',fields['receipt'],'--home',t/receiver/'home','--config',t/receiver/'exchange.json')
                check(runid+' identical image and roots',sha(image)==sha(cache)==fields['sha256'].removeprefix('sha256-') and built['stateRoot']==fields['stateRoot'])
                check(runid+' receipt inspected',fields['stateRoot'] in verify and fields['sha256'] in verify and 'verification: verified' in verify)
                receipts=t/receiver/'home'/'exchange'/'receipts'
                if not receipts.exists(): receipts=t/receiver/'home'/'.knolo'/'exchange'/'receipts'
                for f in receipts.rglob('*'):
                    if f.is_file() and fields['receipt'].removeprefix('sha256-') in f.name:
                        (out/'receipts').mkdir(exist_ok=True);shutil.copyfile(f,out/'receipts'/f.name)
                recovered=[]; proof=[]
                for e in events:
                    query=json.loads(knolo('query',f'FROM chunk SEARCH "{e["id"]}" LIMIT 20','--pack',cache,'--json'))
                    hits=[x for x in query['hits'] if x['source']==e['id']+'.txt' and x['snippet'].startswith('FIELD_EVENT ')]
                    assert len(hits)==1,(e['id'],query['hits'])
                    rw=json.loads(hits[0]['snippet'][len('FIELD_EVENT '):])
                    rv={k:rw[v] for k,v in mapping.items() if v in rw}
                    check(runid+' '+e['id']+' retrieved exactly',rv==e and query['stateRoot']==built['stateRoot'])
                    if rv['id'] in known[receiver]: assert known[receiver][rv['id']]==rv
                    known[receiver][rv['id']]=rv;recovered.append(rv)
                    proof.append({'event_id':e['id'],'object_id':hits[0]['objectId'],'query_result_root':query['resultRoot']})
                (out/'images').mkdir(exist_ok=True);(out/'images'/(runid+'.knolo')).write_bytes(cache.read_bytes())
                result={'transfer':runid,'from':sender,'to':receiver,'event_ids':ids,'receipt_id':fields['receipt'],'offer_id':offer,'sha256':sha(cache),'state_root':built['stateRoot'],'inspection':verify,'recovered':recovered,'proof':proof}
                transfers.append(result);dump(out/'transfers.json',transfers);return result
            emit({'ready':True,'peers':list(known)})
            import sys
            for line in sys.stdin:
                cmd=json.loads(line);action=cmd['action']
                if action=='add':
                    for e in cmd['events']: put(cmd['peer'],e)
                    result={'added':[e['id'] for e in cmd['events']]}
                elif action=='ship':result=ship(cmd['from'],cmd['to'],cmd['ids'])
                elif action=='note': result={'recorded':True}
                elif action=='finish':
                    result={'transfers':len(transfers),'checks':len(checks)};record(cmd,result);dump(out/'trace.json',{'journal':journal,'transfers':transfers,'checks':checks,'events':list({k:v for m in known.values() for k,v in m.items()}.values()),'transport':'Actual local HTTPS Knolo transport with host-mediated model messages'});emit(result);break
                else: raise RuntimeError('Unknown action')
                record(cmd,result);emit(result)
        finally:
            for p in procs:
                p.terminate()
            for p in procs:
                try: p.wait(timeout=5)
                except subprocess.TimeoutExpired: p.kill(); p.wait()


if __name__=='__main__':
    out=ROOT/'experiment3-results';out.mkdir(exist_ok=True);run_experiment(out)
