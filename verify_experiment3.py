"""Independent deterministic verification of the recorded model claims and transport artifacts."""
from pathlib import Path
import json,hashlib,math,itertools
ROOT=Path(__file__).resolve().parent; OUT=ROOT/'experiment3-results'
t=json.loads((OUT/'trace.json').read_text()); events={e['id']:e for e in t['events']}; j=t['journal']
checks=[]
def check(name,ok):
 checks.append({'name':name,'passed':bool(ok)})
 if not ok: raise AssertionError(name)
def aligned(a,b,c,stop,phases):
 return sorted((x,p) for x in range(1,stop) for p in phases if x%a==0 and x%b==0 and x>=p and (x-p)%c==0)
check('All recorded transport assertions passed',len(t['checks'])==49 and all(v['passed'] for v in t['checks']))
check('13 matching image hashes and all receipts present',len(t['transfers'])==13 and all(hashlib.sha256((OUT/'images'/(x['transfer']+'.knolo')).read_bytes()).hexdigest()==x['sha256'] and (OUT/'receipts'/(x['receipt_id']+'.cbor')).exists() for x in t['transfers']))
check('Nine shared events, all parents exist',len(events)==9 and all(e['scope']=='shared' and all(p in events for p in e.get('parents',[])) for e in events.values()))
def visit(i,path=()):
 assert i not in path
 for p in events[i].get('parents',[]):visit(p,path+(i,))
for i in events:visit(i)
check('Lineage is acyclic',True)
# Check C's view at both generations and D's fresh view before inheritance.
c1=next(x for x in j if x['result'].get('transfer')=='04-A-C')
c2=next(x for x in j if x['result'].get('transfer')=='10-A-C')
d=next(x for x in j if x['result'].get('transfer')=='13-A-D')
before=j[j.index(d)-1]
check('C first saw only its seed observation and AB derived event',set(c1['knowledge']['C'])=={'c-reveal','ab-common'})
check('C never received raw A/B measurements or phase/stop constraints',set(c2['knowledge']['C'])=={'c-reveal','ab-common','c-triple','ab-plan'} and set(d['knowledge']['C'])=={'c-reveal','ab-common','c-triple','ab-plan','c-next'})
check('D starts empty and receives exactly the nine accumulated events',before['knowledge']['D']==[] and set(d['knowledge']['D'])==set(events) and set(d['result']['event_ids'])==set(events))
a,b,c=(events[i]['value'] for i in ('a-light','b-sound','c-reveal'))
check('Observed periodicity matches supplied samples',all(all(y-x==e['value'] for x,y in zip(e['samples'],e['samples'][1:])) for e in events.values() if 'samples' in e))
check('Gen 1 AB common recurrence',events['ab-common']['value']==math.lcm(a,b))
check('Gen 1 C triple recurrence',events['c-triple']['value']==math.lcm(a,b,c))
plan=aligned(a,b,c,60,range(18))
check('Gen 2 only eligible phase/time pairs are the reported plan',plan==[(24,6),(48,12)] and events['ab-plan']['value']==[60,*plan[0],*plan[1]])
next_aligned=aligned(a,b,c,145,[6])
check('Gen 2 C next event matches enumeration',next_aligned[:2]==[(24,6),(96,6)] and events['c-next']['value']==96)
variant=aligned(a,b,14,47,range(14)); unshifted=math.lcm(a,b,14)
D=next(x['command']['answer'] for x in j if x['command'].get('peer')=='D' and 'answer' in x['command'])
E=next(x['command']['answer'] for x in j if x['command'].get('peer')=='Control')
check('Fresh D solves changed variant, including new phase not in old plan',variant==[(24,10)] and D['status']=='solved' and (D['earliest_s'],D['phase_s'])==variant[0] and D['unshifted_s']==unshifted==168 and D['unshifted_before_stop'] is False)
check('D cites valid light and sound source events and invalidates old results',set(D['sources'])=={'a-light','b-sound','ab-common'} and all(i in D['superseded'] for i in ('c-triple','ab-plan','c-next')))
check('Fresh no-pack control abstains without inventing missing facts',E['status']=='insufficient' and E['earliest_s'] is None and E['phase_s'] is None and E['unshifted_s'] is None and E['sources']==[])
F=json.loads((OUT/'flat-control.json').read_text())['answer']
check('Fresh plain-summary control solves arithmetic but has no provenance', (F['earliest_s'],F['phase_s'],F['unshifted_s'],F['unshifted_before_stop'])==(24,10,168,False) and F['sources']==[] and F['status']=='insufficient')
result={'transport_checks':len(t['checks']),'validation_checks':checks,'first_plan':plan,'variant_plan':variant,'variant_unshifted':unshifted,'scope':'Deterministic check of synthetic values and recorded replies; not a new AI run'}
(OUT/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'transport_checks':len(t['checks']),'validation_checks':len(checks),'variant_plan':variant,'variant_unshifted':unshifted},indent=2))
