import unittest
from import_openfootball_careers import candidates
class OpenFootballTests(unittest.TestCase):
 def row(self,seq,club,year,**kw):
  return dict(player='Jogador Teste',player_qid='Q123',seq=seq,club_name=club,start_year=year,end_year=year+1,apps=65,source_title='Jogador Teste',source_lang='en',source_revid=1234,loan=False,**kw)
 def test_order_and_reference(self):
  cs=candidates([self.row(2,'Chelsea',2012),self.row(1,'Arsenal',2010)],[])
  self.assertEqual(len(cs),1);self.assertEqual(cs[0]['clues'][0],'2010–2011 • Arsenal');self.assertIn('oldid=1234',cs[0]['source_urls'][0])
 def test_duplicates_or_reserve(self):
  self.assertEqual(candidates([self.row(1,'Arsenal',2010),self.row(1,'Chelsea',2012)],[]),[])
  self.assertEqual(candidates([self.row(1,'Arsenal B',2010),self.row(2,'Chelsea',2012)],[]),[])
  self.assertEqual(candidates([self.row(1,'Arsenal',2010),self.row(2,'Chelsea',2012)],[{'answers':['Jogador Teste'],'clues':['Outra equipe']}]),[])
