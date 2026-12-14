"""V11 regression tests for profile, missions and match presentation data."""
import os, tempfile, unittest
_TMP=tempfile.TemporaryDirectory();os.environ.setdefault('COBRA_DB',os.path.join(_TMP.name,'v11.sqlite3'))
import arena_db as db
import arena_extra as ex
import server as s
class GameShow(unittest.TestCase):
 def setUp(self):s.ROOMS.clear()
 def test_missions(self):
  p=db.profile(db.register('Missões'))['id'];db.event(p,'quiz:0','copa','correct',1.2);db.event(p,'quiz:1','copa','wrong',2.0);db.finish(p,'multi',True)
  d=db.stats(p);self.assertEqual([m['value'] for m in d['missions']],[1,1,1,1]);self.assertEqual(d['xp'],35)
 def test_rivalry_once(self):
  tokens=[db.register('Rival A'),db.register('Rival B')];r=s.create(dict(size=2,mode='multi',individual=True,target=1));ps=[]
  for i,t in enumerate(tokens):
   p=s.join(r,{'name':f'Rival {i}','profile_token':t});r['players'][p]['id']=f'p{i}';ps.append(p)
  s.start(r);r['status']='buzz';r['word_start']=s.now()-100;r['deadline']=s.now()+120;s.buzz(r,ps[0]);s.award(r,ps[0]);s.advance(r);self.assertEqual(r['phase'],'done');ex.finish(r);ex.finish(r)
  a,b=[db.stats(db.profile(t)['id']) for t in tokens];self.assertEqual((a['rivalries'][0]['wins'],a['rivalries'][0]['losses']),(1,0));self.assertEqual((b['rivalries'][0]['wins'],b['rivalries'][0]['losses']),(0,1))
 def test_summary_has_no_hidden_question(self):
  r=s.create({'mode':'bots','size':5});p=s.join(r,{'name':'Tester'});r['players'][p]['id']='human';s.fill_bots(r);s.start(r);d=s.output(r,p);self.assertEqual(d['version'],'11.0');self.assertEqual(len(d['live_summary']),10);self.assertFalse(d['question']);self.assertIsNone(d['reveal']);self.assertNotIn(p,str(d['live_summary']))
if __name__=='__main__':unittest.main()
