from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import json, time, random, secrets, threading, unicodedata, re, os
from difflib import SequenceMatcher
from urllib.parse import urlparse, parse_qs
ROOT=Path(__file__).parent
BANK=json.loads((ROOT/'questions.json').read_text(encoding='utf8'))
ROOMS={}; LOCK=threading.RLock()
LOBBY_TIMEOUT=60; GAME_TIMEOUT=120
CATEGORIES={'geral':'Geral',**BANK['categories']}
LEVELS={'mista':'Mista (12,5 / 12,5 / 45 / 20 / 10%)','muito_facil':'Muito fácil','facil':'Fácil','media':'Médio','dificil':'Difícil','impossivel':'Impossível'}
READ_SECONDS=4; REVEAL_SECONDS=6
def now(): return time.time()
def norm(s): return ' '.join(re.sub(r'[^a-z0-9 ]',' ',unicodedata.normalize('NFKD',s.lower()).encode('ascii','ignore').decode()).split())
def correct(s,answers):
 a=norm(s)
 return bool(a) and any(a==norm(b) or (not any(ch.isdigit() for ch in a+norm(b)) and len(a)>=5 and len(norm(b))>=5 and abs(len(a)-len(norm(b)))<=2 and SequenceMatcher(None,a,norm(b)).ratio()>=.88) for b in answers)
def name(r,p): return (r['players'].get(p) or r['former_players'][p])['name']
def available(r,kind):
 return [i for i,item in enumerate(BANK[kind]) if (kind!='quiz' or r['category']=='geral' or item['category']==r['category']) and ((r['difficulty'] if kind=='quiz' else r['career_difficulty'])=='mista' or item['difficulty']==(r['difficulty'] if kind=='quiz' else r['career_difficulty']))]
def pick(r,kind):
 if not r['decks'][kind]:
  r['decks'][kind]=available(r,kind);random.shuffle(r['decks'][kind])
  if len(r['decks'][kind])>1 and r['decks'][kind][-1]==r['last'][kind]: r['decks'][kind][-1],r['decks'][kind][0]=r['decks'][kind][0],r['decks'][kind][-1]
 i=r['decks'][kind].pop();r['last'][kind]=i;item=BANK[kind][i]
 r['question_meta']={'difficulty':item['difficulty'],'category':item.get('category'),'display':item.get('display',item['answers'][0])}
 return [item['clues'] if kind=='career' else item['question'],*item['answers']]
def new_question(r):
 r['round']+=1; phase=r['phase']
 if phase=='team':
  n=r['size']; a,b=r['teams']; i=r['team_turn']; r['active']=[a[i%n],b[(i//n+i%n)%n]]; r['team_turn']+=1
 elif phase=='career': r['active']=[p for p in r['winners'] if p not in r['qualified']]
 elif phase=='semi': r['active']=r['bracket'][r['semi_index']][:]
 elif phase=='final': r['active']=r['finalists'][:]
 else: return
 r['question']=pick(r,'career' if phase=='career' else 'quiz'); r['tried']=[];r['holder']=None;r['status']='buzz';r['deadline']=now()+r['buzz_seconds'];r['notice']='Valendo!';r['reveal']=None;r['pending']=None
 r['career_visible']=1 if phase=='career' else 0;r['career_step']=0;r['passed']=[];r['result_kind']=None
 if phase=='career':r['deadline']=0;r['notice']='Primeiro clube revelado. Dê seu palpite ou passe a pista.'
 else:r['status']='ready';r['deadline']=now()+READ_SECONDS;r['notice']='Leia a pergunta. Prepare-se para o buzzer!'

def reveal(r,notice,next_step=None,result='pass'):
 r['status']='reveal';r['deadline']=now()+REVEAL_SECONDS;r['notice']=notice;r['reveal']=r['question_meta']['display'];r['holder']=None;r['pending']=next_step;r['result_kind']=result

def advance(r):
 p=r['pending']; r['pending']=None
 if p=='teamwon':
  r['winners']=r['teams'][0 if r['team_score'][0]>=r['target'] else 1][:];r['qualified']=[]
  if r['size']==2: r['finalists']=r['winners'][:];r['phase']='final';r['duel_score']={x:0 for x in r['finalists']}
  else: r['phase']='career'
 elif p=='careerwon':
  if r['size']==5:
   a,b,c,d=r['qualified'];r['bracket']=[[a,d],[b,c]];r['semi_index']=0;r['phase']='semi';r['duel_score']={x:0 for x in r['bracket'][0]}
  else: r['phase']='final';r['finalists']=r['qualified'][:];r['duel_score']={x:0 for x in r['finalists']}
 elif p=='semiwon':
  winner=max(r['duel_score'],key=r['duel_score'].get);r['finalists'].append(winner)
  if r['semi_index']==0:r['semi_index']=1;r['duel_score']={x:0 for x in r['bracket'][1]}
  else:r['phase']='final';r['duel_score']={x:0 for x in r['finalists']}
 elif p=='champion':
  r['champion']=max(r['duel_score'],key=r['duel_score'].get);r['phase']='done';r['status']='done';r['deadline']=0;r['notice']='Temos um campeão!';return
 new_question(r)

def career_remaining(r):
 return [p for p in r['active'] if p not in r['tried']]

def career_next_clue(r,msg,unanimous=False):
 r['holder']=None;r['passed']=[];r['career_step']+=1
 if not career_remaining(r):
  reveal(r,msg+' Todos erraram ou esgotaram o tempo.',result='wrong');return
 if r['career_visible']<len(r['question'][0]):
  r['career_visible']+=1;msg+=' Próximo clube revelado.'
 elif unanimous:
  reveal(r,msg+' Não há mais clubes.');return
 else:msg+=' Último clube já revelado.'
 r['status']='buzz';r['deadline']=0;r['notice']=msg

def career_pass(r,p,round_id,step):
 if r['phase']!='career' or r['status']!='buzz' or round_id!=r['round'] or step!=r['career_step'] or p not in career_remaining(r) or p in r['passed']:
  raise ValueError('Não é possível passar esta pista.')
 r['passed'].append(p)
 if all(x in r['passed'] for x in career_remaining(r)):
  career_next_clue(r,'Todos os jogadores disponíveis passaram.',unanimous=True)

def vote_pass(r,p,round_id,step):
 if r['phase']=='career':return career_pass(r,p,round_id,step)
 if r['status']!='buzz' or round_id!=r['round'] or p not in r['active'] or p in r['passed']:
  raise ValueError('Não é possível passar esta pergunta.')
 r['passed'].append(p)
 if all(x in r['passed'] for x in r['active']):reveal(r,'Os dois duelistas passaram. Nenhum ponto.')

def fail(r,msg):
 wrong=r['holder']
 if wrong and wrong not in r['tried']:r['tried'].append(wrong)
 r['holder']=None
 if r['phase']=='career':career_next_clue(r,msg);return
 opponent=next((p for p in r['active'] if p!=wrong),None)
 if opponent is None:reveal(r,msg,result='wrong');return
 award(r,opponent,reason=msg+' '+name(r,opponent)+' ganha 1 ponto!',result='wrong')

def tick(r):
 if r['phase'] in ('lobby','done') or not r['deadline'] or now()<r['deadline']:return
 if r['status']=='ready':r['status']='buzz';r['deadline']=now()+r['buzz_seconds'];r['notice']='VALENDO! Acione o buzzer ou passe.'
 elif r['status']=='reveal':advance(r)
 elif r['status']=='answer':fail(r,name(r,r['holder'])+' deixou o tempo acabar.')
 elif r['status']=='buzz':reveal(r,'Tempo de buzzer encerrado. Nenhum ponto.')
def award(r,p,reason=None,result='correct'):
 msg=reason or name(r,p)+' acertou!'; phase=r['phase']; step=None
 if phase=='team':
  t=0 if p in r['teams'][0] else 1;r['team_score'][t]+=1
  if r['team_score'][t]>=r['target']:step='teamwon';msg+=' Equipe classificada!'
 elif phase=='career':
  r['qualified'].append(p);msg+=' Vaga garantida!'
  if len(r['qualified'])>= (4 if r['size']==5 else 2):step='careerwon'
 else:
  r['duel_score'][p]+=1
  if r['duel_score'][p]>=r['target']:step='semiwon' if phase=='semi' else 'champion'
 reveal(r,msg,step,result=result)
def public(r,p):
 return {k:r[k] for k in ['code','size','individual','capacity','phase','status','teams','team_score','active','tried','holder','deadline','notice','reveal','round','qualified','winners','bracket','semi_index','finalists','duel_score','champion','target','host','buzz_seconds','answer_seconds','career_visible','career_step','passed','category','difficulty','career_difficulty','result_kind']} | {'players':{k:{'name':v['name'],'left':False} for k,v in r['players'].items()} | {k:{'name':v['name'],'left':True} for k,v in r['former_players'].items()},'you':p,'question':(r['question'][0][:r['career_visible']] if r['phase']=='career' and r['status']!='reveal' else r['question'][0]) if r['question'] and r['phase'] not in ('lobby','done') else None,'server_time':now(),'read_seconds':READ_SECONDS,'reveal_seconds':REVEAL_SECONDS,'category_label':CATEGORIES[r['category']],'difficulty_label':LEVELS[r['difficulty']],'career_difficulty_label':LEVELS[r['career_difficulty']],'question_difficulty':r['question_meta']['difficulty'] if r['question'] and r['phase'] not in ('lobby','done') else None,'question_category':CATEGORIES.get(r['question_meta']['category']) if r['question'] and r['phase'] not in ('lobby','done') else None}
def create(d):
 size=int(d.get('size',3));individual=d.get('individual',False) is True;target=int(d.get('target',10));buzz=int(d.get('buzz_seconds',20));ans=int(d.get('answer_seconds',18))
 if size not in ((2,3) if individual else (2,3,4,5)) or not 1<=target<=30 or not 5<=buzz<=120 or not 5<=ans<=60:raise ValueError('Configuração inválida.')
 category=d.get('category','geral');difficulty=d.get('difficulty','mista');career_difficulty=d.get('career_difficulty','mista')
 if category not in CATEGORIES or difficulty not in LEVELS or career_difficulty not in LEVELS:raise ValueError('Categoria ou dificuldade inválida.')
 code=''.join(random.choices('ABCDEFGHJKLMNPQRSTUVWXYZ23456789',k=5))
 while code in ROOMS:code=''.join(random.choices('ABCDEFGHJKLMNPQRSTUVWXYZ23456789',k=5))
 r=dict(code=code,category=category,difficulty=difficulty,career_difficulty=career_difficulty,question_meta={},size=size,individual=individual,capacity=size if individual else 2*size,target=target,buzz_seconds=buzz,answer_seconds=ans,phase='lobby',status='lobby',players={},former_players={},teams=[[],[]],team_score=[0,0],active=[],tried=[],holder=None,deadline=0,notice='',reveal=None,round=0,qualified=[],winners=[],bracket=[],semi_index=0,finalists=[],duel_score={},champion=None,host=None,question=None,team_turn=0,decks={'quiz':[],'career':[]},last={'quiz':None,'career':None},pending=None,career_visible=0,career_step=0,passed=[],result_kind=None);ROOMS[code]=r;return r
def join(r,d):
 if r['phase']!='lobby':raise ValueError('Partida já começou.')
 n=str(d.get('name','')).strip()[:25]
 if not n:raise ValueError('Informe seu nome.')
 if len(r['players'])>=r['capacity']:raise ValueError('Sala cheia.')
 if any(norm(v['name'])==norm(n) for v in r['players'].values()):raise ValueError('Nome já utilizado.')
 p=secrets.token_urlsafe(18);r['players'][p]={'name':n,'last_seen':now()}
 if not r['individual']:
  t=0 if len(r['teams'][0])<=len(r['teams'][1]) else 1;r['teams'][t].append(p)
 if not r['host']:r['host']=p
 return p
def start(r):
 if r['individual']:
  if len(r['players'])!=r['capacity']:raise ValueError('Aguarde todos os jogadores.')
  r['winners']=list(r['players']);random.shuffle(r['winners'])
  if r['size']==2:
   r['phase']='final';r['finalists']=r['winners'][:];r['duel_score']={x:0 for x in r['finalists']}
  else:r['phase']='career'
 else:
  if any(len(t)!=r['size'] for t in r['teams']):raise ValueError('Preencha as duas equipes.')
  r['phase']='team';random.shuffle(r['teams'][0]);random.shuffle(r['teams'][1])
 new_question(r)

def reset_lobby(r,notice=''):
 r['teams']=[[p for p in team if p in r['players']] for team in r['teams']]
 # Balance remaining players, so a replacement can join any vacant slot.
 if not r['individual']:
  a,b=r['teams']
  while abs(len(a)-len(b))>1:
   big,small=(a,b) if len(a)>len(b) else (b,a);small.append(big.pop())
 r['former_players'].clear()
 r.update(phase='lobby',status='lobby',team_score=[0,0],active=[],tried=[],holder=None,deadline=0,notice=notice,reveal=None,round=0,qualified=[],winners=[],bracket=[],semi_index=0,finalists=[],duel_score={},champion=None,question=None,team_turn=0,pending=None,career_visible=0,career_step=0,passed=[],result_kind=None)

def competing(r,p):
 phase=r['phase']
 if phase=='team':return True
 if phase=='career':return p in r['winners']
 if phase=='semi':return p in r['finalists'] or any(p in pair for pair in r['bracket'][r['semi_index']:])
 if phase=='final':return p in r['finalists']
 return False

def leave_room(r,p,reason='saiu da sala'):
 if p not in r['players']:return
 v=r['players'].pop(p);msg=v['name']+' '+reason+'.'
 if not r['players']:
  ROOMS.pop(r['code'],None);return
 if r['host']==p:r['host']=next(iter(r['players']));msg+=' Novo anfitrião: '+name(r,r['host'])+'.'
 if r['phase']=='lobby':
  for team in r['teams']:
   if p in team:team.remove(p)
  r['notice']=msg
 elif competing(r,p):
  reset_lobby(r,msg+' Torneio interrompido; preencha as vagas para iniciar novamente.')
 else:
  # Preserve historical labels and scores, but invalidate the departed session.
  r['former_players'][p]=v

def sweep():
 t=now()
 for r in list(ROOMS.values()):
  limit=LOBBY_TIMEOUT if r['phase']=='lobby' else GAME_TIMEOUT
  for p,v in list(r['players'].items()):
   if t-v['last_seen']>=limit:leave_room(r,p,'foi desconectado por inatividade')

def cleanup_loop():
 while True:
  time.sleep(2)
  with LOCK:
   sweep()
   for r in list(ROOMS.values()):tick(r)

# Use public opaque IDs separate from authentication secrets: never disclose a player's token.
def output(r,p):
 s=public(r,p);mapping={key:v['id'] for key,v in (r['players'] | r['former_players']).items()}
 def scrub(v):
  if isinstance(v,str):return mapping.get(v,v)
  if isinstance(v,list):return [scrub(x) for x in v]
  if isinstance(v,dict):return {mapping.get(k,k):scrub(x) for k,x in v.items()}
  return v
 return scrub(s)
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def send_json(self,d,status=200):
  raw=json.dumps(d,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
 def do_GET(self):
  u=urlparse(self.path)
  if u.path=='/':
   data=(ROOT/'index.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Cache-Control','no-cache');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data);return
  if u.path=='/api/state':
   q=parse_qs(u.query);code=q.get('code',[''])[0];p=q.get('token',[''])[0]
   with LOCK:
    r=ROOMS.get(code)
    if not r or p not in r['players']:self.send_json({'error':'Sala ou sessão não encontrada.'},404);return
    r['players'][p]['last_seen']=now();tick(r);self.send_json(output(r,p));return
  self.send_json({'error':'Não encontrado'},404)
 def do_POST(self):
  if self.path!='/api/action':self.send_json({'error':'Não encontrado'},404);return
  try:
   length=int(self.headers.get('Content-Length',0))
   if length>10000:raise ValueError('Pedido muito grande.')
   d=json.loads(self.rfile.read(length));act=d.get('action')
   with LOCK:
    if act in ('create','join'):
     r=create(d) if act=='create' else ROOMS.get(str(d.get('code','')).upper())
     if not r:raise ValueError('Sala não encontrada.')
     p=join(r,d);r['players'][p]['id']=secrets.token_hex(5);self.send_json({'token':p,'code':r['code'],'state':output(r,p)});return
    r=ROOMS.get(d.get('code'));p=d.get('token')
    if act=='leave':
     if r and p in r['players']:leave_room(r,p)
     self.send_json({'left':True});return
    if not r or p not in r['players']:raise ValueError('Sessão inválida.')
    r['players'][p]['last_seen']=now();tick(r)
    if act=='team':
     if r['phase']!='lobby' or r['individual']:raise ValueError('Escolha de equipe indisponível.')
     t=int(d.get('team'));old=0 if p in r['teams'][0] else 1
     if t not in (0,1):raise ValueError('Equipe inválida.')
     if t!=old:
      if len(r['teams'][t])>=r['size']:raise ValueError('Equipe cheia.')
      r['teams'][old].remove(p);r['teams'][t].append(p)
    elif act=='start':
     if p!=r['host'] or r['phase']!='lobby':raise ValueError('Ação indisponível.')
     start(r)
    elif act=='buzz':
     if r['status']!='buzz' or p not in r['active'] or p in r['tried'] or d.get('round')!=r['round']:raise ValueError('Buzzer indisponível.')
     if r['phase']=='career' and d.get('career_step')!=r['career_step']:raise ValueError('A pista mudou. Tente novamente.')
     r['holder']=p;r['status']='answer';r['deadline']=now()+r['answer_seconds'];r['notice']=name(r,p)+' acionou o buzzer!'
    elif act=='answer':
     if r['status']!='answer' or p!=r['holder'] or d.get('round')!=r['round']:raise ValueError('Não é sua vez.')
     a=str(d.get('answer','')).strip()[:150]
     if not a:raise ValueError('Digite uma resposta.')
     if correct(a,r['question'][1:]):award(r,p)
     else:fail(r,name(r,p)+' errou.')
    elif act=='pass':
     vote_pass(r,p,d.get('round'),d.get('career_step'))
    elif act=='skip':
     raise ValueError('Agora a pergunta só pode ser pulada por votação dos participantes ativos.')
    elif act=='restart':
     if p!=r['host'] or r['phase']!='done':raise ValueError('Ação indisponível.')
     reset_lobby(r)
    else:raise ValueError('Ação inválida.')
    self.send_json({'state':output(r,p)})
  except (ValueError,TypeError,KeyError,AttributeError) as e:self.send_json({'error':str(e)},400)
if __name__=='__main__':
 threading.Thread(target=cleanup_loop,daemon=True).start();port=int(os.environ.get('PORT','8080'));print(f'Cobra da Bola: http://localhost:{port}',flush=True);ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
