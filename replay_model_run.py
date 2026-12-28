"""Reproduce local exchange of the recorded AI outputs, not fresh AI calls."""
import json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parent
data=json.loads((root/'model-results/responses.json').read_text())
lines='\n'.join(json.dumps(data[k]) for k in ('B-after-A','A-after-B','A-after-derived'))+'\n'
subprocess.run([sys.executable,str(root/'model_demo.py')],input=lines,text=True,check=True)
