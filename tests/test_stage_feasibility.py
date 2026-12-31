"""Hard and soft feasibility failures on source-independent synthetic records."""
import copy,json,unittest
import stage_feasibility as f

URL='https://example.com/source'
def stage(id,level,units,notes=(),round='3-2',w=None,**extra):
 v={'kind':'exact_board','source':URL,'source_board':list(units),'source_checked':'2026-12-31','source_method':'Test fixture','conditions':list(notes)}
 if w:v['unlock_witnesses']=w
 v.update(extra)
 return {'id':id,'round':round,'level':level,'board':[[u,1+i//7,1+i%7]for i,u in enumerate(units)],'title':id,'notes':list(notes),'feasibility':v}
def witness(level,rows,**extra):
 return {'level':level,'board':[{'unit':u,'stars':s,'items':i}for u,s,i in rows],**extra}
def guide(stages,**extra):
 u={k:[v[0],k]for k,v in f.UNITS.items()}
 d={'scope':dict(zip(('set','patch','mode','region'),f.FACT_SCOPE)),'units':u,'sources':[{'url':URL}],'commit':{'notes':[]},'routes':[{'id':'main','stages':stages}]}
 d.update(extra)
 return d
def codes(g):return {x['code'] for x in f.audit(g)['errors']}
class StageFeasibility(unittest.TestCase):
 def test_regular_default(self):
  self.assertEqual(codes(guide([stage('4',4,['Gnar','Olaf','Taric','Karthus'],round='2-1')])),set())
 def test_original_draven_samira_default_rejected_even_with_valid_witness(self):
  w={'Samira':witness(4,[('Gnar',1,2)])}
  g=guide([stage('4',4,['Gnar','Olaf','Taric','Samira'],notes=['Unlocked first'],round='2-1',w=w)])
  self.assertIn('default_opener_highroll',codes(g))
 def test_original_morde_vayne_level6(self):
  g=guide([stage('6',6,['Taric','Olaf','Annie','Gnar','Karthus','Vayne'])])
  self.assertIn('unlock_level',codes(g))
 def test_zero_shop_odds(self):
  g=guide([stage('4',4,['Gnar','Olaf','Taric','Yorick'])])
  self.assertIn('zero_shop_odds',codes(g))
 def test_natural_4cost_level7(self):
  g=guide([stage('7',7,['Olaf','Gnar','Karthus','Annie','Taric','Viego','Yorick'])])
  self.assertEqual(codes(g),set())
 def test_wrong_cost(self):
  g=guide([stage('4',4,['Gnar','Olaf','Taric','Illaoi'])])
  g['units']['Illaoi'][0]=4
  self.assertIn('wrong_cost',codes(g))
 def test_missing_stage_source(self):
  g=guide([stage('4',4,['Gnar','Olaf','Taric','Karthus'])]);g['routes'][0]['stages'][0].pop('feasibility')
  self.assertIn('missing_stage_evidence',codes(g))
 def test_false_exact_roster(self):
  g=guide([stage('4',4,['Gnar','Olaf','Taric','Karthus'],source_board=['Gnar','Olaf','Taric','Annie'])])
  self.assertIn('not_exact_board',codes(g))
 def test_unlinked_source(self):
  g=guide([stage('4',4,['Gnar','Olaf','Taric','Karthus'],source='https://somewhere.example/else')])
  self.assertIn('unlinked_source',codes(g))
 def test_missing_review(self):
  g=guide([stage('4',4,['Gnar','Olaf','Taric','Karthus'],source_checked='')])
  self.assertIn('missing_source_review',codes(g))
 def test_hidden_condition(self):
  g=guide([stage('4',4,['Gnar','Olaf','Taric','Karthus'],conditions=['Hidden'])])
  self.assertIn('hidden_condition',codes(g))
 def test_valid_conditional_kobuko(self):
  g=guide([stage('4',4,['Ziggs','Kobuko','Taric','Renekton'],notes=['2-star Ziggs and item'],w={'Kobuko':witness(4,[('Ziggs',2,1)])})])
  self.assertEqual(codes(g),set())
 def test_kobuko_without_stars(self):
  g=guide([stage('4',4,['Ziggs','Kobuko','Taric','Renekton'],notes=['2-star Ziggs and item'],w={'Kobuko':witness(4,[('Ziggs',1,1)])})])
  self.assertIn('invalid_witness',codes(g))
 def test_lulu_requires_prior_kobuko_and_10_casts(self):
  first=stage('4',4,['Ziggs','Kobuko','Taric','Renekton'],round='2-1',notes=['Kobuko unlocked'],w={'Kobuko':witness(4,[('Ziggs',2,1)])})
  w={'Lulu':witness(6,[('Ziggs',2,1),('Kobuko',1,0)],progress=10)}
  second=stage('6',6,['Ziggs','Lulu','Taric','Renekton','Annie','Syndra'],notes=['Lulu unlocked'],w=w)
  self.assertEqual(codes(guide([first,second])),set())
  second['feasibility']['unlock_witnesses']['Lulu']['progress']=9
  self.assertIn('invalid_witness',codes(guide([first,second])))
 def test_vayne_witness_requires_distinct_five_stars(self):
  row=[('Gnar',2,0),('Draven',2,0),("Kai'Sa",1,0)]
  st=stage('7',7,['Vayne','Gnar','Draven',"Kai'Sa",'Braum','Amumu','Gragas'],notes=['Vayne unlocked'],w={'Vayne':witness(7,row)})
  self.assertEqual(codes(guide([st])),set())
  st['feasibility']['unlock_witnesses']['Vayne']=witness(7,[('Gnar',2,0),('Gnar',2,0),("Kai'Sa",1,0)])
  self.assertIn('invalid_witness',codes(guide([st])))
 def test_morde_unlock_guaranteed_shop_slot(self):
  # Unlock guarantee makes a 5g unit before normal 5g shop odds possible.
  st=stage('6',6,['Gnar','Olaf','Karthus','Mordekaiser','Taric','Annie'],notes=['Rare triple three star'],w={'Mordekaiser':witness(6,[('Gnar',3,0),('Olaf',3,0),('Karthus',3,0)])})
  self.assertNotIn('zero_shop_odds',codes(guide([st])))
  self.assertEqual(codes(guide([st])),set())
 def test_source_fact_thresholds_smeech_real_witness(self):
  rows=[('Illaoi',1,0),('Lucian',1,0),("K'Sante",1,0),('Galio',1,0),('Garen',1,0),('Leona',1,0),('Yuumi',1,0),('Ahri',2,0),('Mel',1,0)]
  self.assertEqual(f.active(witness(9,rows)['board']),{'Jazz','Frontman','Illbeats','Bodyguard','Heartsteel','Choreographer','K/DA','Encore','R&B'})
  st=stage('9',9,[u for u,_,_ in rows[:-1]]+['Smeech'],notes=['Nine traits first'],w={'Smeech':witness(9,rows)})
  self.assertEqual(codes(guide([st])),set())
  st['feasibility']['unlock_witnesses']['Smeech']['board'][-2]['stars']=1
  self.assertIn('invalid_witness',codes(guide([st])))
 def test_taliyah_requires_real_instrument_geometry(self):
  w=witness(8,[('Taric',1,0),('Renekton',1,0),('Syndra',1,0),('Yorick',1,0),('Rell',1,0)],beach_hex_units=['Taric','Renekton','Syndra','Yorick','Rell'],instrument=[2,4],positions={'Taric':[1,4],'Renekton':[1,5],'Syndra':[2,3],'Yorick':[2,5],'Rell':[3,4]})
  self.assertTrue(f.satisfied('Taliyah',w))
  w['positions']['Rell']=[4,7]
  self.assertFalse(f.satisfied('Taliyah',w))
 def test_slot_samira_conditional(self):
  a={'primary':'Karthus','alternatives':[{'unit':'Samira','source':URL,'condition':'Unlocked first','witness':witness(4,[('Gnar',1,2)])}]}
  st=stage('4',4,['Gnar','Olaf','Taric','Karthus'],slot_choices=[a])
  self.assertEqual(codes(guide([st])),set())
  a['alternatives'][0].pop('witness')
  self.assertIn('slot_unlock_witness',codes(guide([st])))
 def test_slot_vayne_lvl6_rejected(self):
  a={'primary':'Karthus','alternatives':[{'unit':'Vayne','source':URL,'condition':'Unlocked first','witness':witness(6,[('Gnar',3,0),('Olaf',2,0)])}]}
  g=guide([stage('6',6,['Gnar','Olaf','Taric','Karthus','Gragas','Annie'],slot_choices=[a])])
  self.assertIn('slot_unlock_level',codes(g))
 def test_mixed_range_slot_requires_reposition(self):
  alt={'unit':'Kobuko','source':URL,'condition':'Unlocked','witness':witness(4,[('Ziggs',2,1)])}
  st=stage('4',4,['Ziggs','Taric','Renekton','Zoe'],slot_choices=[{'primary':'Zoe','alternatives':[alt]}])
  self.assertIn('slot_role_mismatch',codes(guide([st])))
  alt['reposition']=[1,2]
  self.assertIn('slot_invalid_reposition',codes(guide([st])))
  alt['reposition']=[1,5]
  self.assertEqual(codes(guide([st])),set())
 def test_slot_already_on_board(self):
  a={'primary':'Karthus','alternatives':[{'unit':'Gnar','source':URL,'condition':'If upgraded'}]}
  g=guide([stage('4',4,['Gnar','Olaf','Taric','Karthus'],slot_choices=[a])])
  self.assertIn('slot_alternative_overlap',codes(g))
 def test_morde_default_eight_requires_seven_native(self):
  st=stage('8',8,['Gnar','Olaf','Karthus','Viego','Mordekaiser','Garen','Mel','Yorick'],notes=['Unlocked'],w={'Mordekaiser':witness(8,[('Gnar',2,0),('Olaf',2,0),('Karthus',2,0),('Viego',2,0),('Yorick',1,0)])})
  self.assertIn('default_trait_target',codes(guide([st],id='mordekaiser')))
 def test_scope_fails_closed(self):
  g=guide([stage('4',4,['Gnar','Olaf','Taric','Karthus'])]);g['scope']['patch']='19.3'
  self.assertIn('unsupported_scope',codes(g))
