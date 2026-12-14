"""Optional durable profile, question telemetry and moderation store (SQLite)."""
import sqlite3, os, json, secrets, hashlib, time, math, datetime
from pathlib import Path
P=Path(os.getenv('COBRA_DB',str(Path(__file__).parent/'arena.sqlite3')));P.parent.mkdir(parents=True,exist_ok=True)
class ClosingConnection(sqlite3.Connection):
 def __exit__(self,*args):
  try:return super().__exit__(*args)
  finally:self.close()
def db():
 c=sqlite3.connect(P,timeout=10,factory=ClosingConnection);c.row_factory=sqlite3.Row;return c
with db() as c:
 c.executescript('''CREATE TABLE IF NOT EXISTS profiles(id TEXT PRIMARY KEY, name TEXT, token TEXT UNIQUE, xp INTEGER DEFAULT 0, elo INTEGER DEFAULT 1000, games INTEGER DEFAULT 0, wins INTEGER DEFAULT 0, best INTEGER DEFAULT 0); CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, profile TEXT, qid TEXT, category TEXT, result TEXT, reaction REAL, created REAL); CREATE INDEX IF NOT EXISTS ev_q ON events(qid); CREATE INDEX IF NOT EXISTS ev_p ON events(profile); CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY, qid TEXT, question TEXT, answer TEXT, reason TEXT, created REAL, status TEXT DEFAULT 'open'); CREATE TABLE IF NOT EXISTS edits(qid TEXT PRIMARY KEY, payload TEXT); CREATE TABLE IF NOT EXISTS daily(day TEXT, profile TEXT, score INTEGER, elapsed REAL, PRIMARY KEY(day,profile)); CREATE TABLE IF NOT EXISTS season_rating(season TEXT, profile TEXT, elo INTEGER DEFAULT 1000, PRIMARY KEY(season,profile)); CREATE TABLE IF NOT EXISTS matches(id INTEGER PRIMARY KEY, profile TEXT, mode TEXT, result TEXT, created REAL);''')
with db() as c:
 c.execute("CREATE TABLE IF NOT EXISTS rivalries(id INTEGER PRIMARY KEY, a TEXT NOT NULL, b TEXT NOT NULL, winner TEXT NOT NULL, created REAL NOT NULL)")
 c.execute("CREATE INDEX IF NOT EXISTS rivalry_a ON rivalries(a)")
 c.execute("CREATE INDEX IF NOT EXISTS rivalry_b ON rivalries(b)")
def rivalry_record(a,b,winner):
 if not a or not b or a==b or winner not in (a,b):return
 a,b=sorted((a,b))
 with db() as c:c.execute('INSERT INTO rivalries(a,b,winner,created) VALUES(?,?,?,?)',(a,b,winner,time.time()))
def mission_stats(c,p):
 now=datetime.datetime.now(datetime.timezone.utc);day=now.replace(hour=0,minute=0,second=0,microsecond=0);week=day-datetime.timedelta(days=day.weekday())
 def answers(start):return c.execute("SELECT count(*) FROM events WHERE profile=? AND result='correct' AND created>=?",(p,start.timestamp())).fetchone()[0]
 def games(start,win=False):return c.execute("SELECT count(*) FROM matches WHERE profile=? AND created>=?"+(" AND result='Vitória'" if win else ''),(p,start.timestamp())).fetchone()[0]
 return [dict(title='Diária: 10 acertos',value=answers(day),target=10),dict(title='Diária: 2 partidas',value=games(day),target=2),dict(title='Semanal: 50 acertos',value=answers(week),target=50),dict(title='Semanal: 5 vitórias',value=games(week,True),target=5)]
def rivalries(c,p):
 return [dict(x) for x in c.execute("""SELECT profiles.name, sum(r.winner=?) wins, sum(r.winner!=?) losses FROM rivalries r JOIN profiles ON profiles.id=CASE WHEN r.a=? THEN r.b ELSE r.a END WHERE r.a=? OR r.b=? GROUP BY profiles.id ORDER BY count(*) DESC LIMIT 20""",(p,p,p,p,p))]
def migrate_editorial_bank():
 # IDs in V10 were array offsets. Old quiz offsets must never be applied to replacement questions.
 bank=json.loads(Path(__file__).with_name('questions.json').read_text(encoding='utf8'))
 if bank.get('editorial_revision')!='10.2-editorial-1':return
 with db() as c:
  c.execute('CREATE TABLE IF NOT EXISTS bank_migrations(revision TEXT PRIMARY KEY)')
  if c.execute('SELECT 1 FROM bank_migrations WHERE revision=?',(bank['editorial_revision'],)).fetchone():return
  tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
  for table in ('events','reports','edits','knowledge'):
   if table not in tables:continue
   # Imported career indices beyond the packaged base may differ in a rebuilt import.
   predicate="qid LIKE 'quiz:%' OR (qid LIKE 'career:%' AND CAST(substr(qid,8) AS INTEGER)>=277)"
   if table=='reports':c.execute("UPDATE reports SET status='archived' WHERE ("+predicate+") AND status='open'")
   c.execute("UPDATE "+table+" SET qid='legacy10.1:'||qid WHERE "+predicate)
  c.execute('DELETE FROM daily WHERE day=?',(datetime.datetime.now(datetime.timezone.utc).date().isoformat(),))
  c.execute('INSERT INTO bank_migrations VALUES(?)',(bank['editorial_revision'],))
migrate_editorial_bank()
def migrate_appended_bank():
 bank=json.loads(Path(__file__).with_name('questions.json').read_text(encoding='utf8'));revision=bank.get('expansion_revision')
 if revision!='10.3-editorial-append-1':return
 with db() as c:
  c.execute('CREATE TABLE IF NOT EXISTS bank_migrations(revision TEXT PRIMARY KEY)')
  if c.execute('SELECT 1 FROM bank_migrations WHERE revision=?',(revision,)).fetchone():return
  tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
  predicate="qid LIKE 'quiz:%' AND CAST(substr(qid,6) AS INTEGER)>=600"
  for table in ('events','reports','edits','knowledge'):
   if table not in tables:continue
   if table=='reports':c.execute("UPDATE reports SET status='archived' WHERE ("+predicate+") AND status='open'")
   c.execute("UPDATE "+table+" SET qid='legacy10.2:'||qid WHERE "+predicate)
  c.execute('DELETE FROM daily WHERE day=?',(datetime.datetime.now(datetime.timezone.utc).date().isoformat(),))
  c.execute('INSERT INTO bank_migrations VALUES(?)',(revision,))
migrate_appended_bank()
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def profile(token):
 if not isinstance(token,str) or len(token)>150:return None
 with db() as c:return c.execute('SELECT * FROM profiles WHERE token=?',(digest(token),)).fetchone()
def register(name):
 name=str(name).strip()[:25]
 if not name:raise ValueError('Informe um nome.')
 token=secrets.token_urlsafe(32);pid=secrets.token_hex(12)
 with db() as c:c.execute('INSERT INTO profiles(id,name,token) VALUES(?,?,?)',(pid,name,digest(token)))
 return token

def stats(p):
 with db() as c:
  d=dict(c.execute('SELECT * FROM profiles WHERE id=?',(p,)).fetchone());d.pop('token',None)
  d['categories']=[dict(x) for x in c.execute("SELECT category, sum(result='correct') acertos, sum(result IN ('correct','wrong')) tentativas FROM events WHERE profile=? GROUP BY category",(p,))]
  d['history']=[dict(x) for x in c.execute('SELECT mode,result,created FROM matches WHERE profile=? ORDER BY id DESC LIMIT 20',(p,))]
  seq=[x[0] for x in c.execute("SELECT result FROM events WHERE profile=? AND result IN ('correct','wrong','pass') ORDER BY id",(p,))];combo=best=0
  for result in seq:
   combo=combo+1 if result=='correct' else 0;best=max(best,combo)
  d['combo']=best;d['accuracy']=round(100*seq.count('correct')/max(1,seq.count('correct')+seq.count('wrong')),1);d['achievements']=[label for cond,label in [(d['wins']>=1,'Primeira vitória'),(best>=5,'Cinco seguidas'),(d['xp']>=1000,'Especialista'),(d['best']>=1000000,'Milionário'),(d['wins']>=25,'Colecionador de troféus')] if cond]
  d['missions']=mission_stats(c,p);d['rivalries']=rivalries(c,p)
  d['reaction']=c.execute("SELECT avg(reaction) FROM events WHERE profile=? AND reaction>=0",(p,)).fetchone()[0];d['level']=1+d['xp']//200
  return d

def event(pid,qid,category,result,reaction=None):
 with db() as c:
  c.execute('INSERT INTO events(profile,qid,category,result,reaction,created) VALUES(?,?,?,?,?,?)',(pid,qid,category,result,reaction,time.time()))
  if pid and result=='correct':c.execute('UPDATE profiles SET xp=xp+10 WHERE id=?',(pid,))
def seen(pid):
 if not pid:return set()
 with db() as c:return {x[0] for x in c.execute('SELECT DISTINCT qid FROM events WHERE profile=?',(pid,))}
def difficulty_map():
 with db() as c:rows=c.execute("SELECT qid,sum(result='correct') a,count(*) n FROM events WHERE result IN ('correct','wrong','pass') GROUP BY qid HAVING count(*)>=30").fetchall()
 return {x['qid']:('muito_facil' if x['a']/x['n']>=.8 else 'facil' if x['a']/x['n']>=.6 else 'media' if x['a']/x['n']>=.4 else 'dificil' if x['a']/x['n']>=.1 else 'impossivel') for x in rows}
def difficulty(qid,default):
 with db() as c:a,n=c.execute("SELECT sum(result='correct'), count(*) FROM events WHERE qid=? AND result IN ('correct','wrong','pass')",(qid,)).fetchone()
 if n<30:return default
 v=a/n;return 'muito_facil' if v>=.8 else 'facil' if v>=.6 else 'media' if v>=.4 else 'dificil' if v>=.1 else 'impossivel'
def season():return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m')
def finish(pid,mode,win,prize=0,delta=0,ranked=False):
 if not pid:return
 with db() as c:
  c.execute('UPDATE profiles SET games=games+1,wins=wins+?,xp=xp+?,elo=max(0,elo+?),best=max(best,?) WHERE id=?',(int(win),25 if win else 5,delta,prize,pid));c.execute('INSERT INTO matches(profile,mode,result,created) VALUES(?,?,?,?)',(pid,mode,'Vitória' if win else 'Encerrada',time.time()))
  if ranked:c.execute('INSERT INTO season_rating VALUES(?,?,?) ON CONFLICT(season,profile) DO UPDATE SET elo=max(0,elo+?)',(season(),pid,max(0,1000+delta),delta))
def seasonal_ranking():
 with db() as c:return [dict(x) for x in c.execute('SELECT profiles.id, name, season_rating.elo FROM season_rating JOIN profiles ON profiles.id=season_rating.profile WHERE season=? ORDER BY season_rating.elo DESC LIMIT 50',(season(),))]
def ranking():
 with db() as c:return [dict(x) for x in c.execute('SELECT id,name,elo,xp,games,wins FROM profiles ORDER BY elo DESC,xp DESC LIMIT 50')]
def report(qid,q,a,reason):
 with db() as c:c.execute('INSERT INTO reports(qid,question,answer,reason,created) VALUES(?,?,?,?,?)',(qid,str(q),str(a),str(reason)[:400],time.time()))
def reports():
 with db() as c:return [dict(x) for x in c.execute('SELECT * FROM reports ORDER BY id DESC LIMIT 100')]
def edit(qid,payload):
 with db() as c:c.execute('INSERT OR REPLACE INTO edits VALUES(?,?)',(qid,json.dumps(payload,ensure_ascii=False)))
def edits():
 with db() as c:return {x[0]:json.loads(x[1]) for x in c.execute('SELECT * FROM edits')}
def daily_save(day,pid,score,elapsed):
 if not pid:return
 with db() as c:c.execute('INSERT OR IGNORE INTO daily VALUES(?,?,?,?)',(day,pid,score,elapsed))
def daily_rank(day):
 with db() as c:return [dict(x) for x in c.execute('SELECT name,score,elapsed FROM daily JOIN profiles ON profiles.id=daily.profile WHERE day=? ORDER BY score DESC,elapsed ASC LIMIT 50',(day,))]
