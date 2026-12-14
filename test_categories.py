import os,tempfile,unittest,collections
_TMP=tempfile.TemporaryDirectory();os.environ.setdefault('COBRA_DB',os.path.join(_TMP.name,'test.sqlite3'))
import server as s
import arena_extra as ex
class Categories(unittest.TestCase):
 def setUp(self):s.ROOMS.clear()
 def make(self,**kw):
  d={'size':3,'mode':'bots','categories':['libertadores','europa']};d.update(kw);r=s.create(d);p=s.join(r,{'name':'Tester'});s.fill_bots(r);return r,p
 def test_union_and_levels(self):
  for adaptive in (False,True):
   for level in s.LEVELS:
    r,p=self.make(difficulty=level,adaptive=adaptive);pool=s.available(r,'quiz');expected={i for i,q in enumerate(s.BANK['quiz']) if q['category'] in {'libertadores','europa'} and (level=='mista' or q['difficulty']==level)};self.assertEqual(set(pool),expected);self.assertEqual(s.public(r,p)['categories'],['libertadores','europa'])
 def test_draws_without_duplicates(self):
  r,p=self.make();s.start(r);seen={r['last']['quiz']};pool=s.available(r,'quiz');
  for _ in range(len(pool)-1):
   s.pick(r,'quiz');i=r['last']['quiz'];self.assertNotIn(i,seen);seen.add(i)
  self.assertEqual(seen,set(pool))
 def test_solo(self):
  r,p=self.make(mode='solo');
  for i in range(15):
   r['solo_correct']=i;s.solo_pick(r);self.assertIn(r['question_meta']['category'],['libertadores','europa'])
  self.assertEqual(len(set(r['solo_seen'])),15)
 def test_daily_same_pool(self):
  r,p=self.make(mode='solo',game='daily');self.assertEqual(r['category'],'geral');self.assertEqual(set(r['categories']),set(s.BANK['categories']))
 def test_legacy_and_validation(self):
  self.assertEqual(s.parse_categories({'category':'europa'}),('europa',['europa']));self.assertEqual(s.parse_categories({'categories':['geral','europa']})[0],'geral');self.assertEqual(s.parse_categories({'categories':['europa','europa']}),('europa',['europa']))
  for v in ([],['fake'],'europa',[[1]],None):
   with self.assertRaises(ValueError):s.parse_categories({'categories':v})
 def test_team_rules(self):
  r,p=self.make(category_duel=True,progressive=True,comeback=True);s.start(r)
  for _ in range(10):s.pick(r,'quiz');self.assertIn(r['question_meta']['category'],r['categories']);self.assertEqual(r['category'],'mixed')
  self.assertTrue(set(r['slot_category'].values())<=set(r['categories']))
  r['category_offer']=p;r['status']='buzz'
  with self.assertRaises(ValueError):ex.action(r,p,{'action':'category_next','category':'copa'})
  ex.action(r,p,{'action':'category_next','category':'europa'});s.pick(r,'quiz');self.assertEqual(r['question_meta']['category'],'europa')
if __name__=='__main__':unittest.main()
