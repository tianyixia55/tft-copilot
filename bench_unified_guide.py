"""Paired full uncached same-guide render benchmark; compares lossless PNG encoders.

No network, no cache, no real guide data committed. Paths are local inputs.
Only report actual pipeline time, not chat or evidence acquisition.
"""
import argparse, collections, hashlib, io, json, math, statistics, time
from pathlib import Path
from PIL import Image
import unified_guide as guide

def p95(xs):return sorted(xs)[math.ceil(.95*len(xs))-1]
def execute(path,optimize,level,asset_root):
    started=time.perf_counter()
    record,assets,_=guide.load(path,asset_root=asset_root)
    result=guide.Guide(record,assets).render()
    out=io.BytesIO()
    result.save(out,format='PNG',optimize=optimize,compress_level=level)
    duration=(time.perf_counter()-started)*1000
    b=out.getvalue()
    with Image.open(io.BytesIO(b)) as decoded:
        pixels=hashlib.sha256(decoded.convert('RGB').tobytes()).hexdigest()
        size=decoded.size
    return {'ms':duration,'bytes':len(b),'pixel_sha256':pixels,'size':size,'png_sha256':hashlib.sha256(b).hexdigest()}

def run(paths,pairs,level,asset_root):
    report=[]
    for path in paths:
        execute(path,True,9,asset_root);execute(path,False,level,asset_root) # symmetrical warm-up, not samples
        timings=[]
        for i in range(pairs):
            result={}
            for baseline in ([True,False] if i%2==0 else [False,True]):
                result['before' if baseline else 'after']=execute(path,baseline,9 if baseline else level,asset_root)
            assert result['before']['pixel_sha256']==result['after']['pixel_sha256'] and result['before']['size']==result['after']['size']
            timings.append(result)
        before=[x['before']['ms'] for x in timings];after=[x['after']['ms'] for x in timings]
        b50,a50=statistics.median(before),statistics.median(after)
        b95,a95=p95(before),p95(after)
        ratios=[x['after']['bytes']/x['before']['bytes'] for x in timings]
        deterministic=len({x['after']['png_sha256'] for x in timings})==1
        size_gate=max(ratios)<=1.30 and max(x['after']['bytes'] for x in timings)<=5*1024*1024
        gate=(deterministic and size_gate and b50-a50>=10 and b95-a95>=10 and a50<=.7*b50 and a95<=.7*b95)
        report.append({'fixture':path.parent.name+'/' +path.name,'before_p50_ms':b50,'after_p50_ms':a50,'before_p95_ms':b95,'after_p95_ms':a95,'p50_reduction_pct':100*(1-a50/b50),'p95_reduction_pct':100*(1-a95/b95),'max_size_ratio':max(ratios),'timings':timings,'pixel_equivalence':True,'byte_determinism':deterministic,'size_gate':size_gate,'performance_gate':gate})
    return {'scope':'same normalized guide, assets, renderer, uncached validation+draw+lossless-encode; excludes evidence ingestion/chat/delivery','pairs_per_fixture':pairs,'after_png_level':level,'all_performance_gates_pass':all(r['performance_gate'] for r in report),'fixtures':report}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--guide',type=Path,action='append',required=True)
    p.add_argument('--asset-root',type=Path)
    p.add_argument('--pairs',type=int,default=10)
    p.add_argument('--level',type=int,choices=range(10),default=6)
    p.add_argument('--report',type=Path,required=True)
    a=p.parse_args()
    if a.pairs<2: p.error('at least two paired observations')
    r=run([x.resolve() for x in a.guide],a.pairs,a.level,a.asset_root)
    a.report.write_text(json.dumps(r,indent=2))
    print(json.dumps({**r,'fixtures':[{k:v for k,v in x.items() if k!='timings'} for x in r['fixtures']]},indent=2))
if __name__=='__main__':main()
