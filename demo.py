#!/usr/bin/env python3
"""Peer Field: local scripted experiment. Synthetic observations only."""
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
def event(i,author,metric,value,scope='shared',parents=()):
    return dict(id=i,author=author,subject='lamp-1',metric=metric,value=value,scope=scope,parents=list(parents))
def integrate(memory,e,source):
    if e['scope']!='shared': raise ValueError('not shareable')
    if e['id'] in memory:
        if memory[e['id']]['event']!=e: raise ValueError('same id, different contents')
        return False
    memory[e['id']]={'event':e,'source':source}; return True
def insight(memory):
    values={}
    for v in memory.values():
        e=v['event']
        if e['scope']=='shared' and e['metric'] in ('power_w','duration_h'):
            values.setdefault(e['metric'],set()).add(e['value'])
    if any(len(v)>1 for v in values.values()): return {'status':'conflict','metric_values':{k:sorted(v) for k,v in values.items()}}
    if set(values)!= {'power_w','duration_h'}:return {'status':'incomplete'}
    return {'status':'derived','energy_wh':next(iter(values['power_w']))*next(iter(values['duration_h']))}
def run_demo(out):
    checks=[]; stages=[]; transfers=[]; receipts=[]; procs=[]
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
                assert e['scope']=='shared'
                p=t/sender/(e['id']+'.txt'); p.write_text('FIELD_EVENT '+json.dumps(e,separators=(',',':'))+'\n')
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
                recovered=json.loads(hits[0]['snippet'][len('FIELD_EVENT '):])
                check(f'{e["id"]} bytes and roots match',sha(image)==sha(cache)==fields['sha256'].removeprefix('sha256-') and query['stateRoot']==built['stateRoot']==fields['stateRoot'])
                check(f'{e["id"]} receiver retrieved same observation',recovered==e)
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
            a,b={},{}
            origin=event('origin','collective','trial','lamp study')
            ae=event('a-power','A','power_w',2); be=event('b-time','B','duration_h',3)
            private=event('a-local','A','personal_note','fictional private note','private')
            for mem in [a,b]: integrate(mem,origin,{'peer':'origin'})
            integrate(a,ae,{'peer':'A','local':True}); integrate(b,be,{'peer':'B','local':True})
            a[private['id']]={'event':private,'source':{'peer':'A','local':True}}
            def snap(label):
                stages.append({'stage':label,'A':json.loads(json.dumps(list(a.values()))),'B':json.loads(json.dumps(list(b.values()))),'insight_A':insight(a),'insight_B':insight(b)})
            check('Neither peer can derive energy before exchange',insight(a)['status']==insight(b)['status']=='incomplete')
            snap('Independent discovery')
            e,source=ship('A','B',ae); integrate(b,e,source)
            check('B can derive energy after A→B',insight(b)=={'status':'derived','energy_wh':6} and insight(a)['status']=='incomplete')
            snap('A → B')
            e,source=ship('B','A',be); integrate(a,e,source)
            check('Both derive 6 Wh after reciprocal exchange',insight(a)==insight(b)=={'status':'derived','energy_wh':6})
            check('A retains local private event; B never receives it','a-local' in a and 'a-local' not in b)
            snap('B → A')
            # Repeat the exact verified event: no duplicate local memory, and no replacement.
            check('Replaying received event is idempotent',not integrate(a,e,source) and len(a)==4)
            # B creates a derived event based on the two independent parents. A receives the derivation
            # and checks it against its own evidence; the receipt is not itself a truth claim.
            derived=event('b-energy','B','energy_wh',6,parents=('a-power','b-time'))
            integrate(b,derived,{'peer':'B','local':True}); e,source=ship('B','A',derived)
            check('Derived event retains two parent references',set(e['parents'])=={'a-power','b-time'} and all(i in a for i in e['parents']))
            check('A independently recomputes received derived value',insight(a)['energy_wh']==e['value'])
            integrate(a,e,source); snap('Derived knowledge returns to A')
            # A synthetic contrary measurement is a new observation, not an overwrite.
            c=event('b-power-alt','B','power_w',3)
            integrate(b,c,{'peer':'B','local':True})
            e,source=ship('B','A',c); integrate(a,e,source)
            check('Conflicting observations stay visible; derived scalar withheld',insight(a)==insight(b)=={'status':'conflict','metric_values':{'power_w':[2,3],'duration_h':[3]}})
            check('Prior derived event retained as history, not current conclusion','b-energy' in a and 'b-energy' in b and insight(a)['status']=='conflict')
            snap('New measurement creates disagreement')
            result={'title':'Peer Field','transport':'Actual Knolo HTTPS peer exchange on loopback; scripted peers, synthetic data','stages':stages,'transfers':transfers,'checks':checks}
            dump(out/'trace.json',result)
            print(json.dumps({'checks':len(checks),'transfers':len(transfers),'insight_after_exchange':stages[2]['insight_A'],'conflict':stages[-1]['insight_A']},indent=2))
        finally:
            for p in procs:
                p.terminate()
            for p in procs:
                try: p.wait(timeout=5)
                except subprocess.TimeoutExpired: p.kill(); p.wait()
if __name__=='__main__':
    out=ROOT/'results'; out.mkdir(exist_ok=True)
    run_demo(out)
