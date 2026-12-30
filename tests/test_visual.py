"""Generic source-normalization and offline visual validation tests (synthetic records only)."""
import copy,importlib.util,json,tempfile,unittest
from pathlib import Path
if importlib.util.find_spec('PIL'):
    import visual_card as v
    import ingest_metatft as ingest

@unittest.skipUnless(importlib.util.find_spec('PIL'),'Optional visual dependency: install Pillow')
class Visual(unittest.TestCase):
    def setUp(self):
        self.scope={'set':19,'patch':'19.2b','mode':'standard','region':'international'}
        self.card={'schema_version':1,'scope':self.scope,'id':'synthetic','title':'Example','source':{'url':'https://example.com'},'units':[{'id':'Alpha','cost':3},{'id':'Beta','cost':2}],'board':[{'r':1,'c':5,'id':'Alpha'},{'r':3,'c':5,'id':'Beta'}],'isolated':['Alpha']}
    def test_scope(self):
        v.validate(self.card,self.scope)
        with self.assertRaisesRegex(ValueError,'scope mismatch'):v.validate(self.card,{**self.scope,'patch':'other'})
    def test_staggered_diagonals(self):
        self.assertEqual(v.neighbors(1,5),{(1,4),(1,6),(2,4),(2,5)})
        self.assertIn((1,5),v.neighbors(2,4))
        for r,c in [(2,5),(2,4),(1,4),(1,6)]:
            m=copy.deepcopy(self.card);m['board'][1].update(r=r,c=c)
            with self.assertRaisesRegex(ValueError,'isolation violated'):v.validate(m)
    def test_duplicate_board(self):
        self.card['board'][1].update(r=1,c=5)
        with self.assertRaisesRegex(ValueError,'board'):v.validate(self.card)
    def test_missing_assets(self):
        a,e=v.assets_for(self.card,[])
        self.assertEqual({},a); self.assertEqual({},e)
        self.assertEqual({'Alpha','Beta'},set(v.keys(self.card))-a.keys())
    def test_source_normalize(self):
        root=ingest.CDN
        raw={'row':{'name':'DA_Synthetic-DA_Example','text':'A\nExample\nlvl 6\nEasy\nAvg Place\n4.0\nTop 4 Rate\n50%\nWin Rate\n10%','units':[{'name':'Alpha','cost':'UnitImageContainer3','src':root+'champions/a.png','stars':3},{'name':'Beta','cost':'UnitImageContainer2','src':root+'champions/b.png'}],'images':[{'alt':'Alpha','src':root+'champions/a.png'},{'alt':'Example Item','src':root+'items/item.png'},{'alt':'Beta','src':root+'champions/b.png'}]},'board':[{'name':'Alpha','hex':'Hex_4','src':root+'champions/a.png'},{'name':'Beta','hex':'Hex_18','src':root+'champions/b.png'}],'level':2,'details':'Levelling: lvl 6\nLvl 4\n-\nLvl 6\n3-2'}
        m,a=ingest.normalize(raw,self.scope,'2026-12-29')
        self.assertEqual(['Example Item'],m['units'][0]['items'])
        self.assertEqual([],m['units'][1]['items'])
        self.assertEqual([{'r':1,'c':5,'id':'Alpha'},{'r':3,'c':5,'id':'Beta'}],m['board'])
        self.assertEqual('3-2',m['timeline'][1]['stage'])
        self.assertEqual([],m['timeline'][1]['units'])
        self.assertEqual(3,len(a));self.assertIsNone(ingest.original('https://example.com/private'))
    def test_bad_asset_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'a.png').write_bytes(b'not image')
            (p/'manifest.json').write_text(json.dumps({'Alpha':{'file':'a.png','sha256':'invalid','source':'https://example.com/a.png'}}))
            with self.assertRaisesRegex(ValueError,'bad asset hash'):v.assets_for(self.card,[p/'manifest.json'])
    def test_render_missing_data(self):
        if not v.REG.exists() or not v.BOLD.exists():self.skipTest('Install Noto CJK fonts')
        a=v.Renderer(self.card,{}).render();b=v.Renderer(self.card,{}).render()
        self.assertEqual(a.size,b.size); self.assertEqual(a.tobytes(),b.tobytes())
