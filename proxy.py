#!/usr/bin/env python3
"""Private inquiry latency journal + single-process batched TFT Copilot adapter (POSIX)."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import sys
from time import perf_counter_ns

PATHS = ('cache','engine','agent','agent+source','unknown')
KINDS = ('fact','unlock_plan','level7_vs8_strategy','level8_vs9_strategy','strategy','items','composition','other')
STAGES = ('routing','worker','retrieval','model','engine','engine_process','send')
OUTCOMES = ('sent','failed','cancelled')

def utc(s=None):
    if s is None: return datetime.now(timezone.utc)
    dt = datetime.fromisoformat(s.replace('Z', '+00:00'))
    if dt.tzinfo is None: raise ValueError('timestamp needs a UTC offset')
    return dt.astimezone(timezone.utc)

def key(s):
    if not s or len(s)>512: raise ValueError('invalid inquiry ID')
    return hashlib.sha256(s.encode()).hexdigest()[:32]

def enum(value, allowed):
    if value not in allowed: raise ValueError('unsupported label')
    return value

def positive(value):
    v = float(value)
    if v < 0 or not math.isfinite(v): raise ValueError('invalid duration')
    return v

def rows(directory, events=None):
    d = Path(directory).expanduser().resolve()
    if any((ancestor/'.git').exists() for ancestor in (d,*d.parents)): raise ValueError('keep telemetry outside source tree')
    if events is None and not d.exists(): return []
    d.mkdir(mode=0o700, parents=True, exist_ok=True)
    if d.stat().st_mode & 0o077: raise ValueError('private journal directory must have mode 0700')
    path=d/'events.jsonl'
    if events is None and not path.exists(): return []
    flags=(os.O_WRONLY|os.O_CREAT|os.O_APPEND if events is not None else os.O_RDONLY)|getattr(os,'O_NOFOLLOW',0)
    fd=os.open(path,flags,0o600)
    with os.fdopen(fd,'a' if events is not None else 'r',encoding='utf-8') as f:
        if not stat.S_ISREG(os.fstat(fd).st_mode) or os.fstat(fd).st_mode & 0o077: raise ValueError('journal must be private regular file')
        fcntl.flock(f, fcntl.LOCK_EX if events is not None else fcntl.LOCK_SH)
        if events is None: return [json.loads(line) for line in f if line.strip()]
        for e in events: f.write(json.dumps(e,separators=(',',':'),allow_nan=False)+'\n')
        f.flush(); os.fsync(fd)

def event(a,typ,at,**kwargs):
    return dict(id=key(a.id),event=typ,at=utc(at).isoformat(),**kwargs)

def begin(a): return event(a,'begin',a.received_at,category=enum(a.category,KINDS),path=enum(a.path,PATHS),sla_ms=positive(a.sla_ms))

def finish(a):
    extra={'outcome':enum(a.outcome,OUTCOMES)}
    if a.message_id: extra['message']=key(a.message_id)
    return event(a,'finish',a.at,**extra)

def elapsed(a,b): return round((utc(b)-utc(a)).total_seconds()*1000,3)

def quantile(xs,p): return sorted(xs)[max(0,math.ceil(p*len(xs))-1)] if xs else None

def report(es,now=None):
    now=utc(now).isoformat(); groups={}
    for e in es:
        group=groups.setdefault(e['id'],{'begins':[],'finishes':[],'ready':[],'spans':{}})
        if e['event'] in ('begin','finish','ready'): group[{'begin':'begins','finish':'finishes','ready':'ready'}[e['event']]].append(e)
        elif e['event']=='span': group['spans'].setdefault((e['stage'],e['token']),e)
    slow=[]; sent=[]; ready_samples=[]; layers=defaultdict(list); routes=defaultdict(list); counts=Counter(); paths=Counter(); incomplete=0
    for id,g in groups.items():
        if not g['begins']: incomplete+=1; continue
        b=min(g['begins'],key=lambda e:utc(e['at'])); valid=lambda es:[e for e in es if utc(e['at'])>=utc(b['at'])]
        ends=valid(g['finishes']); delivered=[e for e in ends if e['outcome']=='sent']; end=min(delivered or ends,key=lambda e:utc(e['at']),default=None)
        if len(ends)!=len(g['finishes']): counts['invalid_finish_timestamp']+=1
        status=end['outcome'] if end else 'pending'; counts[status]+=1
        ms=elapsed(b['at'],end['at'] if end else now)
        if status=='sent':
            sent.append(ms); routes[b['path']].append(ms)
        for s in g['spans'].values(): layers[s['stage']].append(s['ms'])
        rs=[e for e in valid(g['ready']) if end is None or utc(e['at'])<=utc(end['at'])]
        ready=min(rs,key=lambda e:utc(e['at']),default=None)
        if ready: ready_samples.append(elapsed(b['at'],ready['at']))
        if ms>=b['sla_ms']:
            paths[b['path']]+=1
            slow.append(dict(id=id,received_at=b['at'],end_at=end['at'] if end else None,outcome=status,category=b['category'],path=b['path'],elapsed_ms=ms,sla_ms=b['sla_ms'],ready_ms=elapsed(b['at'],ready['at']) if ready else None,spans=[{k:v for k,v in s.items() if k in ('stage','ms','status','route')} for s in g['spans'].values()]))
    def stats(xs): return dict(n=len(xs),p50_ms=quantile(xs,.5),p95_ms=quantile(xs,.95))
    return dict(ready=stats(ready_samples),measured_stages={k:stats(v) for k,v in layers.items()},sent_by_path={k:stats(v) for k,v in routes.items()},inquiries=len(groups)-incomplete,orphans=incomplete,outcomes=dict(counts),sent_n=len(sent),sent_p50_ms=quantile(sent,.5),sent_p95_ms=quantile(sent,.95),slow_n=len(slow),slow_by_path=dict(paths),slow=sorted(slow,key=lambda x:-x['elapsed_ms']))

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--dir',default=os.environ.get('TFT_COPILOT_TELEMETRY_DIR','~/.local/state/tft-copilot'))
    cmds=p.add_subparsers(dest='cmd',required=True)
    for name in ('begin','fast','ready','span','finish','record','report'):
        c=cmds.add_parser(name)
        if name!='report': c.add_argument('--id',required=True)
        if name in ('begin','fast','record'):
            c.add_argument('--received-at',required=True); c.add_argument('--category',choices=KINDS,default='other'); c.add_argument('--path',choices=PATHS,default='engine' if name=='fast' else 'unknown'); c.add_argument('--sla-ms',type=float,default=os.environ.get('TFT_COPILOT_SLOW_MS','5000'))
        if name in ('finish','record','ready','span'): c.add_argument('--at',required=name in ('finish','record'))
        if name in ('finish','record'):
            c.add_argument('--outcome',choices=OUTCOMES,required=True); c.add_argument('--message-id');
        if name=='record': c.add_argument('--ready-at')
        if name=='span':
            c.add_argument('--stage',choices=STAGES,required=True); c.add_argument('--token',required=True,help='opaque attempt ID (hashed)'); c.add_argument('--ms',type=float,required=True); c.add_argument('--status',choices=('ok','error'),required=True)
    a=p.parse_args(argv); write=lambda *events:rows(a.dir,events)
    if a.cmd=='report': print(json.dumps(report(rows(a.dir)),indent=2)); return
    if a.cmd=='begin': write(begin(a)); return
    if a.cmd=='ready': write(event(a,'ready',a.at)); return
    if a.cmd=='span': write(event(a,'span',a.at,stage=a.stage,token=key(a.token),ms=positive(a.ms),status=a.status)); return
    if a.cmd=='finish': write(finish(a)); return
    if a.cmd=='record':
        b=begin(a); f=finish(a)
        if elapsed(b['at'],f['at'])<0: raise ValueError('finish precedes receive')
        r=[event(a,'ready',a.ready_at)] if a.ready_at else []
        if r and not (utc(b['at'])<=utc(r[0]['at'])<=utc(f['at'])): raise ValueError('invalid answer ready time')
        write(b,*r,f); return
    write(begin(a)); t=perf_counter_ns(); status='error'; route='unknown'; token=os.urandom(16).hex()
    try:
        import copilot
        count=0; observed=set()
        for line in sys.stdin:
            q=json.loads(line); result=copilot.ask(q); observed.add(result.get('route','unknown')); count+=1
            print(json.dumps(result,ensure_ascii=False),flush=True)
        if not count: raise ValueError('empty engine input')
        route=next(iter(observed)) if len(observed)==1 else 'mixed'; status='ok'
    finally:
        write(event(a,'span',None,stage='engine',token=token,ms=round((perf_counter_ns()-t)/1e6,4),status=status,route=route if route in ('local','strategy','guide','verify','mixed') else 'unknown'))
        if status=='error': write(event(a,'finish',None,outcome='failed'))

if __name__=='__main__':
    try: main()
    except (OSError,ValueError,KeyError,TypeError,AttributeError,KeyboardInterrupt) as exc:
        print('proxy error: '+type(exc).__name__,file=sys.stderr); sys.exit(1)
