"""Synthetic data only: no external assets, no real guide or private source links."""
import copy,hashlib,importlib.util,io,json,tempfile,unittest
from pathlib import Path
if importlib.util.find_spec('PIL') and importlib.util.find_spec('jsonschema'):
    from PIL import Image
    import unified_guide as g
    from jsonschema.exceptions import ValidationError

@unittest.skipUnless(importlib.util.find_spec('PIL') and importlib.util.find_spec('jsonschema'),'Optional visual dependencies')
class UnifiedGuide(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.root=Path(self.d.name)
        self.board1=[['Alpha',1,1],['Beta',4,5]]
        self.board2=[['Gamma',1,1],['Beta',4,5],['Delta',4,7]]
        def stage(id,board,holders):
            return {'id':id,'board':[x[0] for x in board],'item_holders':holders}
        self.manifest={'stages':[stage('opening',self.board1,{'damage':'Alpha'}),stage('final',self.board2,{'damage':'Gamma'})],
                       'transitions':[{'from':'opening','to':'final','retained':['Beta'],'swaps':[{'out':'Alpha','in':'Gamma'}],'removed':[],'added':['Delta'],'item_transfers':[{'role':'damage','from':'Alpha','to':'Gamma'}]}]}
        self.guide={'schema_version':1,'scope':{'set':19,'patch':'19.2b','mode':'standard','region':'international'},'id':'synthetic','title':'Synthetic guide','subtitle':'Test','badge':'Test','stats':{'source':'Example','scope':'Synthetic 19.2b','caveat':'No game facts'},'commit':{'forceability':'Test','notes':['Example only']},'units':{u:[2,u] for u in ('Alpha','Beta','Gamma','Delta')},'role_items':{'damage':['Item']},
        'routes':[{'id':'main','manifest':'transition.json','stages':[{'id':'opening','level':2,'round':'2-1','title':'Opening','board':self.board1,'notes':[]},{'id':'final','level':3,'round':'3-2','title':'Final','board':self.board2,'notes':[]}],'final_roster':['Gamma','Beta','Delta']}], 'asset_manifests':['assets.json'],'sources':[{'label':'Synthetic source','url':'https://example.com/fixture'}],'source_lines':['Synthetic test.']}
        assets={}
        for i,name in enumerate(['Alpha','Beta','Gamma','Delta','Item']):
            filename=name+'.png';img=Image.new('RGB',(32,32),(i*30,40,80));img.save(self.root/filename)
            assets[name]={'file':filename,'source':'https://example.com/'+filename,'sha256':hashlib.sha256((self.root/filename).read_bytes()).hexdigest()}
        (self.root/'assets.json').write_text(json.dumps(assets))
    def load(self):
        (self.root/'guide.json').write_text(json.dumps(self.guide))
        (self.root/'transition.json').write_text(json.dumps(self.manifest))
        return g.load(self.root/'guide.json',strict_feasibility=False)
    def test_roundtrip_deterministic(self):
        a,assets,hashes=self.load()
        self.assertEqual(set(assets),{'Alpha','Beta','Gamma','Delta','Item'})
        if not g.v.REG.exists() or not g.v.BOLD.exists():self.skipTest('Install Noto CJK')
        im=g.Guide(a,assets).render();im2=g.Guide(a,assets).render()
        self.assertEqual(im.size,im2.size);self.assertEqual(im.tobytes(),im2.tobytes())
    def test_omitted_swap(self):
        self.manifest['transitions'][0]['swaps']=[]
        with self.assertRaisesRegex(ValueError,'outgoing'):self.load()
    def test_omitted_item_transfer(self):
        self.manifest['transitions'][0]['item_transfers']=[]
        with self.assertRaisesRegex(ValueError,'item transfer mismatch'):self.load()
    def test_overlapping_hex(self):
        self.guide['routes'][0]['stages'][1]['board'][1][1:]=[1,1]
        with self.assertRaisesRegex(ValueError,'board mismatch'):self.load()
    def test_bad_asset(self):
        (self.root/'Alpha.png').write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError,'asset mismatch'):self.load()
    def test_missing_source(self):
        self.guide['sources']=[]
        with self.assertRaises(ValidationError):self.load()

    def test_local_path_boundary(self):
        self.guide['routes'][0]['manifest']='../outside.json'
        with self.assertRaisesRegex(ValueError,'transition manifest outside asset root'): self.load()
    def test_roster_stage(self):
        self.guide['routes'][0]['roster_stage']='opening'
        self.guide['routes'][0]['final_roster']=['Alpha','Beta']
        record,_,_=self.load()
        self.assertEqual(record['routes'][0]['_roster_stage'],'opening')
    def test_png_equivalence_and_repeat(self):
        record,assets,_=self.load()
        if not g.v.REG.exists() or not g.v.BOLD.exists():self.skipTest('Install Noto CJK')
        image=g.Guide(record,assets).render()
        before,after,repeat=io.BytesIO(),io.BytesIO(),io.BytesIO()
        image.save(before,format='PNG',optimize=True)
        for buffer in (after,repeat):image.save(buffer,format='PNG',optimize=False,compress_level=4)
        self.assertEqual(after.getvalue(),repeat.getvalue())
        self.assertEqual(Image.open(before).tobytes(),Image.open(after).tobytes())
    def test_wrong_region(self):
        self.guide['scope']['region']='jcc-mainland'
        with self.assertRaisesRegex(ValueError,'international only'):self.load()
    def test_wrong_patch(self):
        self.guide['scope']['patch']='19.1'
        with self.assertRaisesRegex(ValueError,'stats patch mismatch'):self.load()
    def test_missing_scope(self):
        self.guide.pop('scope')
        with self.assertRaises(ValidationError):self.load()
    def test_duplicate_route(self):
        self.guide['routes'].append(copy.deepcopy(self.guide['routes'][0]))
        with self.assertRaisesRegex(ValueError,'duplicate routes'):self.load()
    def test_unknown_icon(self):
        self.guide['commit']['icons']=['Unknown']
        with self.assertRaisesRegex(ValueError,'missing assets'):self.load()
    def test_manifest_board_order(self):
        self.guide['routes'][0]['stages'][1]['board'].reverse()
        with self.assertRaisesRegex(ValueError,'ordering mismatch'):self.load()

    def test_shared_prefix_coordinate_moved(self):
        branch=copy.deepcopy(self.guide['routes'][0]);branch['id']='branch';branch['shared_prefix']=1
        branch['stages'][0]['board'][0][2]+=1
        self.guide['routes'].append(branch)
        with self.assertRaisesRegex(ValueError,'shared prefix coordinates mismatch'):self.load()

    def test_compact_anchor_missing(self):
        branch=copy.deepcopy(self.guide['routes'][0]);branch['id']='branch';branch['render_mode']='compact';branch['after_stage']='missing'
        self.guide['routes'].append(branch)
        with self.assertRaisesRegex(ValueError,'compact after_stage missing'):self.load()

    def test_shared_prefix_postfork_coordinate_moved(self):
        branch=copy.deepcopy(self.guide['routes'][0]);branch['id']='branch';branch['shared_prefix']=1
        branch['stages'][1]['board'][0][2]+=1
        self.guide['routes'].append(branch)
        self.load()

    def test_strict_actual_renderer_entry(self):
        # Rename synthetic fixture to genuine supported units and legal levels.
        rename={'Alpha':'Karthus','Beta':'Olaf','Gamma':'Draven','Delta':'Braum'}
        def replace(x):
            if isinstance(x,list):return [replace(y)for y in x]
            if isinstance(x,dict):return {rename.get(k,k):replace(v)for k,v in x.items()}
            return rename.get(x,x) if isinstance(x,str)else x
        self.guide=replace(self.guide);self.manifest=replace(self.manifest)
        self.guide['units']={k:[g.feasibility.UNITS[k][0],k]for k in rename.values()}
        self.guide['units']['Samira']=[2,'Samira'];self.guide['units']['Gnar']=[1,'Gnar']
        assets=json.loads((self.root/'assets.json').read_text());assets={rename.get(k,k):v for k,v in assets.items()};assets['Samira']=assets['Gnar']=assets['Olaf']
        (self.root/'assets.json').write_text(json.dumps(assets))
        a,b=self.guide['routes'][0]['stages']
        # A level-4 natural low-cost board; level-5 natural 3-cost carry.
        a['level']=4;a['board']=[['Karthus',1,1],['Olaf',4,5],['Gnar',3,2],['Samira',4,6]]
        b['level']=5;b['board']=[['Draven',1,1],['Olaf',4,5],['Braum',4,7],['Gnar',3,2],['Samira',4,6]]
        for st,ms in zip([a,b],self.manifest['stages']):
            ms['board']=[r[0]for r in st['board']]
            st['feasibility']={'kind':'exact_board','source':'https://example.com/fixture','source_board':ms['board'],'source_checked':'2026-12-31','source_method':'Synthetic test'}
        self.manifest['transitions'][0]['retained']=['Olaf','Gnar','Samira']
        self.guide['routes'][0]['final_roster']=self.manifest['stages'][1]['board']
        self.load() # legacy structural check passes despite impossible default opener
        with self.assertRaisesRegex(ValueError,'default_opener_highroll'):g.load(self.root/'guide.json')

    def test_ordered_subset_reversal_rejected(self):
        self.guide['role_items']['damage']=['Item','Other']
        self.guide['routes'][0]['stages'][0]['item_roles']={'damage':['Other','Item']}
        with self.assertRaisesRegex(ValueError,'ordered subset'):self.load()

    def test_stage_specific_items(self):
        self.guide['routes'][0]['stages'][0]['item_roles']={'damage':[]}
        record,asset,_=self.load()
        renderer=g.Guide(record,asset)
        self.assertEqual(renderer.items(record['routes'][0]['_manifest']['stages'][0]),{'Alpha':[]})
        self.assertEqual(renderer.items(record['routes'][0]['_manifest']['stages'][1]),{'Gamma':['Item']})
