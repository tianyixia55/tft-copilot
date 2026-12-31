#!/usr/bin/env python3
"""One icon-first renderer for a versioned TFT guide, no comp-specific code or network."""
import argparse, hashlib, json,math,pathlib,io
from PIL import Image, ImageDraw
from jsonschema import Draft202012Validator
P=pathlib.Path(__file__).resolve().parent
import visual_card as v
import transition_lint as lint
import stage_feasibility as feasibility
import alternative_next as alternatives
import board_swap_layout as boardlayout
import equipment_slots as equipment
def read(path):return json.loads(path.read_text(),object_pairs_hook=lint.json_obj)
def sha(b):return hashlib.sha256(b).hexdigest()
def resolve(base,path):return (base/path).resolve()
def check(ok,msg):
 if not ok:raise ValueError(msg)
def load(guide, overrides=None, asset_root=None, strict_feasibility=True):
 guide=pathlib.Path(guide).resolve();asset_root=pathlib.Path(asset_root).resolve() if asset_root else guide.parent
 g=read(guide);Draft202012Validator(read(P/'guide.schema.json')).validate(g)
 check(g['scope']['region']=='international','this template release is international only')
 check(g['scope']['patch'] in g['stats']['scope'],'stats patch mismatch')
 check(guide.is_relative_to(asset_root),'guide outside asset root')
 check(g['schema_version']==1,'unsupported schema')
 for k in ('title','subtitle','badge','stats','commit','units','role_items','routes','asset_manifests','sources','source_lines'):
  check(k in g,'missing '+k)
 U=g['units'];roles=g['role_items'];routes=g['routes']
 check(bool(routes) and routes[0]['id']=='main','first route main')
 check(len({r['id']for r in routes})==len(routes),'duplicate routes')
 check(g['commit'].get('forceability') and g['commit'].get('notes'),'commit criteria required')
 check(all(g['stats'].get(k) is not None for k in ('source','scope','caveat')),'stats provenance required')
 check(bool(g['sources']) and all(x['url'].startswith('https://') for x in g['sources']),'source urls required')
 check(not overrides or len(overrides)==len(routes),'override count mismatch')
 if strict_feasibility:
  audit=feasibility.audit(g)
  check(not audit['errors'],'stage feasibility failed: '+json.dumps(audit['errors'],ensure_ascii=False))
  g['_feasibility_audit']=audit
 needed=set(U)|{i for items in roles.values() for i in items}|set(g['commit'].get('icons',[]))|equipment.validate(g)
 for panel in g.get('panels',[]):
  for row in panel['rows']:needed.update(row.get('icons',[]))
 for rec in g.get('unlock_records',[]):
  needed.add(rec['unit']);needed.update(x['unit'] for x in rec.get('sample',[]))
 for i,rt in enumerate(routes):
  mpath=pathlib.Path(overrides[i]).resolve() if overrides else resolve(guide.parent,rt['manifest'])
  check(mpath.is_relative_to(asset_root),'transition manifest outside asset root')
  needed.update(rt.get('icons',[]))
  m=read(mpath); lint.lint(m);rt['_manifest']=m;rt['_manifest_sha']=sha(mpath.read_bytes())
  target=routes[0]['_manifest'] if rt.get('render_mode')=='compact' else m
  target_id=(routes[0] if rt.get('render_mode')=='compact' else rt).get('roster_stage',target['stages'][-1]['id'])
  target_matches=[x for x in target['stages'] if x['id']==target_id]
  check(len(target_matches)==1,'unknown target roster stage')
  target_holders=target_matches[0]['item_holders']
  check(len(rt['stages'])==len(m['stages']),rt['id']+' stage count mismatch')
  for s,ms in zip(rt['stages'],m['stages']):
   check(s['id']==ms['id'],rt['id']+' stage id mismatch')
   board=s['board'];ids=[x[0]for x in board];slots=[tuple(x[1:]) for x in board]
   check(len(ids)==s['level']==len(set(ids))==len(set(slots)),s['id']+' board mismatch')
   check(ids==ms['board'],s['id']+' manifest ordering mismatch')
   check(all(k in U and 1<=r<=4 and 1<=c<=7 for k,r,c in board),s['id']+' invalid board')
   items={}
   stage_roles=s.get('item_roles',{})
   check(set(stage_roles)<=set(ms['item_holders']),s['id']+' override for unassigned item role')
   for role,u in ms['item_holders'].items():
    check(role in roles,'unknown item role '+role)
    if strict_feasibility and u!=target_holders.get(role):
     check(role in stage_roles,s['id']+' temporary holder '+u+' needs explicit item_roles override for '+role)
    selected=stage_roles.get(role,roles[role])
    if strict_feasibility and rt.get('render_mode')!='compact' and s['id']==target_id:check(selected==roles[role],s['id']+' final roster must show every ordered role item: '+role)
    it=iter(roles[role])
    check(all(any(z==a for z in it)for a in selected),s['id']+' item_roles must be ordered subset of final role: '+role)
    items.setdefault(u,[]).extend(selected)
   ms['_item_roles']=stage_roles
   check(all(len(x)<=3 for x in items.values()),s['id']+' >3 item slots')
  if rt.get('render_mode')!='compact':
   rs=rt.get('roster_stage',m['stages'][-1]['id']); sel=[x for x in m['stages'] if x['id']==rs];check(len(sel)==1,'unknown roster_stage');rt['_roster_stage']=rs
   check(set(rt['final_roster'])==set(sel[0]['board']) and len(rt['final_roster'])==len(sel[0]['board']),'final roster mismatch')
   check(set(rt.get('priority',{}))<=set(rt['final_roster']),'priority mismatch')
  if rt.get('render_mode')=='compact':
   check(rt.get('after_stage') in {s['id'] for s in routes[0]['stages']},'compact after_stage missing main anchor')
  if rt.get('shared_prefix'):
   n=rt['shared_prefix'];main=routes[0]['_manifest']
   check(n<=min(len(routes[0]['stages']),len(rt['stages'])),'shared prefix length invalid')
   check([s['board'] for s in routes[0]['stages'][:n]]==[s['board'] for s in rt['stages'][:n]],'shared prefix coordinates mismatch')
   check(main['stages'][:n]==m['stages'][:n] and main['transitions'][:n-1]==m['transitions'][:n-1],'shared prefix mismatch')
  rt['_alternative_next']=alternatives.route_plans(rt,roles)
  for j,st in enumerate(rt['stages']):
   st['_alternative_next']=rt['_alternative_next']['visible'].get(st['id'],[])
   st['_board_layout']=boardlayout.plan(rt,j,roles)
   opts=st['_board_layout']['options'];ms=m['stages'][j]
   for role,u in ms['item_holders'].items():
    equipment.attach(g,role,u,ms.get('_item_roles',{}).get(role,roles[role]),opts)
   for choice in st.get('feasibility',{}).get('slot_choices',[]):
    for alt in choice['alternatives']:
     for role,target_u in alt.get('role_redirects',{}).items():
      if target_u==alt['unit']:equipment.attach(g,role,target_u,ms.get('_item_roles',{}).get(role,roles[role]),opts)
   for opt in opts.values():
    check([q['primary'] for q in opt.get('item_slots',[])]==opt['items'],st['id']+' portrait gear projection mismatch')
 equipment.validate_holder_assignments(g)
 asset={};hashes={};asset_records={}
 for raw in g['asset_manifests']:
  mf=resolve(guide.parent,raw);check(mf.is_relative_to(asset_root),'asset manifest outside project')
  for key,row in read(mf).items():
   if key not in needed or key in asset:continue
   path=resolve(mf.parent,row['file']);check(path.is_relative_to(asset_root),'asset outside project')
   check(row['source'].startswith('https://'),'invalid source')
   b=path.read_bytes();check(sha(b)==row['sha256'],'asset mismatch '+key);Image.open(io.BytesIO(b)).verify()
   asset[key]=b;hashes[key]=row['sha256'];asset_records[key]=row
 check(set(asset)==needed,'missing assets '+repr(sorted(needed-set(asset))))
 equipment.validate_panel_assets(g,asset_records)
 return g,asset,hashes
class Guide(v.Renderer):
 def __init__(self,g,asset):
  self.g=g;self.U=g['units'];self.roles=g['role_items'];super().__init__({'units':[dict(id=k,cost=x[0]) for k,x in self.U.items()]},asset)
  self.im=Image.new('RGB',(1200,18000),v.BG);self.d=ImageDraw.Draw(self.im);self.y=20;self.num=0
 def t(self,s,x,y,size=26,color=v.WHITE,b=False,anchor=None,maxw=None):
  if maxw:
   check(self.d.textlength(str(s),font=self.font(min(size,15),b))<=maxw,'text overflow: '+str(s))
  return super().t(s,x,y,size,color,b,anchor,maxw)
 def section(self,name,sub=''):
  self.head(f'{self.num:02d}',name,sub);self.num+=1
 def items(self,s):
  d={}
  for role,u in s['item_holders'].items():d.setdefault(u,[]).extend(s.get('_item_roles',{}).get(role,self.roles[role]))
  return d
 def slots(self,man):
  d={}
  for role,u in man['item_holders'].items():
   d.setdefault(u,[]).extend(equipment.project(self.g,role,man.get('_item_roles',{}).get(role,self.roles[role]),u))
  return d
 def gear_h(self,slots,size):
  return 0 if not slots else size+27+max((len(q['alternatives']) for q in slots),default=0)*(size+20)
 def draw_gear(self,slots,cx,y,n):
  if not slots:return
  gap=4;total=len(slots)*n+(len(slots)-1)*gap;xx=cx-total//2
  for j,q in enumerate(slots):
   x=xx+j*(n+gap)
   self.t(str(q['rank']),x+n//2,y+7,18,v.GOLD,True,'mm')
   self.icon(q['primary'],x,y+19,n)
   for i,item in enumerate(q['alternatives']):
    yy=y+19+n+7+i*(n+20)
    self.t('OR',x+n//2,yy,16,v.GOLD,True,'mm')
    self.icon(item,x,yy+11,n)
 def board(self,b,man,x,y,step=88):
  slots={(r,c):k for k,r,c in b};items=self.items(man);ic=self.icon
  for r in range(1,5):
   for c in range(1,8):
    cx=x+step//2+(c-1)*step+(step//2 if r%2==0 else 0);cy=y+step//2+(r-1)*int(step*.82);rad=step*.49
    self.d.polygon([(cx+rad*math.cos(math.radians(60*i-90)),cy+rad*math.sin(math.radians(60*i-90)))for i in range(6)],fill='#142333',outline=v.LINE,width=2)
    k=slots.get((r,c))
    if k:
     its=items.get(k,[]);sz=int(step*(.69 if its else .82));ic(k,cx-sz//2,cy-sz//2-(int(step*.12) if its else 0),sz,hexagon=True)
     n=int(step*.24);xx=cx-(len(its)*n+(len(its)-1)*2)//2
     for j,it in enumerate(its):ic(it,xx+j*(n+2),cy+int(step*.22),n)
 def roster(self,rt,record=False):
  t=self.t;ic=self.icon;order=rt['final_roster'];priority=rt.get('priority',{});items=self.items(next(x for x in rt['_manifest']['stages'] if x['id']==rt['_roster_stage']))
  y=self.y;all_slots=self.slots(next(x for x in rt['_manifest']['stages'] if x['id']==rt['_roster_stage']));step=1100//len(order);gn=min(35,(step-10)//3);height=max(195,143+max((self.gear_h(q,gn) for q in all_slots.values()),default=0)+10);self.rect(35,y,1130,height)
  if record:self.row_rect=(35,y,1166,y+height+1)
  step=1100//len(order);sz=min(100,step-26)
  for i,k in enumerate(order):
   xx=50+i*step;cx=xx+step//2
   stars=rt.get('stars',{}).get(k,2 if k in priority else None)
   ic(k,cx-sz//2,y+12,sz,stars=stars)
   if k in priority:self.rect(xx+6,y+7,28,28,v.BG,5);t(priority[k],xx+20,y+21,21,v.GOLD,True,'mm')
   t(self.U[k][1],cx,y+125,21,v.WHITE,True,'mm',maxw=step-4)
   its=items.get(k,[]);self.draw_gear(all_slots.get(k,[]),cx,y+143,gn)
   if not its:t(str(self.U[k][0])+'費',cx,y+160,23,v.SUB,True,'mm')
  self.y+=height+15
 def transition(self,tr,man,x,y,maxx=1148):
  t=self.t;ic=self.icon
  t('保留',x,y+14,24,v.MINT,True)
  for j,k in enumerate(tr['retained']):ic(k,x+85+j*52,y+2,45)
  y+=56;t('換／加',x,y+12,24,v.GOLD,True);xx=x+104
  def wrap(w):
   nonlocal xx,y
   if xx+w>maxx:xx=x+104;y+=54
  for pair in tr['swaps']:
   wrap(130);ic(pair['out'],xx,y,45);self.arrow(xx+50,y+23);ic(pair['in'],xx+74,y,45);xx+=130
  for k in tr['removed']:
   wrap(75);t('−',xx,y+10,24,v.RED,True);ic(k,xx+24,y,45);xx+=75
  for k in tr['added']:
   wrap(75);t('+',xx,y+10,24,v.GOLD,True);ic(k,xx+24,y,45);xx+=75
  if not tr['swaps'] and not tr['removed'] and not tr['added']:t('不換牌',xx,y+12,22,v.SUB)
  transfers={}
  for q in tr['item_transfers']:
   a,b=q['from'],q['to'];transfers.setdefault((a,b,q.get('method','')),[]).append(q['role'])
  # Same departing/replacing portraits already shown. Render additional retained holder transfer and role additions/removal explicitly.
  more=[]
  for (a,b,method),roles in transfers.items():
   if a and b and any(s['out']==a and s['in']==b for s in tr['swaps']):continue
   if a is None and b in tr['added']:continue
   more.append((a,b,method))
  if more:
   y+=56;t('轉裝',x,y+12,24,v.MINT,True);xx=x+104
   for a,b,method in more:
    wrap(325)
    if a:ic(a,xx,y,45);self.arrow(xx+50,y+23);xx+=72
    else:t('+',xx,y+12,24,v.GOLD,True);xx+=26
    if b:ic(b,xx,y,45);xx+=49
    text='留牌／備牌或拆裝器' if a in man['board'] and b and a!=b else ('新裝備／有餘才給' if a is None else '裝備轉移')
    t(text,xx+4,y+12,20,v.SUB,maxw=205);xx+=205
  return y+56
 def alternative_plan_height(self,plan):
  tr=plan['transition']
  moves=130*len(tr['swaps'])+75*(len(tr['removed'])+len(tr['added']))
  extra=set((q['from'],q['to'],q.get('method',''))for q in tr['item_transfers'] if not(q['from'] and q['to'] and any(z['out']==q['from'] and z['in']==q['to'] for z in tr['swaps'])) and not(q['from'] is None and q['to'] in tr['added']))
  return 174+54*max(0,(moves-1)//900)+56*len(extra)
 def alternative_plan(self,plan,x,y):
  self.line(x,y+3,1148,y+3)
  t=self.t;ic=self.icon;kind=plan['kind'];selected=list(plan['old']['aliases'].values())
  t('如果上了',x,y+13,23,v.GOLD,True)
  for i,u in enumerate(selected):ic(u,x+110+i*50,y+6,43)
  tx=x+117+len(selected)*50
  label={'terminal':'同級尚未成型｜主牌到手再換','carry_forward':'仍符合下一階條件｜續用替代牌','rejoin_if_needed':'不符替代條件且主牌齊才回主線','next':'主牌及解鎖齊才轉 Lv'+str(plan['target_level'])}[kind]
  t(label,tx,y+13,22,v.MINT,True,maxw=1148-tx)
  end=self.transition(plan['transition'],plan['target'],x,y+57)
  check(end<=y+self.alternative_plan_height(plan),'alternative transition overflow')
  return y+self.alternative_plan_height(plan)
 def wrap_text(self,text,width,size=27,b=False):
  lines=[];line=''
  for ch in str(text):
   if line and self.d.textlength(line+ch,font=self.font(size,b))>width:
    lines.append(line);line=ch
   else:line+=ch
  if line:lines.append(line)
  return lines
 def visual_card_height(self,opt):
  sources=list(dict.fromkeys(a for k,a,_ in opt['moves'] if k=='swap'))
  gear=list(dict.fromkeys((a,ret)for a,ret,_,_ in opt['gear']))
  return max(112,83+self.gear_h(opt.get('item_slots',[]),38))+(math.ceil(len(sources)/2)*65+24 if sources else 0)+(len(gear)*52 if gear else 0)
 def draw_board_option(self,opt,x,y,w):
  t=self.t;ic=self.icon;cx=x+w//2;cy=y
  sources=list(dict.fromkeys(a for k,a,_ in opt['moves'] if k=='swap'))
  gear=list(dict.fromkeys((a,ret)for a,ret,_,_ in opt['gear']))
  added=any(k=='add' for k,_,_ in opt['moves']);retained=any(k=='retain' for k,_,_ in opt['moves'])
  # All current primary units start at one physical row baseline. Incoming
  # previous cards are below the target, with an UP arrow visibly anchored to it.
  sz=90;ic(opt['unit'],cx-sz//2,cy,sz,highlight=False)
  if opt['rank']>1:
   self.rect(x+2,cy+2,46,33,v.BG,5);t('OR'+str(opt['rank']),x+25,cy+18,20,v.GOLD,True,'mm')
  elif any(q.get('primary')==opt['unit'] and q['rank']>1 for q in self._board_options.values()):
   self.rect(x+3,cy+2,30,30,v.BG,5);t('1',x+18,cy+17,25,v.MINT,True,'mm')
  if added:
   self.rect(x+w-34,cy+1,31,30,v.P2,5);t('+',x+w-19,cy+15,26,v.MINT,True,'mm')
  if retained and (sources or added):
   self.rect(x+3,cy+58,53,28,v.BG,5);t('已有留',x+30,cy+71,17,v.MINT,True,'mm')
  slots=opt.get('item_slots',[]);self.draw_gear(slots,cx,cy+83,38)
  cy+=max(112,83+self.gear_h(slots,38))
  if sources:
   t('↑',cx,cy+10,30,v.GOLD,True,'mm');cy+=24
   for j in range(0,len(sources),2):
    row=sources[j:j+2]
    if len(row)==1:
     sz=63;ic(row[0],cx-sz//2,cy,sz)
    else:
     sz=56;ic(row[0],x+2,cy,sz);ic(row[1],x+w-sz-2,cy,sz)
     t('OR',cx,cy+29,18,v.GOLD,True,'mm')
    cy+=65
  for a,keep in gear:
   ic(a,cx-56,cy+2,44);t('移裝',cx+13,cy+13,20,v.MINT,True,'mm')
   if keep:t('備份／卸裝',cx+13,cy+35,16,v.SUB,True,'mm')
   cy+=52
  check(cy<=y+self.visual_card_height(opt),'board option overflow')
  return cy
 def grid_row_height(self,cells,r):
  sizes=[sum(self.visual_card_height(z)+4 for z in cells.get((r,c),[]))+12 for c in range(1,8)]
  return max(122,*sizes) if any((r,c)in cells for c in range(1,8))else 62
 def draw_stage_grid(self,layout,x,y):
  cells=layout['cells'];step=144;w=136;rpad=7;cy=y
  self._board_options=layout['options']
  for r in range(1,5):
   rowh=self.grid_row_height(cells,r)
   # Aligned backgrounds make actual positions visible even when one cell has a
   # tall swap/OR list. Empty cells use a conventional shallow hex.
   for c in range(1,8):
    xx=x+(c-1)*step+(step//2 if r%2==0 else 0);opts=cells.get((r,c),[])
    center=xx+w//2
    if opts:
     h=sum(self.visual_card_height(z)+4 for z in opts)+12
     p=[(xx+12,cy),(xx+w-12,cy),(xx+w,cy+15),(xx+w,cy+h-15),(xx+w-12,cy+h),(xx+12,cy+h),(xx,cy+h-15),(xx,cy+15)]
     self.d.polygon(p,fill='#1c2d40',outline=v.MINT if opts[0]['rank']==1 else v.GOLD,width=2)
     yy=cy+6
     for j,opt in enumerate(opts):
      if j:self.d.line((xx+9,yy,xx+w-9,yy),fill=v.GOLD,width=2)
      yy=self.draw_board_option(opt,xx,yy,w)+4
     check(yy<=cy+h,'cell overflow')
    else:
     rr=min(48,rowh//2-2);my=cy+min(56,rowh//2)
     self.d.polygon([(center+rr*math.cos(math.radians(60*i-90)),my+rr*math.sin(math.radians(60*i-90)))for i in range(6)],fill='#142333',outline=v.LINE,width=2)
   cy+=rowh+rpad
  return cy
 def stage(self,st,man,tr,record=False):
  t=self.t;ic=self.icon;y=self.y;layout=st['_board_layout']
  # Use a full-width board; notes and conditional source facts are legible above
  # it, not tiny row-based swap tables beneath. All swap icons live on cells.
  header=[]
  for n in st.get('notes',[]):header.append(('note',None,n))
  for opt in layout['options'].values():
   if opt['rank']>1:
    prefix='OR '+str(opt['rank'])+'｜'+self.U[opt['primary']][1]+'位置'
    if opt.get('reposition'):prefix+=' → R%dC%d'%opt['reposition']
    header.append(('choice',opt['unit'],prefix+'｜'+opt['condition']))
  for a,condition,selection in layout['removed']:
   label='退場' + ('｜前階：'+ '／'.join(self.U[x][1]for x in condition) if condition else '')
   if selection:label+='；本階選'+ '／'.join(self.U[x][1]for x in selection)
   header.append(('remove',a,label))
  for a,role,condition,selection in layout['held_gear']:
   label='有裝先留在備戰席等合適棋子'
   if condition:label+='｜前階'+ '／'.join(self.U[x][1]for x in condition)
   if selection:label+='；本階'+ '／'.join(self.U[x][1]for x in selection)
   header.append(('gear',a,label))
  for q in layout['redirects']:
   header.append(('gear',q['alt'],'該備選的裝備轉給 '+self.U[q['target']][1]))
  prepared=[];hh=58
  for kind,unit,txt in header:
   size=27;lines=self.wrap_text(txt,1010 if unit else 1080,size)
   h=max(52 if unit else 35,34*len(lines));prepared.append((kind,unit,lines,h));hh+=h+3
  if any(len(z['moves'])>1 for z in layout['options'].values()):
   prepared.append(('note',None,['箭頭表示換成該格目標；已在場則留，強勢 OR 不必強換。'],39));hh+=42
  cells=layout['cells'];gh=sum(self.grid_row_height(cells,r)+7 for r in range(1,5))
  total=hh+gh+18
  check(y+total<18000,'stage layout exceeds canvas')
  self.rect(35,y,1130,total)
  t(st['round']+'  Lv'+str(st['level']),55,y+10,30,v.GOLD,True,maxw=280)
  t(st['title'],340,y+10,30,v.WHITE,True,maxw=800)
  yy=y+57
  for kind,unit,lines,h in prepared:
   xx=55
   if unit:ic(unit,55,yy+3,46);xx=115
   for j,line in enumerate(lines):t(line,xx,yy+j*34,27,v.GOLD if kind in ('choice','remove') else v.SUB,kind=='choice',maxw=1140-xx)
   yy+=h+3
  end=self.draw_stage_grid(layout,51,y+hh)
  check(end<=y+total,'stage board overflow')
  if record:self.board_rect=(35,y,1166,y+total)
  self.y=y+total+15
 def panel(self,p):
  t=self.t;ic=self.icon;y=self.y;rows=p['rows'];h=63+64*len(rows);self.rect(35,y,1130,h,'#253b42')
  t(p['title'],55,y+11,29,v.MINT,True)
  for j,row in enumerate(rows):
   yy=y+55+j*64;icons=row.get('icons',[])
   for i,k in enumerate(icons):ic(k,55+i*54,yy,48)
   tx=55+54*len(icons)+15;t(row['text'],tx,yy+12,24,v.SUB,maxw=1137-tx)
  self.y+=h+15
 def compact(self,rt):
  self.section(rt.get('title',rt['id']),rt.get('when','可選轉型'))
  m=rt['_manifest']
  for i,st in enumerate(rt['stages']):
   if i>=rt.get('render_from',0):self.stage(st,m['stages'][i],None if i==0 else m['transitions'][i-1])
 def unlocks(self):
  recs=self.g.get('unlock_records',[])
  if not recs:return
  self.section('解鎖棋子','同一英雄不重複計算')
  t=self.t;ic=self.icon;y=self.y;h=12+118*len(recs);self.rect(35,y,1130,h,'#24483f')
  for i,r in enumerate(recs):
   yy=y+11+i*118;ic(r['unit'],55,yy,63,highlight=True);t(r['condition'],135,yy+3,27,v.MINT,True,maxw=1010)
   sm=r.get('sample',[])
   for j,u in enumerate(sm):ic(u['unit'],135+j*61,yy+45,52,stars=u.get('stars'))
   tx=135+61*len(sm)+15;t(r['note'],tx,yy+53,24,v.SUB,maxw=1137-tx)
  self.y+=h+15
 def render(self):
  g=self.g;t=self.t;ic=self.icon;main=g['routes'][0];stats=g['stats']
  self.d.rectangle((0,0,1200,9),fill=v.GOLD);t('TFT COPILOT / 國際服',38,23,24,v.MINT,True)
  t(g['title'],35,52,58,v.WHITE,True,maxw=875);self.rect(925,57,238,63,v.GOLD,13);t(g['badge'],1045,89,30,v.BG,True,'mm',maxw=216)
  t(g['subtitle'],40,125,30,v.GOLD,True,maxw=1110)
  display=stats.get('display') or f"{stats['source']} {stats.get('tier','')}｜平均{stats.get('avg','未驗證')}／前四{stats.get('top4','未驗證')}%／樣本{stats.get('games','未公開')}"
  t(display,40,167,23,v.SUB,maxw=1120);t(stats['scope']+'｜'+stats['caveat'],40,196,20,v.SUB,maxw=1120)
  self.y=230;commit=g['commit'];self.section('開局條件',commit['forceability'])
  y=self.y;notes=commit['notes'];h=max(92,28+39*len(notes));self.rect(35,y,1130,h)
  for j,k in enumerate(commit.get('icons',[])):ic(k,55+j*56,y+14,49)
  xx=55+56*len(commit.get('icons',[]))+15
  for i,n in enumerate(notes):t(n,xx,y+10+i*39,25,v.MINT if i==0 else v.SUB,i==0,maxw=1135-xx)
  self.y+=h+15
  self.section('成型陣容與裝備','英雄優先級 ①②③；裝備數字同序，OR 同欄擇一');self.roster(main,True)
  for p in g.get('panels',[]):
   if p.get('after_stage')=='roster':self.panel(p)
  self.section('各階段站位・換牌與裝備','箭頭換牌；OR 同格棋子或同欄裝備擇一')
  for i,st in enumerate(main['stages']):
   m=main['_manifest'];self.stage(st,m['stages'][i],None if i==0 else m['transitions'][i-1],st['id']==main['_roster_stage'])
   for p in g.get('panels',[]):
    if p.get('after_stage')==st['id']:self.panel(p)
   for rt in g['routes'][1:]:
    if rt.get('render_mode')=='compact' and rt.get('after_stage')==st['id']:self.compact(rt)
  self.unlocks()
  for rt in g['routes'][1:]:
   if rt.get('render_mode')=='compact':continue
   self.section(rt.get('title',rt['id']),rt.get('when','可選分支'))
   if rt.get('notes'):
    self.panel({'title':'何時轉型','rows':[{'icons':rt.get('icons',[]),'text':n} for n in rt['notes']]})
   self.roster(rt)
   m=rt['_manifest']
   for i,st in enumerate(rt['stages']):
    if i>=rt.get('render_from',0):self.stage(st,m['stages'][i],None if i==0 else m['transitions'][i-1])
  for p in g.get('panels',[]):
   if p.get('after_stage') in ('end',None):self.panel(p)
  for line in g['source_lines']:t(line,35,self.y,20,v.SUB,maxw=1120);self.y+=29
  self.y+=8;check(self.y<18000,'image height exceeds max')
  return self.im.crop((0,0,1200,self.y))
def main():
 p=argparse.ArgumentParser();p.add_argument('--guide',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);p.add_argument('--row-output',type=pathlib.Path);p.add_argument('--position-output',type=pathlib.Path);p.add_argument('--manifest-file',action='append');p.add_argument('--report',type=pathlib.Path);p.add_argument('--asset-root',type=pathlib.Path);a=p.parse_args()
 g,asset,hashes=load(a.guide.resolve(),a.manifest_file,a.asset_root)
 rnd=Guide(g,asset);im=rnd.render();im.save(a.output,compress_level=4,optimize=False)
 if a.row_output:im.crop(rnd.row_rect).save(a.row_output,compress_level=4,optimize=False)
 if a.position_output:im.crop(rnd.board_rect).save(a.position_output,compress_level=4,optimize=False)
 report={'id':g['id'],'sha256':sha(a.output.read_bytes()),'size':im.size,'asset_hashes':hashes,'guide_sha256':sha(a.guide.read_bytes()),'feasibility':g.get('_feasibility_audit'),'alternative_next':[{'route':r['id'],'plans':r['_alternative_next']}for r in g['routes']],'board_layout_summary':[{'route':r['id'],'stages':[{'id':s['id'],'cells':len(s['_board_layout']['cells']),'options':len(s['_board_layout']['options']),'incoming_pairs':s['_board_layout']['incoming_pairs'],'visible_pairs':s['_board_layout']['visible_pairs'],'suppressed_downgrades':s['_board_layout']['suppressed_downgrades'],'coverage_actions':len(s['_board_layout']['coverage'])}for s in r['stages']]}for r in g['routes']], 'manifests':[{'id':r['id'],'sha256':r['_manifest_sha'],'boards':len(r['stages']),'transitions':len(r['_manifest']['transitions'])}for r in g['routes']]}
 if a.report:a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print(json.dumps({**{k:v for k,v in report.items()if k!='alternative_next'},'alternative_next_summary':[{'route':r['route'],'all_plans':len(r['plans']['all']),'visible_plans':sum(map(len,r['plans']['visible'].values()))}for r in report['alternative_next']]},ensure_ascii=False))
if __name__=='__main__':main()
