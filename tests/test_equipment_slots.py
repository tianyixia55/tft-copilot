import copy, unittest
import equipment_slots as e
class EquipmentSlots(unittest.TestCase):
 def setUp(self):
  self.g={'units':{'Viego':{},'Kayn':{},'Amumu':{}},'role_items':{'carry':['Infinity Edge','Hand Of Justice','Edge of Night']},'sources':[{'url':'https://example.com/source'}],
    'role_item_options':{'carry':[{'primary':'Infinity Edge','rank':1},{'primary':'Hand Of Justice','rank':2},{'primary':'Edge of Night','rank':3,'alternatives':[{'item':"Sterak's Gage",'source':'https://example.com/source','build':['Infinity Edge','Hand Of Justice',"Sterak's Gage"],'holders':['Viego']}]}]}}
 def test_valid_canonical(self):
  self.assertEqual(e.validate(self.g),{"Sterak's Gage"})
  self.assertEqual(e.project(self.g,'carry',self.g['role_items']['carry'],'Viego')[2]['alternatives'],["Sterak's Gage"])
 def test_old_conflicting_equipment_panel(self):
  self.g['panels']=[{'title':'裝備備選・依現有裝先合','rows':[{'icons':['Viego','Deathblade','Bloodthirster'],'text':'維爾戈：先無盡、續航＋保命；死亡之刃／嗜血可用。'}]}]
  with self.assertRaisesRegex(ValueError,'legacy standalone equipment panel'):e.validate(self.g)
 def test_disguised_panel(self):
  self.g['panels']=[{'title':'額外提示','rows':[{'icons':['Viego','Deathblade'],'text':'alternative'}]}]
  with self.assertRaisesRegex(ValueError,'standalone equipment icon'):e.validate_panel_assets(self.g,{'Viego':{'source':'https://example.com/champions/viego.png'},'Deathblade':{'source':'https://example.com/items/deathblade.png'}})
 def test_mismatch_order(self):
  self.g['role_item_options']['carry'][0]['primary']='Deathblade'
  with self.assertRaisesRegex(ValueError,'primaries/order mismatch'):e.validate(self.g)
 def test_wrong_slot_witness(self):
  self.g['role_item_options']['carry'][2]['alternatives'][0]['build']=['Infinity Edge','Deathblade',"Sterak's Gage"]
  with self.assertRaisesRegex(ValueError,'not a single-slot replacement'):e.validate(self.g)
 def test_stage_partial_and_unsupported_holder(self):
  self.assertEqual(e.project(self.g,'carry',['Hand Of Justice','Edge of Night'],'Kayn'),[{'primary':'Hand Of Justice','rank':2,'alternatives':[]},{'primary':'Edge of Night','rank':3,'alternatives':[]}])
 def test_duplicate_alternative(self):
  slots=self.g['role_item_options']['carry'];slots[2]['alternatives']*=2
  with self.assertRaisesRegex(ValueError,'duplicate or primary alternative'):e.validate(self.g)
 def test_tie(self):
  self.g['role_item_options']['carry'][1]['rank']=1
  self.g['role_item_options']['carry'][2]['rank']=2
  e.validate(self.g)
  self.assertEqual([s['rank'] for s in e.project(self.g,'carry',self.g['role_items']['carry'],'Viego')],[1,1,2])
 def test_duplicate_primary_disambiguates(self):
  self.g['role_items']['carry']=['A','A','B'];self.g['role_item_options']['carry']=[{'primary':'A','rank':1},{'primary':'A','rank':2},{'primary':'B','rank':3}]
  self.assertEqual([s['rank'] for s in e.project(self.g,'carry',['A','B'],'Viego')],[1,3])
 def test_missing_source(self):
  self.g['role_item_options']['carry'][2]['alternatives'][0]['source']='https://example.com/not-listed'
  with self.assertRaisesRegex(ValueError,'source not listed'):e.validate(self.g)

 def test_alt_holder_never_assigned(self):
  self.g['role_item_options']['carry'][2]['alternatives'][0]['holders']=['Amumu']
  self.g['routes']=[{'stages':[{}],'_manifest':{'stages':[{'item_holders':{'carry':'Viego'}}]}}]
  with self.assertRaisesRegex(ValueError,'never assigned'):e.validate_holder_assignments(self.g)
