import collections as C, json, unittest, tempfile, os, pathlib, subprocess, sys
import expand_bank as e
ROOT=pathlib.Path(__file__).resolve().parent
class EditorialTests(unittest.TestCase):
 def setUp(self):
  self.b=json.loads((ROOT/'questions.json').read_text(encoding='utf8'));self.l=json.loads((ROOT/'lists.json').read_text(encoding='utf8'))
 def test_exact_distribution_and_categories(self):
  self.assertTrue(e.check(self.b,self.l));self.assertGreaterEqual(len(self.b['quiz']),1200);self.assertEqual(len(self.b['quiz']),sum(self.b['editorial_counts'].values()))
  self.assertEqual(len(self.b['categories']),12)
 def test_block_specific_matches(self):
  q=self.b['quiz'][0];q['question']='Quantos gols Bayern marcou contra Dortmund em 19/11/2016? (Sem disputa de pênaltis.)'
  with self.assertRaises(ValueError):e.check(self.b,self.l)
 def test_legacy_command_does_not_import(self):
  p=ROOT/'questions.json';before=p.read_bytes();subprocess.run([sys.executable,'expand_bank.py'],cwd=ROOT,check=True,capture_output=True);subprocess.run([sys.executable,'expand_bank.py','--check','--require-full'],cwd=ROOT,check=True,capture_output=True);self.assertEqual(before,p.read_bytes())
 def test_migration_preserves_stats_and_prevents_stale_edit(self):
  import sqlite3
  with tempfile.TemporaryDirectory() as t:
   db=pathlib.Path(t)/'db.sqlite3';c=sqlite3.connect(db);c.executescript('CREATE TABLE events(id INTEGER PRIMARY KEY,profile TEXT,qid TEXT,category TEXT,result TEXT,reaction REAL,created REAL); CREATE TABLE edits(qid TEXT PRIMARY KEY,payload TEXT); CREATE TABLE knowledge(qid TEXT,profile TEXT,hit INTEGER,created REAL); INSERT INTO events VALUES(1,NULL,"quiz:0","copa","correct",0,0); INSERT INTO events VALUES(2,NULL,"career:0","career","wrong",0,0); INSERT INTO edits VALUES("quiz:0","{}"); INSERT INTO knowledge VALUES("quiz:0",NULL,1,0);');c.close()
   env=dict(os.environ,COBRA_DB=str(db));subprocess.run([sys.executable,'-c','import arena_db; arena_db.migrate_editorial_bank()'],cwd=ROOT,env=env,check=True);c=sqlite3.connect(db);self.assertEqual(c.execute('SELECT qid FROM events ORDER BY id').fetchall(),[('legacy10.1:quiz:0',),('career:0',)]);self.assertEqual(c.execute('SELECT qid FROM edits').fetchone()[0],'legacy10.1:quiz:0');self.assertEqual(c.execute('SELECT qid FROM knowledge').fetchone()[0],'legacy10.1:quiz:0');c.close()
 def test_career_import_path(self):
  from career_import import connected_path
  self.assertEqual(connected_path([('2010-01-01','A','B'),('2012-01-01','B','C')]),[(None,'A'),('2010-01-01','B'),('2012-01-01','C')])
if __name__=='__main__':unittest.main()
