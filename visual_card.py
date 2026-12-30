"""Offline, deterministic TFT visual card renderer. Source ingestion is explicitly separate."""
from pathlib import Path
import argparse, hashlib, io, json, math, time
from PIL import Image, ImageDraw, ImageFont

W=1200
BG='#0f1725'; PANEL='#192638'; P2='#223249'; LINE='#314861'; GOLD='#fac575'; MINT='#80e2c3'; WHITE='#edf5ff'; SUB='#adbed0'; RED='#ff9f91'; BLACK='#111722'
COLORS={1:'#adbacb',2:'#64dfa4',3:'#63a9fa',4:'#d18aff',5:'#f1c05d'}
REG=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
BOLD=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
def sha(b): return hashlib.sha256(b).hexdigest()
def canonical(v): return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def neighbors(r,c):
    offsets=(-1,0) if r%2 else (0,1)
    return {(rr,cc) for rr,cc in [(r,c-1),(r,c+1)]+[(r+dr,c+dc) for dr in (-1,1) for dc in offsets] if 1<=rr<=4 and 1<=cc<=7}
def validate(m,expected=None):
    if m.get('schema_version')!=1: raise ValueError('unsupported schema')
    scope=m['scope']
    if any(k not in scope for k in ('set','patch','mode','region')): raise ValueError('incomplete scope')
    if expected is not None and canonical(expected)!=canonical(scope): raise ValueError('scope mismatch')
    if not m.get('id') or not m.get('source'): raise ValueError('missing source provenance')
    units=m['units']; ids=[u['id'] for u in units]
    if len(set(ids))!=len(ids) or not (1<=len(ids)<=10): raise ValueError('invalid units')
    for u in units:
        if not 1<=u['cost']<=5 or len(u.get('items',[]))>3: raise ValueError('bad roster unit')
    board=m.get('board',[]); cells={(x['r'],x['c']): x['id'] for x in board}
    if board and (len(cells)!=len(board) or set(cells.values())!=set(ids) or len(board)!=len(ids) or any(not (1<=r<=4 and 1<=c<=7) for r,c in cells)): raise ValueError('board must exactly match roster, no overlaps')
    if m.get('isolated') and not board: raise ValueError('isolation requires board')
    for x in m.get('isolated',[]):
        pos=next((p for p,k in cells.items() if k==x),None)
        if pos is None or neighbors(*pos)&cells.keys(): raise ValueError(f'isolation violated: {x}')
    for row in m.get('timeline',[]):
        if len(row.get('units',[]))>int(row['level']) or not 1<=int(row['level'])<=10: raise ValueError('stage roster exceeds level')
    return m
def keys(m):
    out=set()
    def use(items): out.update(items)
    for u in m['units']: use([u['id']]+u.get('items',[]))
    for s in m.get('timeline',[]):
        use(s.get('units',[]))
        for r in s.get('replacements',[]): use([r[k] for k in ('out','in') if r.get(k)])
    for x in m.get('unlocks',[]): use([x['id']]+[a['id'] for a in x.get('example',[])])
    for x in m.get('flex',[]):
        use([x['id']]+x.get('items',[]))
        for group in x.get('groups',[]): use(group)
    for recipe in m.get('recipes',[]): use(recipe)
    for x in m.get('augments',[]): use([x['id']])
    return sorted(out)
def assets_for(m, manifests):
    files={}; entries={}
    for p in manifests:
        p=Path(p)
        for k,v in json.loads(p.read_text()).items():
            if k in keys(m):
                f=(p.parent/v['file']).resolve()
                if not f.is_relative_to(p.parent.resolve()): raise ValueError('asset path escapes cache')
                if not str(v.get('source','')).startswith('https://'): raise ValueError('asset lacks source')
                b=f.read_bytes()
                if sha(b)!=v['sha256']: raise ValueError('bad asset hash '+k)
                if k in entries and entries[k]!=v['sha256']: raise ValueError('conflicting asset '+k)
                entries[k]=v['sha256']; files[k]=b
    return files,entries
class Renderer:
    def __init__(self,m,assets):
        self.m=m;self.assets=assets;self.fonts={};self.cost={u['id']:u['cost'] for u in m['units']};self.icon_cache={}
        self.im=Image.new('RGB',(W,6500),BG);self.d=ImageDraw.Draw(self.im);self.y=20
    def font(self,s,b=False):
        if (s,b) not in self.fonts:self.fonts[s,b]=ImageFont.truetype(str(BOLD if b else REG),s,index=3)
        return self.fonts[s,b]
    def t(self,s,x,y,size=26,color=WHITE,b=False,anchor=None,maxw=None):
        s=str(s)
        while maxw and self.d.textlength(s,font=self.font(size,b))>maxw and size>15:size-=1
        if maxw and self.d.textlength(s,font=self.font(size,b))>maxw:
            while s and self.d.textlength(s+'…',font=self.font(size,b))>maxw:s=s[:-1]
            s+='…'
        self.d.text((x,y),s,font=self.font(size,b),fill=color,anchor=anchor)
    def rect(self,x,y,w,h,fill=PANEL,r=18):self.d.rounded_rectangle((x,y,x+w,y+h),radius=r,fill=fill)
    def line(self,x,y,x2,y2):self.d.line((x,y,x2,y2),fill=LINE,width=2)
    def head(self,n,label,sub=''):
        y=self.y;self.rect(35,y,55,45,GOLD,11);self.t(n,62,y+22,28,BG,True,'mm');self.t(label,106,y-1,37,WHITE,True,maxw=510)
        self.t(sub,1160,y+13,24,SUB,False,'ra',maxw=510);self.y+=53
    def load(self,k,s):
        if k not in self.assets:return None
        if (k,s) not in self.icon_cache:self.icon_cache[k,s]=Image.open(io.BytesIO(self.assets[k])).convert('RGBA').resize((s,s),Image.Resampling.LANCZOS)
        return self.icon_cache[k,s]
    def icon(self,k,x,y,s,stars=None,highlight=False,hexagon=False):
        a=self.load(k,s);color=GOLD if highlight else COLORS.get(self.cost.get(k),LINE)
        if a is None:
            self.rect(x,y,s,s,P2,8);self.t('?',x+s/2,y+s/2-9,24,RED,True,'mm');self.t(k,x+s/2,y+s-12,14,SUB,False,'mm',maxw=s-4);return
        mask=Image.new('L',(s,s));m=ImageDraw.Draw(mask)
        if hexagon:
            poly=lambda cx,cy,r:[(cx+r*math.cos(math.radians(60*i-90)),cy+r*math.sin(math.radians(60*i-90))) for i in range(6)]
            m.polygon(poly(s/2,s/2,s/2-1),fill=255)
            self.im.paste(a,(int(x),int(y)),mask);self.d.polygon(poly(x+s/2,y+s/2,s/2-2),outline=color,width=3)
        else:
            m.rounded_rectangle((0,0,s-1,s-1),radius=max(5,s//12),fill=255);self.im.paste(a,(int(x),int(y)),mask)
            self.d.rounded_rectangle((x,y,x+s-1,y+s-1),radius=max(5,s//12),outline=color,width=3 if s>=75 else 2)
        if stars:self.rect(x+2,y+s-20,s-4,18,BLACK,4);self.t('★'*stars,x+s/2,y+s-11,16,GOLD,True,'mm')
    def arrow(self,x,y):self.t('→',x,y,28,MINT,True,'mm')
    def render(self):
        m=self.m;d=self.d;t=self.t;ic=self.icon
        d.rectangle((0,0,W,9),fill=GOLD);t('TFT COPILOT / 視覺陣容卡',38,23,24,MINT,True);t(m['title'],35,52,59,WHITE,True,maxw=890)
        self.rect(945,58,218,63,GOLD,13);t(f"{m.get('tier','—')} • Lv {m.get('target_level','—')}",1054,89,33,BG,True,'mm')
        t(m.get('subtitle',str(m['scope']['patch'])),40,126,30,SUB,True,maxw=1120);t(m.get('stats','數據未核實'),40,164,24,SUB,maxw=1120);self.y=204
        self.head('01','成形陣容 • 核心裝','★ 升星目標 / ①–④ 裝備順序')
        y=self.y;us=m['units'];n=len(us);self.rect(35,y,1130,201);col=1110/n;size=min(112,int(col)-8)
        for i,u in enumerate(us):
            x=int(45+i*col);cx=int(x+col/2);p=u.get('priority');stars=u.get('stars')
            if p:t(str(p),x+18,y+18,24,GOLD,True,'mm')
            if stars:t('★'*stars,cx,y+18,22,GOLD,True,'mm')
            ic(u['id'],cx-size//2,y+38,size)
            items=u.get('items',[]);z=min(40,int((col-12)/3));width=len(items)*z+4*max(0,len(items)-1)
            for j,k in enumerate(items):ic(k,cx-width//2+j*(z+4),y+155,z)
            if not items:t(str(u['cost'])+'費',cx,y+173,23,COLORS[u['cost']],True,'mm')
        self.y+=223;self.head('02','站位',m.get('position_label','未核實'))
        y=self.y;self.rect(35,y,1130,364)
        positions={(x['r'],x['c']):x['id'] for x in m.get('board',[])}
        safe=set()
        for p,k in positions.items():
            if k in m.get('isolated',[]):safe|=neighbors(*p)
        if positions:
            for r in range(1,5):
                for c in range(1,8):
                    cx=91+(c-1)*98+(49 if r%2==0 else 0);cy=y+49+(r-1)*84
                    poly=[(cx+50*math.cos(math.radians(60*i-90)),cy+50*math.sin(math.radians(60*i-90))) for i in range(6)]
                    d.polygon(poly,fill='#253a4b' if (r,c) in safe else '#142333',outline='#4d7d75' if (r,c) in safe else LINE,width=2)
                    if (r,c) in positions:ic(positions[r,c],cx-43,cy-43,86,highlight=positions[r,c] in m.get('isolated',[]),hexagon=True)
        else:t('站位未核實',420,y+180,40,SUB,True,'mm')
        self.line(800,y+19,800,y+345)
        for i,k in enumerate(m.get('isolated',[])[:3]):ic(k,835+i*96,y+36,80,highlight=True)
        note=m.get('position_note','靜態參考，非勝率最佳證明')
        for i,s in enumerate(note.split('\n')[:5]):t(s,830,y+(145 if m.get('isolated') else 55)+i*38,29,MINT if not i else SUB,not i,maxw=305)
        self.y+=386;self.head('03','升等與過渡',m.get('timeline_label','階段參考'))
        y=self.y;rows=m.get('timeline',[])
        self.rect(35,y,1130,max(110,len(rows)*92+61))
        for i,row in enumerate(rows):
            yy=y+10+i*92;self.rect(50,yy,178,77,P2,13);t(row['stage'],139,yy+20,25,GOLD,True,'mm',maxw=160);t('Lv'+str(row['level']),139,yy+53,28,WHITE,True,'mm')
            ids=row.get('units',[]);s=min(64,560//max(1,len(ids))-5)
            for j,k in enumerate(ids):ic(k,247+j*(s+7),yy+4,s)
            repl=row.get('replacements',[])
            for j,z in enumerate(repl[:2]):
                ry=yy+3+j*37
                if z.get('out'):ic(z['out'],825,ry,34)
                self.arrow(876,ry+17)
                if z.get('in'):ic(z['in'],897,ry,34)
            t(row.get('note',''),940 if repl else 825,yy+20,24,MINT,True,maxw=200 if repl else 308)
            self.line(241,yy+86,1140,yy+86)
        t(m.get('timeline_note','未核實過渡：不填造棋子。' if not rows else ''),57,y+max(52,len(rows)*92+17),24,SUB,maxw=1085)
        self.y+=max(110,len(rows)*92+61)+20
        for u in m.get('unlocks',[]):
            y=self.y;self.rect(35,y,1130,106,'#24483f');ic(u['id'],53,y+15,74,highlight=True)
            t(u.get('condition','解鎖條件待核實'),147,y+13,31,MINT,True,maxw=980)
            t(u.get('note',''),147,y+57,24,SUB,maxw=980)
            ex=u.get('example',[])
            for i,a in enumerate(ex[:4]):ic(a['id'],840+i*72,y+52,48,stars=a.get('stars'))
            self.y+=120
        self.head('04','裝備替換 • 散件取捨','圖示為一般參考')
        flex=m.get('flex',[]);recipes=m.get('recipes',[]);y=self.y;rh=76*((len(recipes)+3)//4);self.rect(35,y,1130,max(93,76*len(flex)+20)+rh)
        for i,entry in enumerate(flex):
            yy=y+10+76*i;ic(entry['id'],53,yy,58);its=entry.get('items',[])
            xx=130
            groups=entry.get('groups',[its]);
            for g,group in enumerate(groups):
                if g: t('＋',xx+15,yy+28,26,MINT,True,'mm');xx+=32
                for j,k in enumerate(group):
                    if j and entry.get('alternatives'): t('／',xx+8,yy+28,24,SUB,True,'mm');xx+=16
                    ic(k,xx,yy+5,48);xx+=56
            nx=max(xx+10,430);t(entry.get('note',''),nx,yy+17,24,SUB,maxw=max(1,1120-nx))
            self.line(52,yy+68,1148,yy+68)
        if not flex:t('替換裝備尚未核實',56,y+23,28,SUB)
        for i,recipe in enumerate(recipes):
            xx=57+(i%4)*274;yy=y+max(93,76*len(flex)+20)+4+(i//4)*76
            if len(recipe)!=3:raise ValueError('recipe must have two components and result')
            ic(recipe[0],xx,yy,41);t('+',xx+51,yy+20,23,SUB,True,'mm');ic(recipe[1],xx+65,yy,41);self.arrow(xx+131,yy+20);ic(recipe[2],xx+152,yy-5,50)
        self.y+=max(93,76*len(flex)+20)+rh+20;self.head('05','海克斯',m.get('augment_label','來源／參考'))
        y=self.y;aug=m.get('augments',[]);self.rect(35,y,1130,127)
        for i,a in enumerate(aug[:10]):
            col=1110/max(1,len(aug[:10]));cx=int(45+(i+.5)*col);ic(a['id'],cx-35,y+11,70);t(a.get('label',a['id']),cx,y+99,21,WHITE,False,'mm',maxw=col-3)
        if not aug:t('海克斯尚未核實',56,y+48,29,SUB)
        self.y+=143
        if set(keys(m))-self.assets.keys():t('缺圖：以問號標示，未生成替代圖像。',37,self.y,20,RED);self.y+=28
        for s in m.get('footer',[]):t(s,37,self.y,20,SUB,maxw=1120);self.y+=27
        return self.im.crop((0,0,W,self.y+16))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('card',type=Path);ap.add_argument('--assets',type=Path,action='append',required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--cache',type=Path);ap.add_argument('--scope-json');ap.add_argument('--no-cache',action='store_true')
    args=ap.parse_args();start=time.perf_counter()
    m=validate(json.loads(args.card.read_text()),json.loads(args.scope_json) if args.scope_json else None)
    files,entries=assets_for(m,args.assets)
    key=sha(canonical([m,entries,sha(Path(__file__).read_bytes()),sha(REG.read_bytes()),sha(BOLD.read_bytes())]))
    cached=args.cache/key if args.cache else None;meta=cached.with_suffix('.json') if cached else None
    hit=False
    if cached and not args.no_cache and cached.exists() and meta.exists():
        b=cached.read_bytes();hit=json.loads(meta.read_text()).get('sha256')==sha(b)
    if not hit:
        im=Renderer(m,files).render();stream=io.BytesIO();im.save(stream,format='PNG',optimize=True);b=stream.getvalue()
        if cached and not args.no_cache:
            cached.parent.mkdir(parents=True,exist_ok=True);cached.write_bytes(b);meta.write_text(json.dumps({'sha256':sha(b)}))
    args.out.write_bytes(b)
    print(json.dumps({'cache_hit':hit,'asset_hits':len(files),'missing_assets':sorted(set(keys(m))-files.keys()),'sha256':sha(b),'elapsed_ms':(time.perf_counter()-start)*1000,'bytes':len(b)},ensure_ascii=False))
if __name__=='__main__':main()
