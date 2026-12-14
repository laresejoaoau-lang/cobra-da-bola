"""Regression coverage for surname validation in every career-answer path."""
import os,tempfile,unittest
_TMP=tempfile.TemporaryDirectory();os.environ.setdefault('COBRA_DB',os.path.join(_TMP.name,'test.sqlite3'))
import server as s
import arena_extra as ex

class CareerAnswers(unittest.TestCase):
 def setUp(self):s.ROOMS.clear()
 def sample(self,name):
  i,item=next((i,c) for i,c in enumerate(s.BANK['career']) if c['answers'][0]==name)
  return i,item
 def question(self,name):
  _,item=self.sample(name);return [item['clues'],*item['answers']]
 def pin(self,r,name):
  i,item=self.sample(name);r['question']=self.question(name);r['qid']=f'career:{i}';r['question_meta']={'category':None,'difficulty':item['difficulty'],'display':item['answers'][0]};r['career_visible']=1
 def test_missing_aliases(self):
  for name,answer in [('Bruno Fernandes','Fernandes'),('Bryan Ruiz','Ruiz'),('Diogo Jota','Jota'),('Arda Turan','Turan'),('Kasper Schmeichel','Schmeichel'),('Brian Laudrup','Laudrup'),('Bernardo Silva','Silva'),('João Cancelo','CANCELO'),('Rúben Dias','dias'),('Héctor Herrera','Herrera'),('Emiliano Martínez','  Martinez  '),('Filippo Inzaghi','Inzaghi'),('Enzo Fernández','Fernandez'),('Julián Álvarez','Alvarez')]:
   with self.subTest(name=name):self.assertTrue(s.correct_for_round({'question':self.question(name)},answer))
 def test_compound_names_and_aliases(self):
  for name,answer in [('Kevin De Bruyne','de bruyne'),('Ángel Di María','Di Maria'),('Virgil van Dijk','van Dijk'),('Roque Santa Cruz','Santa Cruz'),('Alexis Mac Allister','Mac Allister'),('Samuel Eto\'o',"Eto'o"),('Park Ji-sung','Park'),('Cristiano Ronaldo','CR7'),('Ronaldo Fenômeno','R9'),('Vinícius Júnior','Vini Jr'),('Zico','Arthur Antunes Coimbra')]:
   with self.subTest(name=name):self.assertTrue(s.correct_for_round({'question':self.question(name)},answer))
 def test_no_partial_or_wrong_players(self):
  for name,answer in [('Bruno Fernandes','Bruno'),('Bruno Fernandes','Fernan'),('Bernardo Silva','Thiago Silva'),('Kasper Schmeichel','Peter Schmeichel'),('Brian Laudrup','Michael Laudrup'),('Vinícius Júnior','Junior'),('Kevin De Bruyne','De'),('Ángel Di María','Maria'),('Diogo Jota','')]:
   with self.subTest(name=name):self.assertFalse(s.correct_for_round({'question':self.question(name)},answer))
 def test_normal_quiz_unchanged(self):
  for q in [('Qual clube?','Manchester United','United'),('Qual ano?','2002','2003'),('Qual clube?','Real Madrid','Madrid')]:
   self.assertEqual(s.correct_for_round({'question':list(q[:2])},q[2]),s.correct(q[2],[q[1]]))
 def test_classic_career_and_reverse(self):
  for reverse in (False,True):
   r=s.create({'size':3,'individual':True,'mode':'multi','reverse_career':reverse});p=s.join(r,{'name':'Teste'})
   for i in range(2):s.join(r,{'name':f'P{i}'})
   s.start(r);self.assertEqual(r['phase'],'career');self.pin(r,'Bruno Fernandes')
   if reverse:r['question'][0].reverse()
   s.buzz(r,p);self.assertTrue(s.correct_for_round(r,'Fernandes'));s.award(r,p);self.assertIn(p,r['qualified'])
 def test_marathon_solo_and_bots_and_multi(self):
  for mode in ('solo','bots','multi'):
   r=s.create({'size':2,'game':'marathon','mode':mode,'arcade_count':2});p=s.join(r,{'name':'Teste'})
   if mode=='bots':s.fill_bots(r)
   if mode=='multi':s.join(r,{'name':'Outro'})
   s.start(r);self.pin(r,'Bryan Ruiz');ex.action(r,p,{'action':'arc_answer','round':r['round'],'answer':'Ruiz'})
   self.assertEqual(r['arc']['submitted'][p],'correct');self.assertEqual(r['arc']['scores'][p],1);self.assertEqual(r['summary'][p]['correct'],1);self.assertEqual(r['status'],'reveal')
 def test_training(self):
  r=s.create({'size':2,'mode':'solo','game':'training','training_type':'career'});p=s.join(r,{'name':'Teste'});s.start(r);self.pin(r,'Diogo Jota');ex.action(r,p,{'action':'arc_answer','round':r['round'],'answer':'Jota'});self.assertEqual(r['arc']['scores'][p],1);self.assertEqual(r['summary'][p]['correct'],1)
if __name__=='__main__':unittest.main()
