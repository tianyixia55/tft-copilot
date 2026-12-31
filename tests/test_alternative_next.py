import json, unittest
import alternative_next as a

def stage(name,units,slots=(),holders=None,item_roles=None):
 st={'id':name,'level':len(units),'board':[[u,1+i//7,1+i%7]for i,u in enumerate(units)],'feasibility':{'slot_choices':list(slots)}}
 ms={'id':name,'board':units,'item_holders':holders or {},'_item_roles':item_roles or {}}
 return st,ms

def alt(primary,u,redirects=None,position=None):
 v={'unit':u,'role_redirects':redirects or {}}
 if position:v['reposition']=position
 return {'primary':primary,'alternatives':[v]}

def route(stages,swaps=None,roles=None):
 s,m=zip(*stages)
 fake=[{'swaps':x}for x in (swaps or [[]for _ in range(len(s)-1)])]
 return a.route_plans({'stages':s,'_manifest':{'stages':m,'transitions':fake}},roles or {})

class AlternativeNext(unittest.TestCase):
 def test_morde_alt_retained_and_add_taric(self):
  current=stage('lv5',['Taric','Olaf','Annie','Gnar','Karthus'],[alt('Taric','Viego')])
  next=stage('lv6',['Taric','Olaf','Annie','Viego','Gnar','Karthus'])
  p=route([current,next])['visible']['lv5'][0]['transition']
  self.assertIn('Viego',p['retained'])
  self.assertEqual(p['added'],['Taric'])
  self.assertEqual(p['swaps'],[])
 def test_viego_briar_keep_and_transfer(self):
  cur=stage('6',['Taric','Olaf','Kayn','Katarina','Camille','Viego'],[alt('Viego','Briar',{'carry':'Briar'})],{'carry':'Viego','bruiser':'Camille'})
  new=stage('7',['Amumu','Briar','Viego','Yasuo','Yone','Camille','Kayn'],holders={'carry':'Viego','bruiser':'Briar'})
  base=[[{'out':'Taric','in':'Amumu'},{'out':'Katarina','in':'Yasuo'},{'out':'Olaf','in':'Yone'}]]
  tr=route([cur,new],base,{'carry':['IE'],'bruiser':['BT']})['visible']['6'][0]['transition']
  self.assertIn('Briar',tr['retained'])
  self.assertEqual(tr['added'],['Viego'])
  self.assertEqual(tr['swaps'],base[0])
  carry=next(t for t in tr['item_transfers']if t['role']=='carry')
  self.assertEqual((carry['from'],carry['to']),('Briar','Viego'))
  self.assertIn('remover',carry['method'])
 def test_ashe_kobuko_no_duplicate(self):
  cur=stage('4',['Taric','Zoe','Renekton','Ziggs'],[alt('Zoe','Kobuko')])
  new=stage('5',['Taric','Kobuko','Renekton','Ashe','Ziggs'])
  tr=route([cur,new],[[{'out':'Zoe','in':'Kobuko'}]])['visible']['4'][0]['transition']
  self.assertIn('Kobuko',tr['retained'])
  self.assertEqual(tr['added'],['Ashe'])
  self.assertFalse(tr['swaps'])
 def test_alternate_carry_forward_prioritized(self):
  cur=stage('4',['Taric','Karthus','Gnar','Olaf'],[alt('Karthus','Draven')])
  new=stage('5',['Taric','Karthus','Gnar','Olaf','Annie'],[alt('Karthus','Draven')])
  plans=route([cur,new])['visible']['4']
  self.assertEqual([p['kind']for p in plans],['carry_forward','rejoin_if_needed'])
  self.assertIn('Draven',plans[0]['transition']['retained'])
  self.assertEqual(plans[0]['transition']['added'],['Annie'])
  self.assertEqual(plans[1]['transition']['swaps'],[{'out':'Draven','in':'Karthus'}])
 def test_ending_two_or_choices(self):
  cur=stage('6',['A','B','C'])
  new=stage('7',['A','B','C','D'],[alt('C','X'),alt('D','Y')])
  plans=route([cur,new])
  terminal=plans['visible']['7']
  self.assertEqual(len(terminal),3)
  self.assertEqual(terminal[-1]['kind'],'terminal')
  self.assertEqual(terminal[-1]['transition']['swaps'],[{'out':'X','in':'C'},{'out':'Y','in':'D'}])
  self.assertEqual(len(plans['all']),4)
 def test_gear_redirect_explicit(self):
  cur,ms=stage('4',['Taric','Olaf','Karthus','Gnar'],[alt('Taric','Viego')],{'tank':'Taric'})
  with self.assertRaisesRegex(ValueError,'role_redirects'):a.states(cur,ms,{'tank':['Gargoyle']})
 def test_gear_redirect_none_valid(self):
  cur,ms=stage('4',['Taric','Olaf','Karthus','Gnar'],[alt('Taric','Viego',{'tank':None})],{'tank':'Taric'})
  self.assertEqual(a.states(cur,ms,{'tank':['Gargoyle']})[1]['item_holders'],{})
 def test_missing_redirect_target(self):
  cur,ms=stage('4',['Taric','Olaf','Karthus','Gnar'],[alt('Taric','Viego',{'tank':'Braum'})],{'tank':'Taric'})
  with self.assertRaisesRegex(ValueError,'not fielded'):a.states(cur,ms,{'tank':['Gargoyle']})
 def test_redirect_overfull(self):
  cur,ms=stage('4',['A','B','C','D'],[alt('A','E',{'carry':'B'})],{'carry':'A','tank':'B'})
  with self.assertRaisesRegex(ValueError,'exceed 3 items'):a.states(cur,ms,{'carry':['a','b'],'tank':['c','d']})
 def test_both_alternatives_same_reposition(self):
  cur,ms=stage('4',['A','B','C','D'],[alt('A','E',position=[4,5]),alt('B','F',position=[4,5])])
  with self.assertRaisesRegex(ValueError,'overlap'):a.states(cur,ms,{})
 def test_deterministic_full_pair_coverage(self):
  c=stage('4',['A','B','C','D'],[alt('A','E'),alt('B','F')]);n=stage('5',['A','B','C','D','G'],[alt('A','E'),alt('B','H')])
  first=route([c,n]);second=route([c,n])
  self.assertEqual(json.dumps(first,sort_keys=True),json.dumps(second,sort_keys=True))
  self.assertEqual(len(first['all']),16)
  for r in first['all']:
   self.assertEqual(len(set(r['old']['board'])),4)
   self.assertEqual(len(set(r['target']['board'])),5)
