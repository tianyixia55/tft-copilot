"""Canonical item-slot projection; alternatives require an exact one-slot witness."""
from collections import Counter
import re

def require(ok,msg):
 if not ok:raise ValueError(msg)

def validate(g):
 roles=g['role_items']; declared=g.get('role_item_options',{})
 require(set(declared)<=set(roles),'unknown equipment role')
 sources={s['url'] for s in g['sources']}; needed=set()
 for role,slots in declared.items():
  require([s['primary'] for s in slots]==roles[role],f'{role}: equipment slot primaries/order mismatch with final role_items')
  ranks=[s['rank'] for s in slots]
  require(ranks and ranks[0]==1 and all(b in (a,a+1) for a,b in zip(ranks,ranks[1:])),f'{role}: invalid equipment priority')
  for i,slot in enumerate(slots):
   seen=set()
   for alt in slot.get('alternatives',[]):
    item=alt['item']; holders=alt['holders']
    require(item!=slot['primary'] and item not in seen,f'{role} slot {i+1}: duplicate or primary alternative')
    require(alt['source'] in sources,f'{role} slot {i+1}: alternative source not listed')
    require(bool(holders) and set(holders)<=set(g['units']),f'{role} slot {i+1}: unknown or missing alternative holder')
    expect=list(roles[role]);expect[i]=item
    require(Counter(alt['build'])==Counter(expect),f'{role} slot {i+1}: evidence build is not a single-slot replacement')
    seen.add(item);needed.add(item)
  # The same backup across different slots can create contradictory double builds;
  # allow neither unless the primary build explicitly contains a duplicate item.
  all_alt=[a['item'] for s in slots for a in s.get('alternatives',[])]
  require(len(all_alt)==len(set(all_alt)),f'{role}: alternative repeated across slots')
 canon={i for items in roles.values() for i in items}|needed
 for p in g.get('panels',[]):
  require(not re.search(r'裝備|坦裝|護盾裝|配裝|equipment|item build|gear',p['title'],re.I),'legacy standalone equipment panel: '+p['title'])
  for row in p['rows']:
   require(not (set(row.get('icons',[]))&canon),'standalone equipment recommendation outside portrait slots: '+p['title'])
 return needed

def validate_panel_assets(g,asset_records):
 for p in g.get('panels',[]):
  for row in p['rows']:
   for icon in row.get('icons',[]):
    src=asset_records[icon].get('source','').lower()
    require('/items/' not in src and '/item/' not in src,'standalone equipment icon outside portrait slots: '+icon)

def project(g,role,selected,holder):
 core=g['role_items'][role]
 slots=g.get('role_item_options',{}).get(role,[{'primary':x,'rank':i+1} for i,x in enumerate(core)])
 cursor=0;out=[]
 for item in selected:
  while cursor<len(core) and core[cursor]!=item:cursor+=1
  require(cursor<len(core),f'{role}: selected item has no canonical slot')
  slot=slots[cursor];cursor+=1
  out.append({'primary':item,'rank':slot['rank'],'alternatives':[a['item'] for a in slot.get('alternatives',[]) if holder in a['holders']]})
 return out

def attach(g,role,unit,selected,options):
 options[unit].setdefault('item_slots',[]).extend(project(g,role,selected,unit))

def validate_holder_assignments(g):
 eligible={}
 for route in g['routes']:
  for stage,man in zip(route['stages'],route['_manifest']['stages']):
   for role,u in man['item_holders'].items():eligible.setdefault(role,set()).add(u)
   for ch in stage.get('feasibility',{}).get('slot_choices',[]):
    for alt in ch['alternatives']:
     for role,u in alt.get('role_redirects',{}).items():
      if u:eligible.setdefault(role,set()).add(u)
 for role,slots in g.get('role_item_options',{}).items():
  for slot in slots:
   for alt in slot.get('alternatives',[]):
    require(set(alt['holders'])<=eligible.get(role,set()),f'{role}: alternative evidence holder is never assigned to this role')
