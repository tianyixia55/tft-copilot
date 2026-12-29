"""Offline fast-path timings in throwaway private storage; never imports real inquiries."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter_ns
import copilot
from proxy import quantile, utc


def stats(samples):
    return {"n":len(samples),"p50_ms":quantile(samples,.50),"p95_ms":quantile(samples,.95)}


def main():
    request={"op":"unlock","unit":"Taliyah","scope":copilot.SCOPE}
    payload=json.dumps(request)+'\n'; expected=copilot.ask(request)
    warm=[]; cold=[]; baseline=[]; root=Path(__file__).resolve().parent
    for _ in range(1000):
        t=perf_counter_ns(); result=copilot.ask(request); elapsed=(perf_counter_ns()-t)/1e6
        assert result==expected; warm.append(elapsed)
    with tempfile.TemporaryDirectory() as journal:
        for i in range(30):
            for args,samples in [(['copilot.py'],baseline),(['proxy.py','--dir',journal,'fast','--id',str(i),'--received-at',utc().isoformat()],cold)]:
                t=perf_counter_ns(); command=subprocess.run([sys.executable,'-B',*args],input=payload,text=True,capture_output=True,check=True,cwd=root); elapsed=(perf_counter_ns()-t)/1e6
                assert json.loads(command.stdout)==expected; samples.append(elapsed)
    print(json.dumps({'unit':'ms','warm_engine':stats(warm),'cold_engine_cli':stats(baseline),'cold_proxy_engine_with_journal':stats(cold)},indent=2))


if __name__=='__main__': main()
