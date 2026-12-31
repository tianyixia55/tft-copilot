"""Deterministic normal-shop feasibility, versioned Set 19 facts.

This checks acquisition constraints and evidence linkage, not combat power or
whether source content was honestly extracted. Review source evidence before release.
"""
from collections import Counter
import re

FACT_SCOPE=(19, '19.2b','standard','international')
FACT_SOURCES={
 'unit_cost_traits':'https://tft.ninja/sets/19/units?effect=cc',
 'unlock':'https://tftflow.com/how-to-unlock-every-champion-set19',
 'shop':'https://tftflow.com/tables/set19/shop-odds-pool-size-xp-table',
 'traits':'https://tft.ninja/sets/19/traits',
 'live_unlocks':'https://lolchess.gg/rewards/set19/unlock-conditions?hl=en',
 'live_units':'https://www.metatft.com/new-set',
 'patch':'https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/',
}
SHOP={1:(100,0,0,0,0),2:(100,0,0,0,0),3:(75,25,0,0,0),4:(55,30,15,0,0),5:(45,33,20,2,0),6:(30,40,25,5,0),7:(16,30,43,10,1),8:(15,20,32,30,3),9:(10,17,25,33,15),10:(5,10,20,40,25),11:(1,2,12,50,35)}
# Cost and all native traits of supported champions. Extend the source-checked
# snapshot rather than silently accepting unknown units or guide-provided costs.
_UNITS = {
 1: {'Elise':'Ionic Spark|Frontman','Gnar':'Pentakill|Trickshot','Katarina':'Classical|Slayer','Kayn':'Heartsteel|Slayer','Kennen':'True Damage|Bodyguard','Kobuko':'Hyperpop|Frontman','Lillia':'K/DA|Bodyguard','Neeko':'K/DA|Encore|Prodigy','Olaf':'Pentakill|Rock|Juggernaut','Sett':'Heartsteel|Frontman','Taric':'Beach Pop|Juggernaut','Varus':'Rock|Encore','Yunara':'Ionic Spark|Swiftstriker','Ziggs':'Hyperpop|Arcanist|Swiftstriker','Zoe':'Beach Pop|Arcanist'},
 2: {'Annie':'Ionic Spark|Arcanist|Juggernaut','Ashe':'Beach Pop|Swiftstriker','Camille':'Rock|Slayer','Ezreal':'Heartsteel|Encore','Gragas':'K/DA|Juggernaut','Illaoi':'Illbeats|Frontman','Jax':'EDM|Bodyguard|Swiftstriker','Karthus':'Pentakill|Arcanist','Lucian':'Jazz|Hitmaker|Encore','Lulu':'Hyperpop|Choreographer','Lux':'Ionic Spark|Prodigy','Qiyana':'True Damage|Renegade','Renekton':'Beach Pop|Frontman','Samira':'Classical|Renegade|Trickshot'},
 3: {'Amumu':'Emo','Bard':'Jazz|Swiftstriker','Braum':'Illbeats|Juggernaut','Briar':'Ionic Spark|Slayer','Draven':'Illbeats|Trickshot','Ekko':'True Damage|Juggernaut|Prodigy','Galio':'Jazz|Frontman',"K'Sante":'Heartsteel|Bodyguard',"Kai'Sa":'K/DA|Trickshot','Malzahar':'Composer|Prodigy','Senna':'True Damage|Hitmaker','Swain':'Rock|Arcanist|Frontman','Syndra':'Beach Pop|Choreographer','Viego':'Pentakill|Choreographer|Slayer'},
 4: {'Ahri':'K/DA|Choreographer','Garen':'Synthwave|Choreographer','Graves':'Beach Pop|Renegade','Kayle':'Pentakill|Swiftstriker','Leona':'K/DA|Bodyguard|Manager','Locke':'Rock|Swiftstriker','Mel':'R&B|Arcanist','Vayne':'Rock|Trickshot','Xayah':'Gu Feng|Hitmaker','Yasuo':'True Damage|Slayer','Yone':'Heartsteel|Slayer','Yorick':'Pentakill|Juggernaut','Yuumi':'Illbeats|Encore','Zac':'Beach Pop|Juggernaut'},
 5: {'Dr. Mundo':'Record Mogul|Manager','Miss Fortune':'8-Bit|Hitmaker','Mordekaiser':'Pentakill','Nidalee':'Mariachi|Choreographer','Nunu & Willump':'Disco|Frontman','Rell':'R&B|Beat Master','Taliyah':'Beach Pop|Encore','Twisted Fate':'Tango|Trickshot','Vi':'EDM|Juggernaut','Zeri':'Goth|Swiftstriker'},
 7: {'Smeech':'Jazz|Slayer'},
}
UNITS={u:(c,frozenset(t.split('|')))for c,rows in _UNITS.items()for u,t in rows.items()}
# Verified obvious melee/ranged combat roles for current alternatives. Unknown
# roles fail closed for same-cell choices until added; no global placement rule.
MELEE=set("Elise Katarina Kayn Kennen Kobuko Lillia Olaf Sett Taric Annie Camille Gragas Illaoi Jax Qiyana Renekton Amumu Braum Briar Ekko Galio K'Sante Swain Viego Garen Graves Leona Locke Yasuo Yone Yorick Zac Nidalee Rell Vi Mordekaiser Smeech".split())
RANGED=set("Gnar Neeko Varus Yunara Ziggs Zoe Ashe Ezreal Karthus Lucian Lulu Lux Samira Bard Draven Kai'Sa Malzahar Senna Syndra Ahri Kayle Mel Vayne Xayah Yuumi Taliyah Zeri".split())|{'Twisted Fate','Miss Fortune'}
def range_class(unit):return 'melee' if unit in MELEE else 'ranged' if unit in RANGED else None
# Min level unlock gates; lack of a minimum does not mean acquisition is free.
LOCKS={'Kobuko':1,'Ashe':1,'Lulu':1,'Samira':1,'Kayle':7,'Vayne':7,'Yasuo':7,'Zac':7,'Mordekaiser':1,'Taliyah':1,'Smeech':9}
# Only relevant nonunique thresholds. Unique traits deliberately excluded.
THRESHOLDS={'Ionic Spark':3,'Frontman':2,'Pentakill':3,'Trickshot':2,'Classical':2,'Slayer':2,'Heartsteel':1,'True Damage':3,'Bodyguard':2,'Hyperpop':2,'K/DA':3,'Encore':2,'Prodigy':2,'Rock':3,'Juggernaut':2,'Beach Pop':3,'Swiftstriker':2,'Arcanist':2,'Illbeats':2,'EDM':2,'Jazz':2,'Hitmaker':2,'Choreographer':2,'Renegade':2,'R&B':1,'Manager':2,'Gu Feng':2}
def members(board,traits):
 return [b for b in board if UNITS[b['unit']][1].intersection(traits)]
def active(board):
 counts=Counter()
 for b in board:
  for t in UNITS[b['unit']][1]:
   counts[t]+=b.get('stars',1) if t=='K/DA' else 1
 return {t for t,n in THRESHOLDS.items()if counts[t]>=n}
def satisfied(u,w):
 b=w['board']
 def stars(*ts):return sum(x.get('stars',1) for x in members(b,ts))
 def count(*ts):return len(members(b,ts))
 def item(n,*ts):return any(x.get('items',0)>=n for x in members(b,ts))
 if u=='Kobuko':return any(x['unit']=='Ziggs' and x.get('stars',1)>=2 and x.get('items',0)>=1 for x in b)
 if u=='Samira':return item(2,'Classical','Renegade','Trickshot')
 if u=='Ashe':return item(2,'Beach Pop')
 if u=='Lulu':return 'Hyperpop' in active(b) and w.get('progress',0)>=10
 if u=='Syndra':return stars('Beach Pop','Choreographer')>=5
 if u=='Galio':return len(active(b)&{'Bodyguard','Juggernaut','Frontman'})>=2
 if u=='Vayne':return stars('Rock','Trickshot')>=5
 if u=='Kayle':return count('Pentakill','Swiftstriker')>=4
 if u=='Yasuo':return stars('True Damage','Slayer')>=6
 if u=='Zac':return count('Beach Pop','Juggernaut')>=5
 if u=='Mordekaiser':return stars('Pentakill')>=9
 if u=='Taliyah':
  hexes=w.get('beach_hex_units',[])
  positions=w.get('positions',{});instrument=w.get('instrument')
  if not instrument or set(positions)!={x['unit']for x in b} or len(set(map(tuple,positions.values())))!=len(positions) or tuple(instrument) in set(map(tuple,positions.values())):return False
  def adjacent(a,b):
   r,c=a;s,t=b
   return ((r==s and abs(c-t)==1) or (abs(r-s)==1 and abs(2*c+(r%2==0)-2*t-(s%2==0))==1))
  return len(hexes)==5 and len(set(hexes))==5 and set(hexes)<=set(positions) and {UNITS[x][0]for x in hexes}=={1,2,3,4,5} and count('Beach Pop')>=3 and all(adjacent(instrument,positions[x])for x in hexes)
 if u=='Smeech':return len(active(b))>=9
 return False

# User's explicitly chosen standard route, not a claim that 7 is always
# stronger than 5. Different comp/route IDs and pre-unlock bridges are distinct.
DEFAULT_TARGETS={'mordekaiser':{8:{'Pentakill':7}}}
def audit(g):
 """Return deterministic categorized diagnostics. No web calls or LLM."""
 errors=[];warnings=[];stages=[]
 def err(where,code,msg):errors.append({'where':where,'code':code,'message':msg})
 def warn(where,code,msg):warnings.append({'where':where,'code':code,'message':msg})
 s=g['scope']
 if (s['set'],s['patch'],s['mode'],s['region'])!=FACT_SCOPE:
  err('guide','unsupported_scope','No approved game-facts snapshot for this scope');return {'errors':errors,'warnings':warnings,'stages':stages,'fact_sources':FACT_SOURCES}
 sources={x['url']for x in g['sources']}
 for rt in g['routes']:
  acquired=set()
  last_level=0
  last_round=None
  for i,st in enumerate(rt['stages']):
   where=rt['id']+'/'+st['id']
   lv=st['level'];units=[x[0]for x in st['board']]
   f=st.get('feasibility')
   stages.append({'where':where,'units':units,'status':f['kind'] if f else 'missing_evidence'})
   if lv<last_level:err(where,'decreasing_level','Level cannot decrease')
   last_level=lv
   rounds=re.findall(r'(?<!\d)([1-7])-([1-7])(?!\d)',st['round'])
   current=min(tuple(map(int,r)) for r in rounds) if rounds else None
   if current and last_round and current<last_round:err(where,'decreasing_round','Round cannot decrease')
   if current:last_round=current
   for u in units:
    if u not in UNITS:err(where,'unknown_unit',u+' needs a source-verified facts entry');continue
    cost=UNITS[u][0]
    if g['units'][u][0]!=cost:err(where,'wrong_cost',f'{u}: guide {g["units"][u][0]}g, actual {cost}g')
    if u in LOCKS and lv<LOCKS[u]:err(where,'unlock_level',f'{u} needs Lv{LOCKS[u]}, not Lv{lv}')
    if u not in LOCKS and cost<=5 and SHOP[lv][cost-1]==0:err(where,'zero_shop_odds',f'{u}: {cost}g has 0% normal-shop odds at Lv{lv}')
    if lv<=4 and rt['id']=='main' and (cost>=3 or u in LOCKS and cost>=2):
     err(where,'default_opener_highroll',f'{u} should be an optional conditional opener, not default Lv{lv}')
    if lv<=5 and cost>=4:err(where,'early_high_cost',f'{u} is a rare high-cost unit, not practical default opener') if rt['id']=='main' else warn(where,'early_high_cost',u)
   if rt['id']=='main' and 'Mordekaiser' in units:
    for trait,n in DEFAULT_TARGETS.get(g.get('id'),{}).get(lv,{}).items():
     if sum(u in UNITS and trait in UNITS[u][1] for u in units)<n:err(where,'default_trait_target',f'User-approved default Lv{lv} requires {n} native {trait}; incomplete/alternate boards must be labelled separately')
   if not f:
    err(where,'missing_stage_evidence','Every displayed board requires source evidence and explicit feasibility');continue
   if not f.get('source_checked') or not f.get('source_method','').strip():err(where,'missing_source_review','Record source check date and how source board was extracted or adapted')
   if f['source']not in sources:err(where,'unlinked_source','Stage source URL must be listed in guide.sources')
   source_board=f['source_board']
   if len(source_board)!=len(set(source_board)) or any(x not in UNITS for x in source_board):
    err(where,'source_board_invalid','Source board must list distinct verified units')
   if f['kind']=='exact_board' and set(source_board)!=set(units):err(where,'not_exact_board','Source roster and exact-board roster differ')
   if f['kind']=='guide_adaptation' and not f.get('adaptation','').strip():err(where,'adaptation_missing','Explain adaptation instead of claiming direct source board')
   if f.get('alternatives'):
    for alt in f['alternatives']:
     if alt['source']not in sources:err(where,'unlinked_alternative','Alternative must cite listed source')
     if len(alt['board'])!=lv or len(set(alt['board']))!=lv:err(where,'alternative_board_size','Alternative needs distinct units at this level')
     for u in alt['board']:
      if u not in UNITS:err(where,'unknown_alternative',u);continue
      c=UNITS[u][0]
      if (u not in LOCKS and c<=5 and SHOP[lv][c-1]==0) or (u in LOCKS and LOCKS[u]>lv):err(where,'impossible_alternative',u)
      if u in LOCKS and not alt.get('condition'):err(where,'alternative_needs_condition',u)
    if not f.get('selection_reason','').strip():err(where,'missing_selection_reason','Explain selection versus alternatives')
   locked=set(units)&LOCKS.keys()-acquired
   # Left-to-right staged witnesses; allow same-level temporary unlock board,
   # but no self/circular witness or impossible earlier acquisition.
   witnesses=f.get('unlock_witnesses',{})
   if set(witnesses)-locked:err(where,'extraneous_witness','Witness for absent/already acquired unit')
   if locked and not f.get('conditions'):err(where,'conditional_acquisition','Show acquisition prerequisites in conditional notes')
   if any(u in UNITS and 4<=UNITS[u][0]<=5 and SHOP[lv][UNITS[u][0]-1]<=5 for u in units) and not f.get('conditions'):
    err(where,'rare_cost_condition','Rare shop acquisition must be conditional')
   pending=dict(witnesses)
   while pending:
    progress=False
    for u,w in list(pending.items()):
     b=w['board'];bids=[x['unit']for x in b]
     if u not in locked:del pending[u];progress=True;continue
     if u in bids or len(bids)>w['level'] or len(set(bids))!=len(bids) or not LOCKS[u]<=w['level']<=lv:
      err(where,'invalid_witness',u+' self-reference, duplicate, invalid level or oversized board');del pending[u];progress=True;continue
     if any(x not in UNITS for x in bids):
      err(where,'invalid_witness',u+' unknown witness unit');del pending[u];progress=True;continue
     if any((x not in LOCKS and UNITS[x][0]<=5 and SHOP[w['level']][UNITS[x][0]-1]==0) or (x in LOCKS and LOCKS[x]>w['level'])for x in bids):
      err(where,'invalid_witness',u+' impossible witness acquisition');del pending[u];progress=True;continue
     if any(x in LOCKS and x not in acquired for x in bids):continue
     if not satisfied(u,w):err(where,'invalid_witness',u+' required trait/stars/items/progress not satisfied')
     else:acquired.add(u)
     del pending[u];progress=True
    if not progress:
     err(where,'cyclic_or_unproven_witness','Unacquired locked helper(s): '+', '.join(sorted(pending)));break
   for u in sorted(locked-acquired):err(where,'missing_unlock_witness',u+' lacks valid prior/same-level unlock witness')
   visible=st['notes']+rt.get('notes',[])+g['commit']['notes']+[rt.get('title',''),rt.get('when',''),st['title']]
   if any(c not in visible for c in f.get('conditions',[])):
    err(where,'hidden_condition','Every acquisition condition must occur in displayed notes/heading')
   choices=f.get('slot_choices',[])
   if rt.get('render_mode')=='compact' and choices:err(where,'slot_choice_compact','Use full board rendering for slot choices')
   used=set()
   for slot in choices:
    primary=slot['primary']
    if primary not in units or primary in used:err(where,'slot_primary','Primary must be unique and actually on this board')
    used.add(primary)
    for alt in slot['alternatives']:
     u=alt['unit']
     if u in units or u in used:err(where,'slot_alternative_overlap',u+' already on board/in another choice')
     used.add(u)
     if u not in UNITS:err(where,'slot_unknown_unit',u);continue
     if u not in g['units'] or g['units'][u][0]!=UNITS[u][0]:err(where,'slot_wrong_cost',u+' needs verified unit metadata and icon')
     if primary in UNITS:
      a,b=range_class(primary),range_class(u)
      if not a or not b:err(where,'slot_unknown_role',primary+' or '+u+' missing verified combat range class')
      elif a!=b and not alt.get('reposition'):err(where,'slot_role_mismatch',primary+' and '+u+' require explicit reposition')
     if 'reposition'in alt:
      rr,cc=alt['reposition']
      if not 1<=rr<=4 or not 1<=cc<=7 or any([rr,cc]==x[1:] and x[0]!=primary for x in st['board']):err(where,'slot_invalid_reposition',u+' replacement destination occupied or invalid')
     if alt['source'] not in sources:err(where,'slot_missing_source',u+' needs linked source')
     c=UNITS[u][0]
     if u not in LOCKS and c<=5 and SHOP[lv][c-1]==0:err(where,'slot_zero_odds',u)
     if u in LOCKS and lv<LOCKS[u]:err(where,'slot_unlock_level',u)
     if u in LOCKS and u not in acquired:
      w=alt.get('witness')
      if not w:err(where,'slot_unlock_witness',u+' needs conditional witness');continue
      b=w['board'];ids=[x['unit']for x in b]
      if not LOCKS[u]<=w['level']<=lv or len(ids)>w['level'] or len(ids)!=len(set(ids)) or u in ids or any(x not in UNITS for x in ids) or any(x in LOCKS and x not in acquired for x in ids):
       err(where,'slot_invalid_witness',u+' cannot unlock via this board');continue
      if any(x not in LOCKS and UNITS[x][0]<=5 and SHOP[w['level']][UNITS[x][0]-1]==0 for x in ids) or not satisfied(u,w):
       err(where,'slot_invalid_witness',u+' unlock prerequisites not satisfied')
   if f.get('conditions'):
    warn(where,'conditional','Acquisition depends on stated conditions; not guaranteed at this round')
   if f['kind']=='guide_adaptation':warn(where,'adapted','Guide adaptation; optimality not established')
 return {'errors':errors,'warnings':warnings,'stages':stages,'fact_sources':FACT_SOURCES}
