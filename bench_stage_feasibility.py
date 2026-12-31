"""Compare invalid historical render work vs rejecting before any image, and overhead on a valid guide.
Not a speedup claim for equivalent correct outputs; old renderer did not detect these errors.
Usage: python bench_stage_feasibility.py --baseline REPO --historical DIR --candidate DIR --out receipt.json
"""
import argparse, json, subprocess, sys
from statistics import median
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--baseline',type=Path,required=True)
p.add_argument('--historical',type=Path,required=True)
p.add_argument('--candidate',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--repeats',type=int,default=3)
a=p.parse_args()
candidate_code=Path(__file__).resolve().parent
runner="""import sys, time, io, json; from pathlib import Path
import unified_guide as u
p=Path(sys.argv[1]); mode=sys.argv[2]; t=time.perf_counter_ns()
try:
 kw={'strict_feasibility':mode!='legacy'} if mode!='baseline' else {}
 g,assets,_=u.load(p,asset_root=p.parent.parent.parent,**kw)
 im=u.Guide(g,assets).render()
 im.save(io.BytesIO(),format='PNG',compress_level=4,optimize=False)
 result='rendered'
except ValueError as e:
 result='rejected'; reason=str(e)[:12000]
print(json.dumps({'ms':(time.perf_counter_ns()-t)/1e6,'result':result,'reason':locals().get('reason')}))
"""
def run(code,path,mode):
 r=subprocess.check_output([sys.executable,'-B','-c',runner,str(path.resolve()),mode],cwd=code)
 return json.loads(r)
out={'scope':'timings exclude Python import/startup; render includes PNG encode; fail-fast rejection is not equivalent valid-output speedup','invalid':{},'valid_overhead':{}}
for name in ('draven','mordekaiser'):
 path=a.historical/name/'guide.json'
 old,new=[],[]
 for _ in range(a.repeats):
  old.append(run(a.baseline,path,'baseline'));new.append(run(candidate_code,path,'strict'))
 assert all(x['result']=='rendered' for x in old),old
 assert all(x['result']=='rejected' for x in new),new
 out['invalid'][name]={'baseline_render_ms':[x['ms'] for x in old],'new_reject_ms':[x['ms'] for x in new],'baseline_median_ms':median(x['ms'] for x in old),'new_median_ms':median(x['ms'] for x in new),'rejection':new[0]['reason']}
for name in ('draven',):
 path=a.candidate/name/'guide.json'
 old,new=[],[]
 for i in range(a.repeats):
  if i%2: new.append(run(candidate_code,path,'strict'));old.append(run(candidate_code,path,'legacy'))
  else:old.append(run(candidate_code,path,'legacy'));new.append(run(candidate_code,path,'strict'))
 if all(x['result']=='rendered' for x in old+new):
  out['valid_overhead'][name]={'legacy_ms':[x['ms'] for x in old],'strict_ms':[x['ms'] for x in new],'legacy_median_ms':median(x['ms'] for x in old),'strict_median_ms':median(x['ms'] for x in new)}
 else:out['valid_overhead'][name]={'status':'candidate not settled','results':old+new}
a.out.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
