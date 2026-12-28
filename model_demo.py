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
def run_model(out):
    checks=[]; transfers=[]; procs=[]
    def check(name,truth):
        assert truth,name
        checks.append({'name':name,'passed':True})
    with tempfile.TemporaryDirectory(prefix='peer-field-') as temp:
        t=Path(temp)
        ports={'A':port(),'B':port()}
        while ports['A']==ports['B']: ports['B']=port()
        keys=[]
        for n in ['A','B']:
            (t/n).mkdir()
            run('openssl','genpkey','-algorithm','ED25519','-out',t/n/'identity.pem')
            run('openssl','pkey','-in',t/n/'identity.pem','-pubout','-outform','DER','-out',t/n/'pub.der')
            public=(t/n/'pub.der').read_bytes()[-32:]
            keys.append({'principal':n,'keyId':n+'-demo','publicKey':base64.b64encode(public).decode()})
        dump(t/'keyring.json',{'keys':keys}); dump(out/'public-keyring.json',{'keys':keys})
        run('openssl','req','-x509','-newkey','rsa:2048','-nodes','-sha256','-days','1','-subj','/CN=127.0.0.1','-addext','subjectAltName=IP:127.0.0.1','-keyout',t/'tls-key.pem','-out',t/'tls-cert.pem')
        for n,peer in [('A','B'),('B','A')]:
            dump(t/n/'exchange.json',{'identity':{'principal':n,'keyId':n+'-demo','privateKeyPath':'identity.pem','keyringPath':'../keyring.json'},'listen':f'127.0.0.1:{ports[n]}','tls':{'key':'../tls-key.pem','cert':'../tls-cert.pem','ca':'../tls-cert.pem'},'store':'server-store','peers':{peer:{'principal':peer,'keyId':peer+'-demo','url':f'https://127.0.0.1:{ports[peer]}'}},'policy':{'receive':{'senders':[peer],'kinds':['knowledge-image'],'maxBytes':1000000,'namespaces':[]},'adopt':'deny'}})
        try:
            for n in ['A','B']:
                p=subprocess.Popen([str(CLI),'exchange','serve','--config',str(t/n/'exchange.json'),'--home',str(t/n/'home')],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                procs.append(p)
                # No connection to any real service; wait for our own server to announce its bound address.
                import select
                ready,_,_=select.select([p.stdout],[],[],10)
                if not ready: raise RuntimeError('Local exchange server not ready')
                line=p.stdout.readline().strip()
                if not line.startswith('https://127.0.0.1:'): raise RuntimeError('Local exchange server could not start: '+line+' '+(p.stderr.read() if p.poll() is not None else ''))
            def ship(sender,receiver,e):
                assert e['scope']=='shared' and e['author']==sender and e['trial']=='T-903'
                mapping={'id':'id','author':'a','trial':'t','metric':'m','value':'v','scope':'s','parents':'p'}
                wire={v:e[k] for k,v in mapping.items() if k in e}
                p=t/sender/(e['id']+'.txt'); p.write_text('FIELD_EVENT '+json.dumps(wire,separators=(',',':'))+'\n')
                image=t/sender/(e['id']+'.knolo')
                built=json.loads(knolo('research','package','--question','Peer Field synthetic observation','--agent',sender,'--out',image,'--source',p,'--json'))
                offer=knolo('exchange','offer',image,'--to',receiver,'--config',t/sender/'exchange.json')
                raw=knolo('exchange','pull',offer,'--from',sender,'--config',t/receiver/'exchange.json','--home',t/receiver/'home')
                fields=dict(line.split(': ',1) for line in raw.splitlines())
                cache=Path(fields['cache'])
                verify=knolo('exchange','inspect',fields['receipt'],'--home',t/receiver/'home','--config',t/receiver/'exchange.json')
                query=json.loads(knolo('query',f'FROM chunk SEARCH "{e["id"]}" LIMIT 5','--pack',cache,'--json'))
                hits=[x for x in query['hits'] if x['snippet'].startswith('FIELD_EVENT ')]
                assert len(hits)==1
                received_wire=json.loads(hits[0]['snippet'][len('FIELD_EVENT '):])
                recovered={k:received_wire[v] for k,v in mapping.items() if v in received_wire}
                check(f'{e["id"]} bytes and roots match',sha(image)==sha(cache)==fields['sha256'].removeprefix('sha256-') and query['stateRoot']==built['stateRoot']==fields['stateRoot'])
                check(f'{e["id"]} receiver retrieved same observation',recovered=={k:e[k] for k in mapping if k in e})
                check(f'{e["id"]} receipt inspected',fields['stateRoot'] in verify and fields['sha256'] in verify and 'verification: verified' in verify)
                receipt_dir=t/receiver/'home'/'.knolo'/'exchange'/'receipts'
                if not receipt_dir.exists(): receipt_dir=t/receiver/'home'/'exchange'/'receipts'
                for receipt_file in receipt_dir.rglob('*'):
                    if receipt_file.is_file() and fields['receipt'].removeprefix('sha256-') in receipt_file.name:
                        (out/'receipts').mkdir(exist_ok=True); shutil.copyfile(receipt_file,out/'receipts'/receipt_file.name)
                transfer={'from':sender,'to':receiver,'event_id':e['id'],'offer_id':offer,'receipt_id':fields['receipt'],'sha256':sha(cache),'state_root':query['stateRoot'],'query_result_root':query['resultRoot'],'object_id':hits[0]['objectId'],'inspection':verify,'retrieved':recovered}
                transfers.append(transfer)
                # Only synthetic image bytes and redacted receipts are saved; no private keys or host paths.
                (out/'images').mkdir(exist_ok=True); (out/'images'/(e['id']+'.knolo')).write_bytes(cache.read_bytes())
                return recovered,{'peer':sender,'receipt_id':fields['receipt'],'image_sha256':sha(cache)}
            initial=json.loads((out/'initial.json').read_text())
            responses={}
            def step(name,sender,receiver,event):
                e,proof=ship(sender,receiver,event)
                print(json.dumps({'stage':name,'received':e,'proof':proof}),flush=True)
                return e
            def input_response(name):
                line=input()
                data=json.loads(line)
                responses[name]=data
                dump(out/'responses.json',responses)
                return data
            step('A-to-B','A','B',initial['A']['event'])
            derived=input_response('B-after-A')['event']
            check('B derives a 1.5 s projection lag with both parents',derived['value']==1.5 and set(derived['parents'])=={'a-projection','b-audio'})
            step('B-to-A','B','A',initial['B']['event'])
            a_response=input_response('A-after-B')
            check('A separately concludes projection lags sound by 1.5 seconds',a_response['lag_s']==1.5)
            step('derived-B-to-A','B','A',derived)
            final=input_response('A-after-derived')
            check('A verifies B derivation and notes evidence uncertainty',final['verified']==True and final['lag_s']==1.5)
            dump(out/'model-trace.json',{'initial':initial,'responses':responses,'transfers':transfers,'checks':checks,'transport':'Actual local Knolo HTTPS direct exchange; host-mediated host bridge between two separate conversational AI contexts; fictional measurements.'})
            print(json.dumps({'passed':len(checks),'transfers':len(transfers)}),flush=True)
        finally:
            for p in procs:
                p.terminate()
            for p in procs:
                try: p.wait(timeout=5)
                except subprocess.TimeoutExpired: p.kill(); p.wait()

if __name__=='__main__':
    run_model(ROOT/'model-results')
