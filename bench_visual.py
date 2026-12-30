from pathlib import Path
import argparse,json,subprocess,sys,statistics,time
ap=argparse.ArgumentParser()
ap.add_argument('card')
ap.add_argument('--assets',action='append',required=True)
ap.add_argument('--pairs',type=int,default=5)
ap.add_argument('--report',required=True)
a=ap.parse_args()
cmd=[sys.executable,'-B','visual_card.py',a.card,'--cache','cache','--out','bench-result.png']
for x in a.assets:cmd+=['--assets',x]
def run(warm):
    start=time.perf_counter()
    p=subprocess.run(cmd+([] if warm else ['--no-cache']),check=True,capture_output=True,text=True)
    end=(time.perf_counter()-start)*1000
    d=json.loads(p.stdout);d['process_ms']=end
    assert d['cache_hit']==warm
    return d
# Prime once; same exact manifest, fixed scope, same PNG.
subprocess.run(cmd,check=True,capture_output=True,text=True)
pairs=[]
for i in range(a.pairs):
    d={}
    for warm in ([False,True] if i%2==0 else [True,False]):d['warm' if warm else 'cold']=run(warm)
    assert d['cold']['sha256']==d['warm']['sha256']
    pairs.append(d)
def p95(xs):
    return sorted(xs)[max(0,__import__('math').ceil(.95*len(xs))-1)]
c=statistics.median(x['cold']['process_ms'] for x in pairs);w=statistics.median(x['warm']['process_ms'] for x in pairs)
r={'pairs':pairs,'cold_p50_process_ms':c,'warm_p50_process_ms':w,'reduction_pct':100*(c-w)/c,'cold_p95_process_ms':p95([x['cold']['process_ms'] for x in pairs]),'warm_p95_process_ms':p95([x['warm']['process_ms'] for x in pairs]),'scope':'identical local card renderer process, cache disabled vs cache enabled; no source ingestion or chat'}
Path(a.report).write_text(json.dumps(r,indent=2))
print(json.dumps({k:v for k,v in r.items() if k!='pairs'}))
