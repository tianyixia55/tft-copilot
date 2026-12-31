"""Synthetic, source-agnostic destination-cell transitions and alternative guidance."""
import unittest,json
import board_swap_layout as b
import alternative_next as a

def stage(sid,units,choices=(),holders=None,coords=None):
 board=[[u,*(coords[i]if coords else (1+i//7,1+i%7))]for i,u in enumerate(units)]
 return {'id':sid,'level':len(units),'board':board,'feasibility':{'slot_choices':list(choices)}},{'id':sid,'board':units,'item_holders':holders or {},'_item_roles':{}}
def alt(primary,u,condition='optional source condition',position=None,redirects=None):
 row={'unit':u,'condition':condition,'role_redirects':redirects or {}}
 if position:row['reposition']=position
 return {'primary':primary,'alternatives':[row]}
def route(stages,swaps=None,role_items=None,roster_stage=None):
 ss,ms=zip(*stages);r={'stages':ss,'_manifest':{'stages':ms,'transitions':[{'swaps':x}for x in (swaps or [[]for _ in range(len(ss)-1)])]}}
 if roster_stage:r['_roster_stage']=roster_stage
 roles=role_items or {};r['_alternative_next']=a.route_plans(r,roles)
 return r,roles
class BoardSwapLayout(unittest.TestCase):
 def test_four_swaps_attached_to_incoming_destination_cells(self):
  s1=stage('6',['A','B','C','D','E','F'],holders={'tank':'A','mana':'B','as':'E'})
  s2=stage('7',['G','H','I','J','E','F','K'],holders={'tank':'G','mana':'H','as':'K'},coords=[(1,3),(4,2),(1,5),(4,6),(3,2),(2,3),(4,7)])
  swaps=[{'out':x,'in':y}for x,y in zip('ABCD','GHIJ')]
  r,roles=route([s1,s2],[swaps],{'tank':['Armor','Magic'],'mana':['Blue'],'as':['Rage','Kraken']})
  p=b.plan(r,1,roles)
  for pair in swaps:
   dest=pair['in'];source=pair['out'];opt=p['options'][dest]
   self.assertEqual(opt['moves'],[('swap',source,())]);self.assertIn(opt,p['cells'][opt['cell']])
  self.assertEqual(p['options']['K']['gear'],[('E',True,'as',())])
  self.assertEqual(p['options']['K']['items'],['Rage','Kraken'])
  self.assertEqual(p['options']['K']['moves'],[('add',None,())])
  self.assertEqual(p['options']['E']['moves'],[('retain',None,())])
 def test_prior_highroll_becomes_core_do_not_downswap(self):
  s1=stage('7',['A','B'],[alt('A','TF')])
  s2=stage('8',['TF','B','C'],[alt('TF','A')]);r,roles=route([s1,s2],[[{'out':'A','in':'TF'}]],roster_stage='8')
  p=b.plan(r,1,roles)
  self.assertEqual(p['incoming_pairs'],4);self.assertEqual(p['visible_pairs'],3)
  self.assertEqual(p['suppressed_downgrades'][0]['retain_available'],['TF'])
  self.assertNotIn(('swap','TF',('TF',)),p['options']['A']['moves'])
  self.assertIn(('swap','A',()),p['options']['TF']['moves'])
 def test_fallback_can_upgrade_after_core(self):
  s1=stage('8',['TF','B'],[alt('TF','Gnar')])
  s2=stage('9',['TF','B','C'],[alt('TF','Gnar')]);r,roles=route([s1,s2],roster_stage='8');p=b.plan(r,1,roles)
  self.assertIn(('swap','Gnar',('Gnar',)),p['options']['TF']['moves'])
 def test_continuation_restores_missing_primary_when_alt_moves_to_core(self):
  s1=stage('5',['Taric','A'],[alt('Taric','Viego')]);s2=stage('6',['Taric','A','Viego']);r,roles=route([s1,s2]);p=b.plan(r,1,roles)
  self.assertIn(('add',None,('Viego',)),p['options']['Taric']['moves'])
  self.assertIn(('retain',None,('Viego',)),p['options']['Viego']['moves'])
 def test_repositioned_or_ghost_actual_cell(self):
  s=stage('4',['Zoe','A'],[alt('Zoe','Kobuko',position=(1,4))],coords=[(4,1),(4,2)])
  r,roles=route([s]);p=b.plan(r,0,roles)
  self.assertEqual(p['cells'][(1,4)][0]['unit'],'Kobuko');self.assertEqual(p['cells'][(4,1)][0]['unit'],'Zoe')
  self.assertEqual(p['options']['Kobuko']['primary'],'Zoe')
 def test_equipment_order_on_actual_alternative(self):
  s=stage('4',['Karthus','A'],[alt('Karthus','Samira',redirects={'carry':'Samira'})],holders={'carry':'Karthus'})
  r,roles=route([s],role_items={'carry':['Blue','LW','DB']});p=b.plan(r,0,roles)
  self.assertEqual(p['options']['Karthus']['items'],['Blue','LW','DB']);self.assertEqual(p['options']['Samira']['items'],['Blue','LW','DB'])
 def test_deterministic_cell_projection(self):
  s1=stage('4',['A','B'],[alt('A','X')]);s2=stage('5',['Y','B','C']);r,roles=route([s1,s2],[[{'out':'A','in':'Y'}]])
  self.assertEqual(b.plan(r,1,roles),b.plan(r,1,roles));self.assertIn(('swap','X',('X',)),b.plan(r,1,roles)['options']['Y']['moves'])
