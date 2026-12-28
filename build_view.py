"""Generate a self-contained browser replay from archived synthetic experiment evidence."""
import json
from pathlib import Path
R=Path(__file__).resolve().parent
def read(p):return json.loads((R/p).read_text())
t=read('experiment3-results/trace.json'); f=read('experiment3-results/flat-control.json');m=read('evidence/manifest.json')
# Each source in the graph is recovered from the archived exchange, not a made-up UI fixture.
assert t['events']==next(x['recovered'] for x in t['transfers'] if x['transfer']=='13-A-D')
d=next(x['command'] for x in t['journal'] if x['command'].get('peer')=='D' and 'answer' in x['command'])
c=next(x['command'] for x in t['journal'] if x['command'].get('peer')=='Control')
data={'events':t['events'],'journal':t['journal'],'transfers':t['transfers'],'flat':f,'D':d,'control':c,
      'proof':m,'checks':read('experiment3-results/validation.json'),
      'receipts':{p['id']:{'verify':read('evidence/'+p['id']+'.verify.json'),'cite':read('evidence/'+p['id']+'.cite.json')} for p in m['proof']},
      'foundation1':{'stages':[{'stage':s['stage'],'A':s['insight_A'],'B':s['insight_B']} for s in read('results/trace.json')['stages']],'checks':len(read('results/trace.json')['checks'])},
      'foundation2':{'initial':read('model-results/model-trace.json')['initial'],'responses':read('model-results/model-trace.json')['responses'],'checks':len(read('model-results/model-trace.json')['checks'])}}
(R/'visual/data.js').write_text('window.FIELD='+json.dumps(data,separators=(',',':'),ensure_ascii=True)+';\n')
