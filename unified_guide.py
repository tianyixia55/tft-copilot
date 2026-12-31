#!/usr/bin/env python3
"""One icon-first renderer for a versioned TFT guide, no comp-specific code or network."""
import argparse, hashlib, json,math,pathlib,io
from PIL import Image, ImageDraw
from jsonschema import Draft202012Validator
P=pathlib.Path(__file__).resolve().parent
import visual_card as v
import transition_lint as lint
import stage_feasibility as feasibility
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
 needed=set(U)|{i for items in roles.values() for i in items}|set(g['commit'].get('icons',[]))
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
 asset={};hashes={}
 for raw in g['asset_manifests']:
  mf=resolve(guide.parent,raw);check(mf.is_relative_to(asset_root),'asset manifest outside project')
  for key,row in read(mf).items():
   if key not in needed or key in asset:continue
   path=resolve(mf.parent,row['file']);check(path.is_relative_to(asset_root),'asset outside project')
   check(row['source'].startswith('https://'),'invalid source')
   b=path.read_bytes();check(sha(b)==row['sha256'],'asset mismatch '+key);Image.open(io.BytesIO(b)).verify()
   asset[key]=b;hashes[key]=row['sha256']
 check(set(asset)==needed,'missing assets '+repr(sorted(needed-set(asset))))
 return g,asset,hashes
class Guide(v.Renderer):
 def __init__(self,g,asset):
  self.g=g;self.U=g['units'];self.roles=g['role_items'];super().__init__({'units':[dict(id=k,cost=x[0]) for k,x in self.U.items()]},asset)
  self.im=Image.new('RGB',(1200,12000),v.BG);self.d=ImageDraw.Draw(self.im);self.y=20;self.num=0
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
  y=self.y;self.rect(35,y,1130,195)
  if record:self.row_rect=(35,y,1166,y+196)
  step=1100//len(order);sz=min(100,step-26)
  for i,k in enumerate(order):
   xx=50+i*step;cx=xx+step//2
   stars=rt.get('stars',{}).get(k,2 if k in priority else None)
   ic(k,cx-sz//2,y+12,sz,stars=stars)
   if k in priority:self.rect(xx+6,y+7,28,28,v.BG,5);t(priority[k],xx+20,y+21,21,v.GOLD,True,'mm')
   t(self.U[k][1],cx,y+125,21,v.WHITE,True,'mm',maxw=step-4)
   its=items.get(k,[]);n=min(35,(step-10)//max(1,len(its)))
   for j,z in enumerate(its):ic(z,cx-(len(its)*n)//2+j*n,y+143,n-2)
   if not its:t(str(self.U[k][0])+'費',cx,y+160,23,v.SUB,True,'mm')
  self.y+=210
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
 def stage(self,st,man,tr,record=False):
  t=self.t;y=self.y;notes=st.get('notes',[])
  choices=st.get('feasibility',{}).get('slot_choices',[])
  choice_h=sum(68*len(slot['alternatives']) for slot in choices)
  h=365+choice_h
  if tr:
   # Reserve enough space for transitions, including wrapping additions and separate transfers.
   moves=130*len(tr['swaps'])+75*(len(tr['removed'])+len(tr['added']))
   h+=112+54*max(0,(moves-1)//980)
   extra=set((q['from'],q['to'],q.get('method',''))for q in tr['item_transfers'] if not(q['from'] and q['to'] and any(s['out']==q['from'] and s['in']==q['to'] for s in tr['swaps'])) and not(q['from'] is None and q['to'] in tr['added']))
   if extra:h+=56*math.ceil(len(extra)/3)
  self.rect(35,y,1130,h)
  t(st['round']+'  Lv'+str(st['level']),55,y+12,28,v.GOLD,True)
  t(st['title'],340,y+12,28,v.WHITE,True,maxw=800)
  self.board(st['board'],man,55,y+49,88)
  if record:self.board_rect=(35,y,1166,y+360)
  for i,n in enumerate(notes):t(n,770,y+84+i*43,25,v.MINT if i==0 else v.SUB,i==0,maxw=375)
  cy=y+350
  if choices:
   self.line(50,cy,1148,cy)
   for slot in choices:
    for j,alt in enumerate(slot['alternatives'],2):
     cy+=6
     t('1',60,cy+13,24,v.MINT,True);self.icon(slot['primary'],85,cy,49)
     t('OR',150,cy+13,24,v.GOLD,True);t(j,200,cy+13,24,v.GOLD,True);self.icon(alt['unit'],228,cy,49)
     move='同格替換' if not alt.get('reposition') else '換位 R%dC%d'%tuple(alt['reposition'])
     t(move+'｜'+alt['condition'],295,cy+13,23,v.SUB,maxw=850)
     cy+=62
  if tr:
   self.line(50,cy,1148,cy);end=self.transition(tr,man,55,cy+5);check(end<=y+h+5,'transition overflow')
  self.y=y+h+15
 def panel(self,p):
  t=self.t;ic=self.icon;y=self.y;rows=p['rows'];h=63+64*len(rows);self.rect(35,y,1130,h,'#253b42')
  t(p['title'],55,y+11,29,v.MINT,True)
  for j,row in enumerate(rows):
   yy=y+55+j*64;icons=row.get('icons',[])
   for i,k in enumerate(icons):ic(k,55+i*54,yy,48)
   tx=55+54*len(icons)+15;t(row['text'],tx,yy+12,24,v.SUB,maxw=1137-tx)
  self.y+=h+15
 def compact(self,rt):
  t=self.t;ic=self.icon;m=rt['_manifest'];y=self.y
  self.rect(35,y,1130,54,'#243b40');t(rt.get('title',rt['id']),55,y+9,27,v.MINT,True);self.y+=66
  for i,tr in enumerate(m['transitions']):
   y=self.y
   simple=(not tr['item_transfers'] and 130*len(tr['swaps'])+75*(len(tr['added'])+len(tr['removed']))<=430)
   if simple:
    self.rect(35,y,1130,98,'#21313f')
    t(rt['stages'][i+1]['title'],55,y+6,23,v.GOLD,True,maxw=1090)
    yy=y+34;t('留',55,yy+14,21,v.MINT,True)
    for j,k in enumerate(tr['retained']):ic(k,100+j*48,yy,42)
    xx=570;t('換／加',xx,yy+12,21,v.GOLD,True);xx+=92
    for row in tr['swaps']:
     ic(row['out'],xx,yy,42);self.arrow(xx+45,yy+21);ic(row['in'],xx+68,yy,42);xx+=118
    for k in tr['removed']:t('−',xx,yy+10,22,v.RED,True);ic(k,xx+20,yy,42);xx+=68
    for k in tr['added']:t('+',xx,yy+10,22,v.GOLD,True);ic(k,xx+20,yy,42);xx+=68
    self.y+=110
   else:
    self.rect(35,y,1130,225,'#21313f');t(rt['stages'][i+1]['title'],55,y+8,25,v.GOLD,True,maxw=1090);end=self.transition(tr,m['stages'][i+1],55,y+43);check(end<=y+225,'compact transition overflow');self.y+=237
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
  self.section('成型陣容與裝備','英雄優先級 ①②③；單位內裝備由左至右 1→2→3');self.roster(main,True)
  for p in g.get('panels',[]):
   if p.get('after_stage')=='roster':self.panel(p)
  self.section('各階段站位・換牌與裝備','同格 OR 由優先到備選；裝備左至右，非此時必須齊裝')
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
  self.y+=8;check(self.y<12000,'image height exceeds max')
  return self.im.crop((0,0,1200,self.y))
def main():
 p=argparse.ArgumentParser();p.add_argument('--guide',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);p.add_argument('--row-output',type=pathlib.Path);p.add_argument('--position-output',type=pathlib.Path);p.add_argument('--manifest-file',action='append');p.add_argument('--report',type=pathlib.Path);p.add_argument('--asset-root',type=pathlib.Path);a=p.parse_args()
 g,asset,hashes=load(a.guide.resolve(),a.manifest_file,a.asset_root)
 rnd=Guide(g,asset);im=rnd.render();im.save(a.output,compress_level=4,optimize=False)
 if a.row_output:im.crop(rnd.row_rect).save(a.row_output,compress_level=4,optimize=False)
 if a.position_output:im.crop(rnd.board_rect).save(a.position_output,compress_level=4,optimize=False)
 report={'id':g['id'],'sha256':sha(a.output.read_bytes()),'size':im.size,'asset_hashes':hashes,'guide_sha256':sha(a.guide.read_bytes()),'feasibility':g.get('_feasibility_audit'),'manifests':[{'id':r['id'],'sha256':r['_manifest_sha'],'boards':len(r['stages']),'transitions':len(r['_manifest']['transitions'])}for r in g['routes']]}
 if a.report:a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
