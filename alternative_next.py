"""Deterministic next-stage transitions for every actually selected OR slot.

The canonical route remains authoritative. A selected alternative replaces a
primary (never duplicates an incoming unit). Preserve source-defined swaps if
both endpoints still change, and explicitly account for all remaining additions
and removals rather than inventing pairings. Item role redirections are declared,
not assumed identical for every alternative.
"""
from itertools import product
from collections import Counter
import transition_lint as lint

def require(x,message):
 if not x:raise ValueError(message)
def states(stage, manifest, role_items):
 slots=stage.get('feasibility',{}).get('slot_choices',[])
 solutions=[]
 for selection in product(*([None]+q['alternatives'] for q in slots)):
  selected={q['primary']:a for q,a in zip(slots,selection) if a}
  aliases={p:a['unit'] for p,a in selected.items()}
  coords=[[aliases.get(p,p),*selected.get(p,{}).get('reposition',[r,c])]for p,r,c in stage['board']]
  units=[x[0]for x in coords]
  require(len(units)==stage['level']==len(set(units)),stage['id']+' alternative duplicates unit')
  require(len(set(tuple(x[1:])for x in coords))==len(coords),stage['id']+' simultaneous alternatives overlap')
  holders=dict(manifest['item_holders'])
  for p,a in selected.items():
   own={role for role,u in manifest['item_holders'].items() if u==p}
   redirects=a.get('role_redirects',{})
   require(set(redirects)==own,stage['id']+' '+a['unit']+' needs explicit role_redirects for replaced holder: '+str(sorted(own)))
   for role,to in redirects.items():
    if to is None:holders.pop(role)
    else:
     require(to in units,stage['id']+' '+a['unit']+' gear redirect target is not fielded')
     holders[role]=to
  counts=Counter()
  for role,u in holders.items():
   counts[u]+=len(manifest.get('_item_roles',{}).get(role,role_items[role]))
  require(all(n<=3 for n in counts.values()),stage['id']+' alternate role redirects exceed 3 items')
  solutions.append({'id':stage['id'],'board':units,'coords':coords,'item_holders':holders,'aliases':aliases,'selected':selected})
 return solutions

def derivation(old,new,base):
 before,after=set(old['board']),set(new['board'])
 retained=[u for u in old['board']if u in after]
 out=[u for u in old['board']if u not in after]
 incoming=[u for u in new['board']if u not in before]
 swaps=[]
 def take(a,b):
  if a in out and b in incoming:
   swaps.append({'out':a,'in':b});out.remove(a);incoming.remove(b)
 old_alias,new_alias=old['aliases'],new['aliases']
 # Direct reconvergence of a temporary replacement where canonical next
 # wants the primary or another option in the same slot.
 for p,a in old_alias.items():
  if p in new_alias or p in after:take(a,new_alias.get(p,p))
 # Preserve existing source/base mapping after applying selected slot aliases.
 for row in base.get('swaps',[]):
  take(old_alias.get(row['out'],row['out']),new_alias.get(row['in'],row['in']))
 # A canonical retained unit might become a newly selected option.
 for p,a in new_alias.items():
  take(old_alias.get(p,p),a)
 roles=sorted(old['item_holders'].keys()|new['item_holders'].keys())
 transfers=[]
 for role in roles:
  a,b=old['item_holders'].get(role),new['item_holders'].get(role)
  if a!=b:
   t={'role':role,'from':a,'to':b}
   if a is not None and b is not None and a in after:t['method']='retained: remover or duplicate'
   transfers.append(t)
 tr={'from':old['id']+'-actual','to':new['id']+'-target','retained':retained,'swaps':swaps,'removed':out,'added':incoming,'item_transfers':transfers}
 a={'id':tr['from'],'board':old['board'],'item_holders':old['item_holders']}
 b={'id':tr['to'],'board':new['board'],'item_holders':new['item_holders']}
 lint.lint({'stages':[a,b],'transitions':[tr]})
 return tr

def route_plans(route, role_items):
 """All old/new selectable board pairs validated, visible choices compacted.

 Entire cartesian product is a complete machine-readable receipt. For each
 actual outgoing alternative selection, the picture shows canonical next and,
 when source explicitly offers the same choice at next stage, continuation.
 New independent choices can be applied at the target stage as declared.
 """
 stages=route['stages'];m=route['_manifest']
 options=[states(s,ms,role_items)for s,ms in zip(stages,m['stages'])]
 reports=[];visible={}
 for i,variants in enumerate(options):
  if i==len(options)-1:
   # Terminal alternative is conditional only, with explicit same-level return.
   canonical=variants[0]
   for old in variants[1:]:
    tr=derivation(old,canonical,{'swaps':[]})
    visible.setdefault(stages[i]['id'],[]).append({'kind':'terminal','old':old,'target':canonical,'transition':tr,'target_level':stages[i]['level']})
   continue
  target_variants=options[i+1];base=m['transitions'][i]
  for old in variants:
   rows=[]
   for new in target_variants:
    tr=derivation(old,new,base)
    row={'kind':'next','old':old,'target':new,'transition':tr,'target_level':stages[i+1]['level']}
    reports.append(row);rows.append(row)
   if old['aliases']:
    canonical=rows[0]
    matching=[r for r in rows[1:] if r['target']['aliases'] and all(old['aliases'].get(p)==a for p,a in r['target']['aliases'].items())]
    # If there is an explicitly available same choice next stage, expose the
    # most continuing choices first, then canonical as the fallback path.
    if matching:
     continuation=max(matching,key=lambda r:len(r['target']['aliases']))
     visible.setdefault(stages[i]['id'],[]).append(dict(continuation,kind='carry_forward'))
    visible.setdefault(stages[i]['id'],[]).append(dict(canonical,kind='rejoin_if_needed') if matching else canonical)
 return {'all':reports,'visible':visible}
