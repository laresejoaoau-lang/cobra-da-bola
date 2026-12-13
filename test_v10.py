"""Regression tests; run with python -m unittest test_v10.py. Uses temporary DB."""
import os,tempfile,unittest,random
_TMP=tempfile.TemporaryDirectory();os.environ['COBRA_DB']=os.path.join(_TMP.name,'test.sqlite3')
import server as s
import arena_extra as ex
class V10(unittest.TestCase):
 def setUp(self):s.ROOMS.clear()
 def room(self,size=2,mode='multi',**opts):
  r=s.create(dict(size=size,mode=mode,**opts));p=s.join(r,{'name':'Teste'});r['players'][p]['id']='human'
  if mode=='bots':s.fill_bots(r)
  elif mode=='multi':
   for i in range(1,r['capacity']):
    q=s.join(r,{'name':'Jogador '+str(i)});r['players'][q]['id']='p'+str(i)
  return r,p
 def live(self,r):r['status']='buzz';r['word_start']=s.now()-100;r['deadline']=s.now()+120
 def hit(self,r,p=None):
  self.live(r);p=p or r['active'][0];s.buzz(r,p);s.award(r,p);s.advance(r)
 def test_original_formats(self):
  for mode in ('multi','bots'):
   for size,individual in [(2,True),(3,True),(2,False),(3,False),(4,False),(5,False)]:
    r,p=self.room(size,mode,individual=individual,target=2);s.start(r)
    for _ in range(30):
     if r['phase']=='done':break
     self.hit(r)
    self.assertEqual(r['phase'],'done');self.assertTrue(r['champion'])
 def test_fixed_opponents_pass(self):
  for size in (2,3,4,5):
   r,p=self.room(size,target=30);s.start(r);pairs={}
   for _ in range(size*3):
    self.live(r);pair=r['active'][:];self.assertEqual(pairs.setdefault(pair[0],pair[1]),pair[1]);q=r['round'];s.vote_pass(r,pair[0],q,0);s.vote_pass(r,pair[1],q,0);s.advance(r);self.assertEqual(pair,r['active']);self.hit(r)
 def test_secret_lineups(self):
  r,p=self.room(3,lineup=True,require_ready=True);a,b=r['teams'];orders=[list(reversed(a)),list(reversed(b))]
  for i,t in enumerate(r['teams']):ex.action(r,t[0],{'action':'lineup','order':[r['players'][x]['id'] for x in orders[i]]})
  self.assertEqual(s.output(r,p)['teams'][1],[r['players'][x]['id'] for x in b]);self.assertNotEqual(s.output(r,p)['my_lineup'],[r['players'][x]['id'] for x in orders[1]])
  with self.assertRaises(ValueError):s.start(r)
  for x in r['players']:ex.action(r,x,{'action':'ready'})
  s.start(r);self.assertEqual(r['teams'],orders);self.assertEqual(r['active'],[orders[0][0],orders[1][0]])
 def test_double_point_and_best_of(self):
  r,p=self.room(3,double_point=True,best_of=True,target=10);s.start(r);first=r['active'][:];r['point_value']=2;self.hit(r);self.assertEqual(r['team_score'],[2,0]);self.assertEqual(first,r['active']);r['point_value']=1;self.hit(r);self.assertEqual(first,r['active']);self.hit(r);self.assertNotEqual(first,r['active'])
 def test_training(self):
  r,p=self.room(mode='solo',game='training',training_type='anticipation');s.start(r);self.assertEqual(r['phase'],'arcade');self.assertEqual(len(s.output(r,p)['question'].split()),1);ex.action(r,p,{'action':'train_buzz','round':1});frozen=s.output(r,p)['question'];r['training_word_start']-=100;self.assertEqual(frozen,s.output(r,p)['question']);ex.action(r,p,{'action':'arc_answer','round':1,'answer':r['question'][1]});self.assertEqual(r['arc']['scores'][p],1)
 def test_lists(self):
  r,p=self.room(mode='bots',game='lists',target=1);s.start(r);first=r['active'][0];ans=r['arc']['list_pool']['answers'][0][0];ex.arc_submit(r,first,ans);self.assertNotEqual(first,r['active'][0]);ex.arc_submit(r,r['active'][0],ans);self.assertEqual(r['status'],'reveal');ex.arc_advance(r);self.assertEqual(r['champion'],first)
 def test_groups(self):
  r,p=self.room(mode='bots',game='championship',arcade_count=8,target=1);s.start(r)
  for _ in range(10):
   for x in r['active'][:]:ex.arc_submit(r,x,r['question'][1])
   ex.arc_advance(r)
  self.assertEqual(r['arc']['stage'],'Semifinais');self.assertEqual(len(r['arc']['pairings']),2)
  for _ in range(3):
   for i,x in enumerate(r['active'][:]):ex.arc_submit(r,x,r['question'][1] if i==0 else 'INVALIDO')
   ex.arc_advance(r)
  self.assertEqual(r['phase'],'done')
 def test_career_reverse(self):
  r,p=self.room(3,individual=True,reverse_career=True);s.start(r);item=s.BANK['career'][r['last']['career']];self.assertEqual(r['question'][0],list(reversed(item['clues'])))
 def test_wrong_awards_opponent(self):
  r,p=self.room(3);s.start(r);self.live(r);a,b=r['active'];s.buzz(r,a);s.fail(r,'Errou');self.assertEqual(r['team_score'],[0,1]);s.advance(r);self.assertEqual(r['summary'][a]['wrong'],1);self.assertEqual(r['summary'][b]['points'],1)
if __name__=='__main__':unittest.main()
