"""Replay recorded responses through real local transport, not fresh AI reasoning."""
import json,subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parent; t=json.loads((r/'experiment3-results/trace.json').read_text());lines='\n'.join(json.dumps(x['command']) for x in t['journal'])+'\n'
# A replay in place removes stale receipt and image files from the previous run.
# Never run against the archival copy unless you intend to regenerate it.
import shutil
for folder in ('receipts','images'):
    p=r/'experiment3-results'/folder
    if p.exists(): shutil.rmtree(p)
subprocess.run([sys.executable,str(r/'experiment3.py')],input=lines,text=True,check=True)
