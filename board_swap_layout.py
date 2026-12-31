"""Source-validated transitions projected onto the *destination* board cells.

No positioning claims are added: arrows resolve a unit replacement, not a
movement from a previous coordinate. Current OR units occupy either the same
cell or their exact explicitly declared reposition cell. All actual previous
OR selections are reconciled using alternative_next's validated transitions.
"""
from collections import defaultdict
from itertools import chain

def require(ok,msg):
 if not ok:raise ValueError(msg)

def plan(route,i,roles):
 st=route['stages'][i];m=route['_manifest'];ms=m['stages'][i]
 declared={u:(r,c)for u,r,c in st['board']}
 cells={p:[{'unit':u,'rank':1,'primary':u,'cell':p,'items':[],
            'moves':[],'gear':[]}]for u,p in declared.items()}
 options={x[0]['unit']:x[0]for x in cells.values()}
 for choice in st.get('feasibility',{}).get('slot_choices',[]):
  primary=choice['primary'];base=declared[primary]
  for rank,alt in enumerate(choice['alternatives'],2):
   p=tuple(alt.get('reposition',base));u=alt['unit']
   require(u not in options,'alternate duplicates board unit: '+u)
   row={'unit':u,'rank':rank,'primary':primary,'cell':p,'items':[],
        'moves':[],'gear':[],'condition':alt['condition']}
   if p!=base:row['reposition']=p
   cells.setdefault(p,[]).append(row);options[u]=row
 def append_unique(xs,item):
  if item not in xs:xs.append(item)
 # Equip actual primary/alternative holder only, using the source's ordered subset.
 for role,u in ms['item_holders'].items():
  options[u]['items']+=ms.get('_item_roles',{}).get(role,roles[role])
 for choice in st.get('feasibility',{}).get('slot_choices',[]):
  p=choice['primary']
  for alt in choice['alternatives']:
   for role,target in alt.get('role_redirects',{}).items():
    if target==alt['unit']:
     options[target]['items']+=ms.get('_item_roles',{}).get(role,roles[role])
 # A no-gear removal may be intentionally declared; another existing recipient
 # must be identified by its actual portrait and never shown as universally set.
 redirects=[]
 for choice in st.get('feasibility',{}).get('slot_choices',[]):
  for alt in choice['alternatives']:
   for role,target in alt.get('role_redirects',{}).items():
    if target not in (None,alt['unit']):
     redirects.append({'alt':alt['unit'],'target':target,'role':role})
 # Inbound canonical and all actual prior ORs to every current target variant.
 incoming=[] if not i else [p for p in route['_alternative_next']['all']
  if p['old']['id']==route['stages'][i-1]['id'] and p['target']['id']==st['id']]
 if i:require(bool(incoming),st['id']+' missing incoming transition')
 # Do not turn the mathematical cross-product into strategic downgrade advice.
 # An acquired previous OR which is now canonical must stay; if it is still
 # explicitly offered as an OR, continuing it is the visible path. Keep the
 # full machine-validated cross-product in the separate alternative_next receipt.
 total_incoming=len(incoming);suppressed=[];display=[]
 target_stage=route.get('_roster_stage',route.get('roster_stage',route['stages'][-1]['id']))
 core_i=next((j for j,stage in enumerate(route['stages'])if stage['id']==target_stage),len(route['stages'])-1)
 for row in incoming:
  old_alt=set(row['old']['aliases'].values());new_units=set(row['target']['board']);new_alias=row['target']['aliases']
  omitted=[]
  for u in old_alt&set(options)-new_units:
   opt=options[u];p=opt['primary'];chosen=new_alias.get(p,p)
   if u==p:
    # A previous highroll is now canonical. Its fallback is unnecessary.
    omitted.append(u)
   elif chosen!=p and options[chosen]['rank']>opt['rank']:
    omitted.append(u) # don't suggest a lower-ranked available OR
   elif chosen==p and i<core_i:
    # Before core completion the same natural highroll remains explicitly
    # offered; preserve it instead of reverting to the cheap baseline.
    omitted.append(u)
  if omitted:
   suppressed.append({'previous':list(row['old']['aliases'].values()),'next':list(new_alias.values()),'retain_available':sorted(omitted)})
  else:display.append(row)
 incoming=display
 removed=[];held_gear=[];coverage=[]
 for row in incoming:
  tr=row['transition'];old=row['old'];dest=row['target'];condition=tuple(old['aliases'].values())
  selection=tuple(dest['aliases'].values());target_set=set(dest['board'])
  for pair in tr['swaps']:
   a,b=pair['out'],pair['in'];require(b in options,st['id']+' swap target absent')
   append_unique(options[b]['moves'],('swap',a,condition));coverage.append(('swap',a,b,condition,selection))
  for b in tr['added']:
   append_unique(options[b]['moves'],('add',None,condition));coverage.append(('add',None,b,condition,selection))
  for b in tr['retained']:
   append_unique(options[b]['moves'],('retain',None,condition));coverage.append(('retain',None,b,condition,selection))
  for a in tr['removed']:
   append_unique(removed,(a,condition,selection));coverage.append(('remove',a,None,condition,selection))
  for q in tr['item_transfers']:
   a,b=q['from'],q['to'];role=q['role']
   coverage.append(('gear',a,b,role,condition,selection))
   if a is None:continue  # New gear appears with its destination, no departing holder.
   if b is None:
    append_unique(held_gear,(a,role,condition,selection));continue
   if any(s['out']==a and s['in']==b for s in tr['swaps']):continue
   append_unique(options[b]['gear'],(a,a in target_set,role,condition))
 # Every incoming unit action can be represented on its actual destination.
 for row in incoming:
  tr=row['transition'];old=tuple(row['old']['aliases'].values());new=tuple(row['target']['aliases'].values())
  for z in tr['swaps']:
   require(('swap',z['out'],old)in options[z['in']]['moves'],'missing visual swap')
  for z in tr['added']:
   require(('add',None,old)in options[z]['moves'],'missing visual addition')
  for z in tr['removed']:
   require((z,old,new)in removed,'missing visual removal')
  for z in tr['retained']:
   require(('retain',None,old)in options[z]['moves'],'missing visual retention')
  for q in tr['item_transfers']:
   a,b=q['from'],q['to'];role=q['role']
   if not a:continue
   if not b:require((a,role,old,new)in held_gear,'missing visual held gear');continue
   if any(s['out']==a and s['in']==b for s in tr['swaps']):continue
   require((a,a in row['target']['board'],role,old)in options[b]['gear'],'missing visual separate gear transfer')
 for pos,os in cells.items():
  require(1<=pos[0]<=4 and 1<=pos[1]<=7,'illegal visual cell')
  for opt in os:
   require(len(opt['items'])<=3,'visual gear overflow')
 return {'cells':cells,'options':options,'removed':removed,'held_gear':held_gear,
         'redirects':redirects,'coverage':coverage,'incoming_pairs':total_incoming,'visible_pairs':len(incoming),'suppressed_downgrades':suppressed}
