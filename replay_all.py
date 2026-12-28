"""Replay all three experiments using fresh local Knolo instances, without overwriting archived run."""
import pathlib, tempfile, shutil, subprocess, sys, json
R=pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(prefix='peer-field-replay-') as td:
    target=pathlib.Path(td)
    for name in ('demo.py','model_demo.py','replay_model_run.py','experiment3.py','replay_experiment3.py','verify_experiment3.py'):
        shutil.copyfile(R/name,target/name)
    for name in ('results','model-results','experiment3-results'):
        shutil.copytree(R/name,target/name)
    (target/'node_modules').symlink_to(R/'node_modules',target_is_directory=True)
    for name in ('demo.py','replay_model_run.py','replay_experiment3.py','verify_experiment3.py'):
        p=subprocess.run([sys.executable,str(target/name)],capture_output=True,text=True,timeout=240)
        if p.returncode: raise RuntimeError(name+'\n'+p.stderr+'\n'+p.stdout[-3000:])
        print(name+' passed',flush=True)
    results=[]
    for name,key in [('results/trace.json','checks'),('model-results/model-trace.json','checks'),('experiment3-results/trace.json','checks')]:
        t=json.loads((target/name).read_text());results.append(len(t[key]))
        assert all(x['passed'] for x in t[key])
    assert results==[21,12,49],results
    v=json.loads((target/'experiment3-results/validation.json').read_text())
    assert len(v['validation_checks'])==16 and all(x['passed'] for x in v['validation_checks'])
    print(json.dumps({'scriptedTransportChecks':21,'modelTransportChecks':12,'inheritanceTransportChecks':49,'inheritanceSemanticChecks':16,'freshAIInference':False,'archivalRunPreserved':True},indent=2))
