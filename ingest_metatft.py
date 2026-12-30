"""Normalize an observed MetaTFT browser snapshot and acquire only its public image URLs.
No model or proprietary API required. Source metadata supplied explicitly; optional separate
enrichment JSON supplies sourced stage/strategy/rules data unavailable in DOM.
"""
import argparse,hashlib,io,json,re,subprocess
from pathlib import Path
from urllib.parse import urlparse
from PIL import Image
from visual_card import validate
CDN='https://cdn.metatft.com/file/metatft/'
def original(src):
    if not src: return None
    i=src.find(CDN)
    if i<0:return None
    u=src[i:]
    p=urlparse(u)
    if p.scheme!='https' or p.netloc!='cdn.metatft.com' or not p.path.startswith('/file/metatft/'):return None
    if p.query or p.fragment or '..' in p.path:return None
    return u
def normalize(raw,scope,checked,title=None):
    row=raw['row'];rid=row['name']
    if not re.fullmatch(r'DA_[A-Za-z0-9_]+(?:-DA_[A-Za-z0-9_]+)+',rid):raise ValueError('unexpected exact comp id')
    lines=row['text'].splitlines();tier=lines[0];name=lines[1]
    checked_level=raw.get('level',len(raw['board']))
    if checked_level!=len(raw['board']):raise ValueError('wrong selected board level')
    lv=re.search(r'lvl\s+(\d+)',row['text'],re.I)
    if not lv:raise ValueError('unknown reroll level')
    roster={};images={}
    for u in row['units']:
        cost=re.search(r'UnitImageContainer([1-5])\b',u['cost'])
        if not cost or u['name'] in roster:raise ValueError('unknown/duplicate unit')
        item={'id':u['name'],'cost':int(cost[1]),'items':[]}
        if u.get('stars'):item['stars']=u['stars']
        roster[u['name']]=item
        src=original(u['src'])
        if src:images[u['name']]=src
    current=None
    for im in row['images']:
        src=original(im.get('src'));name_i=im.get('alt')
        if not src or not name_i:continue
        if '/champions/' in src:
            current=name_i if name_i in roster else None
        elif '/items/' in src and current:
            roster[current]['items'].append(name_i);images[name_i]=src
    if any(len(v['items'])>3 for v in roster.values()):raise ValueError('unknown item grouping')
    board=[]
    for b in raw['board']:
        h=re.fullmatch(r'Hex_(\d+)',b['hex'])
        if not h or not 0<=int(h[1])<28:raise ValueError('unknown hex')
        n=int(h[1]);board.append({'r':n//7+1,'c':n%7+1,'id':b['name']})
        src=original(b.get('src'))
        if src:images[b['name']]=src
    def stat(label):
        try:return lines[lines.index(label)+1]
        except (ValueError,IndexError):return '未核實'
    out={'schema_version':1,'scope':scope,'id':rid,'title':title or lines[1],
        'tier':tier,'target_level':int(lv[1]),'subtitle':f"{scope['patch']} • 來源陣容",
        'stats':f"MetaTFT {checked}｜{stat('Avg Place')} 平均｜{stat('Top 4 Rate')} 前四｜{stat('Win Rate')} 吃雞",
        'source':{'url':'https://www.metatft.com/comps#'+rid,'checked_at':checked,'positioning':'observed source SVG, not optimality proof','timeline':'not normalized: independently source stage recommendations'},
        'units':list(roster.values()),'board':board,'position_label':f'MetaTFT {checked_level}級原圖・參考',
        'position_note':'來源站位。\n非最佳站位證明。','timeline':[],'timeline_label':'待核實',
        'timeline_note':'過渡尚未核實；不填造。','footer':['來源 MetaTFT；未核實的細節保留空白。']}
    # Levelling only: stage medians are separate from unevidenced board progression.
    sections=raw.get('details','').splitlines()
    if any(x.startswith('Levelling:') for x in sections):
        tail=sections[next(i for i,x in enumerate(sections) if x.startswith('Levelling:'))+1:]
        for i,s in enumerate(tail):
            q=re.fullmatch(r'Lvl (\d+)',s)
            if not q or i+1>=len(tail):continue
            next_s=tail[i+1]
            if next_s=='-' or re.fullmatch(r'\d+-\d+',next_s):
                out['timeline'].append({'level':int(q[1]),'stage':next_s,'units':[],'note':'來源等級中位數'})
        if out['timeline']:
            out['timeline_label']='MetaTFT 實際階段中位數'
            out['timeline_note']='等級時間為歷史資料；過渡陣容尚未核實。'
            out['source']['timeline']='observed MetaTFT levelling stage medians, no inferred transition rookies'
    return validate(out),images
def cache_images(images,directory):
    directory.mkdir(parents=True,exist_ok=True);p=directory/'asset_manifest.json'
    existing=json.loads(p.read_text()) if p.exists() else {};result={};hits=0
    for k,url in images.items():
        old=existing.get(k,{});f=directory/old.get('file','missing')
        if old.get('source')==url and f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest()==old.get('sha256'):
            result[k]=old;hits+=1;continue
        b=subprocess.run(['curl','--fail','--silent','--show-error','--max-time','30','--max-filesize','5000000',url],check=True,capture_output=True).stdout
        im=Image.open(io.BytesIO(b));im.verify();im=Image.open(io.BytesIO(b))
        digest=hashlib.sha256(b).hexdigest();suffix={'PNG':'.png','JPEG':'.jpg','WEBP':'.webp'}.get(im.format)
        if not suffix:raise ValueError('unsupported image')
        name=digest+suffix;(directory/name).write_bytes(b)
        result[k]={'file':name,'source':url,'sha256':digest,'dimensions':list(im.size)}
        # Save accepted assets in cache incrementally, so failed ingestion can resume.
        p.write_text(json.dumps({**existing,**result},indent=2,ensure_ascii=False))
    p.write_text(json.dumps({**existing,**result},indent=2,ensure_ascii=False))
    return {'asset_hits':hits,'asset_misses':len(result)-hits}
def main():
    a=argparse.ArgumentParser();a.add_argument('snapshot',type=Path);a.add_argument('--scope-json',required=True);a.add_argument('--date',required=True);a.add_argument('--title');a.add_argument('--out',required=True,type=Path);a.add_argument('--asset-cache',type=Path)
    x=a.parse_args();m,imgs=normalize(json.loads(x.snapshot.read_text()),json.loads(x.scope_json),x.date,x.title)
    x.out.write_text(json.dumps(m,indent=2,ensure_ascii=False));print(json.dumps({'assets':len(imgs),**(cache_images(imgs,x.asset_cache) if x.asset_cache else {})}))
if __name__=='__main__':main()
