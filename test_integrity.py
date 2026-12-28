"""Negative control: a receipt for a valid image must reject altered bytes."""
import json, pathlib, subprocess, tempfile, os
R=pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(prefix='peer-field-integrity-') as td:
    tmp=pathlib.Path(td)
    image=bytearray((R/'pack/skills.v5').read_bytes())
    image[-1]^=1
    altered=tmp/'altered.v5';altered.write_bytes(image)
    for action in ('verify','cite'):
        p=subprocess.run([str(R/'node_modules/.bin/knolo'),'receipt',action,str(R/'evidence/ab-common.receipt.json'),'--pack',str(altered)],capture_output=True,text=True,env={**os.environ,'HOME':td},timeout=30)
        assert p.returncode!=0, (action,p.stdout)
        if action=='cite': assert not p.stdout.strip(), p.stdout
        print(action+': altered image rejected')
