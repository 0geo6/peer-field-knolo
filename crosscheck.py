"""Independent structural oracle: graph closure + active equal-slot comparisons.
This does not call the JavaScript implementation for expected answers.
The CLI is called only as the implementation under test.
"""
import itertools,json,pathlib,subprocess,tempfile
R=pathlib.Path(__file__).resolve().parent
def record(id,v,kind='observation',metric='x',parents=(),supersedes=()):
    return dict(id=id,author='tester',context='crosscheck',metric=metric,kind=kind,value=v,scope='shared',parents=list(parents),supersedes=list(supersedes))
def make(events):return dict(format='peer-field-ledger-v1',events=events)
def oracle(data):
    events={e['id']:e for e in data['events']}
    replacements={i:{e['id'] for e in events.values() if i in e['supersedes']} for i in events}
    conflicts={i:set() for i in events}
    for (a,x),(b,y) in itertools.combinations(events.items(),2):
        if (x['kind']==y['kind']=='observation' and not replacements[a] and not replacements[b] and
            (x['context'],x['metric'])==(y['context'],y['metric']) and x['value']!=y['value']):
            conflicts[a].add(b);conflicts[b].add(a)
    answer={}
    for i,e in events.items():
        # Independent transitive closure (the app uses one topological pass).
        ancestors=set();queue=list(e['parents'])
        while queue:
            p=queue.pop()
            if p in ancestors:continue
            ancestors.add(p);queue.extend(events[p]['parents'])
        stale=sorted(p for p in ancestors if replacements[p]);blocked=sorted(p for p in ancestors if conflicts[p])
        # A direct superseded node still propagates causes through its historical parents.
        status='superseded' if replacements[i] else 'conflict' if conflicts[i] else 'stale' if stale else 'blocked' if blocked else 'current'
        answer[i]=dict(id=i,status=status,supersededBy=sorted(replacements[i]),conflictsWith=sorted(conflicts[i]),staleFrom=stale,blockedBy=blocked)
    return answer
def compare(path):
    data=json.loads(path.read_text())
    actual=json.loads(subprocess.check_output(['node',str(R/'ledger-cli.js'),'check',str(path)],text=True,timeout=10))
    expected=oracle(data)
    assert {e['id']:e for e in actual['states']}==expected,(path,actual,expected)
with tempfile.TemporaryDirectory(prefix='peer-field-oracle-') as td:
    p=pathlib.Path(td)
    count=0
    # 2^6 cases: agreement/conflict, independent slots, partial/full replacement,
    # branching and two-hop descendants. Derived values deliberately arbitrary:
    # lineage evaluation does not certify semantic truth.
    for x,y,alternative,correction,correct_b,diamond in itertools.product(range(2),repeat=6):
        events=[record('a',0),record('b',x),record('c',y,metric='y')]
        events+=[record('d',42,'derived','d',['a','c']),record('e',97,'derived','e',['b'])]
        events+=[record('f',9,'derived','f',['d','e'] if diamond else ['d'])]
        if alternative:events.append(record('alt',1,metric='y'))
        if correction:events.append(record('correct',1,supersedes=['a','b'] if correct_b else ['a']))
        path=p/f'case-{count}.json';path.write_text(json.dumps(make(events)));compare(path);count+=1
    for path in sorted((R/'fixtures').glob('*.json')):compare(path);count+=1
print(f'{count} independently computed ledger cases matched JavaScript CLI states and all root-cause IDs.')
# Separate arithmetic oracle for the two outcomes, no use of fixture recomputation functions.
v=json.loads((R/'fixtures/installation-corrected.json').read_text());m={e['id']:e['value'] for e in v['events']}
positive=[t for t in range(1,121) if t%10==0 and t%12==0]
assert positive[0]==m['ab-common-revised']==60
assert [(t,p) for t in range(1,60) for p in range(18) if t%10==0 and t%12==0 and (t-p)%18==0 and t>=p]==m['ab-plan-revised']==[]
v=json.loads((R/'fixtures/inventory-corrected.json').read_text());m={e['id']:e['value'] for e in v['events']}
assert m['available-revised']==9-7==2 and m['allocation-revised'] is False
print('Independent enumeration: installation first positive recurrence 60 s; no eligible event before 60 s. Inventory 2 available; four-unit allocation fails.')
