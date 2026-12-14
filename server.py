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
READ_SECONDS=4; REVEAL_SECONDS=6; WORD_SECONDS=.34; DISCONNECT_GRACE=15
PRIZES=[0,1000,2000,3000,4000,5000,10000,20000,30000,50000,100000,150000,250000,400000,500000,1000000]
BOT_LEVELS={"facil":.72,"media":1.0,"dificil":1.22}
def now(): return time.time()
def norm(s): return ' '.join(re.sub(r'[^a-z0-9 ]',' ',unicodedata.normalize('NFKD',s.lower()).encode('ascii','ignore').decode()).split())
def correct(s,answers):
 a=norm(s)
 return bool(a) and any(a==norm(b) or (not any(ch.isdigit() for ch in a+norm(b)) and len(a)>=5 and len(norm(b))>=5 and abs(len(a)-len(norm(b)))<=2 and SequenceMatcher(None,a,norm(b)).ratio()>=.88) for b in answers)
# Career answers may use the family name without requiring the given name.
# Keep this rule out of ordinary quiz answers (clubs, countries, numbers, etc.).
_CAREER_TRANSLIT=str.maketrans({'ł':'l','ø':'o','đ':'d','ß':'ss','æ':'ae','œ':'oe','ı':'i','ð':'d','þ':'th'})
def career_norm(value):
 return norm(str(value).lower().translate(_CAREER_TRANSLIT))

def career_surnames(full_name):
 parts=str(full_name).strip().split()
 if len(parts)<2:return set()
 whole=career_norm(full_name)
 # These players use the East Asian family-name-first convention.
 eastern={'park ji sung','son heung min','cha du ri','cha bum kun','ki sung yueng','lee chung yong'}
 if whole in eastern:return {career_norm(parts[0])}
 # Preserve compound surnames rather than matching an arbitrary word in a name.
 end=career_norm(parts[-1]);start=len(parts)-1
 if end in {'junior','jr','filho','neto','sobrinho','gaucho','fenomeno','imperador','ii','iii'}:return set()
 particles={'de','da','do','das','dos','del','della','di','du','des','van','von','den','der','ter','ten','la','le','al','el','mac','mc','st','san','santa'}
 while start>1 and career_norm(parts[start-1]) in particles:start-=1
 if whole=='nelson haedo valdez':start=1
 surname=career_norm(' '.join(parts[start:]))
 return {surname} if len(surname.replace(' ',''))>=2 else set()

def correct_for_round(r,answer):
 answers=r['question'][1:]
 # A career question always has a list of club clues, including reverse/training.
 if not isinstance(r['question'][0],list):return correct(answer,answers)
 guess=career_norm(answer)
 if not guess:return False
 known={career_norm(x) for x in answers}
 if guess in known or guess in career_surnames(answers[0]):return True
 # Preserve old aliases and typo tolerance, but never accept another explicitly
 # named footballer just because their complete name resembles the target.
 if any(guess==career_norm(item['answers'][0]) for item in BANK['career'] if item['answers'] and career_norm(item['answers'][0]) not in known):return False
 return correct(answer,answers)

def name(r,p): return (r['players'].get(p) or r['former_players'][p])['name']
def parse_categories(d):
 raw=d.get('categories', [d.get('category','geral')])
 if not isinstance(raw,list) or not raw or any(not isinstance(x,str) or x not in CATEGORIES for x in raw):raise ValueError('Selecione uma ou mais categorias válidas.')
 if 'geral' in raw:return 'geral',list(BANK['categories'])
 selected=list(dict.fromkeys(raw))
 if len(selected)==len(BANK['categories']):return 'geral',list(BANK['categories'])
 return (selected[0] if len(selected)==1 else 'mixed'),selected

def category_scope(r):
 # Temporary category overrides (duel slots/comeback) deliberately take precedence.
 cat=r['category']
 return list(BANK['categories']) if cat=='geral' else r['categories'] if cat=='mixed' else [cat]

def category_matches(r,q):return q['category'] in category_scope(r)

def category_label(r):
 return 'Geral' if r['category']=='geral' else ' + '.join(CATEGORIES[x] for x in category_scope(r))

def available(r,kind):
 return [i for i,item in enumerate(BANK[kind]) if (kind!='quiz' or category_matches(r,item)) and ((r['difficulty'] if kind=='quiz' else r['career_difficulty'])=='mista' or item['difficulty']==(r['difficulty'] if kind=='quiz' else r['career_difficulty']))]
def mixed_deck(indices):
 # Randomized category/style buckets. Exhaust every index once, without favoring a single theme in short games.
 buckets={}
 for i in indices:
  q=BANK['quiz'][i];buckets.setdefault((q['category'],q.get('style','outros')),[]).append(i)
 for bucket in buckets.values():random.shuffle(bucket)
 result=[];previous_cat=None;previous_style=None
 while buckets:
  keys=list(buckets);alternatives=[k for k in keys if k[0]!=previous_cat and k[1]!=previous_style] or [k for k in keys if k[0]!=previous_cat] or [k for k in keys if k[1]!=previous_style] or keys
  categories=list(dict.fromkeys(k[0] for k in alternatives));cat=random.choice(categories);key=random.choice([k for k in alternatives if k[0]==cat]);result.append(buckets[key].pop());previous_cat,previous_style=key
  if not buckets[key]:del buckets[key]
 return list(reversed(result))

def pick(r,kind):
 if not r['decks'][kind]:
  r['decks'][kind]=available(r,kind);random.shuffle(r['decks'][kind])
  if len(r['decks'][kind])>1 and r['decks'][kind][-1]==r['last'][kind]: r['decks'][kind][-1],r['decks'][kind][0]=r['decks'][kind][0],r['decks'][kind][-1]
 i=r['decks'][kind].pop();r['last'][kind]=i;item=BANK[kind][i]
 r['question_meta']={'difficulty':item['difficulty'],'category':item.get('category'),'display':item.get('display',item['answers'][0])}
 return [item['clues'] if kind=='career' else item['question'],*item['answers']]
def solo_pick(r):
 level=r['difficulty']
 if level=='mista':level=['muito_facil']*3+['facil']*3+['media']*5+['dificil']*3+['impossivel'];level=level[r['solo_correct']]
 candidates=[i for i,q in enumerate(BANK['quiz']) if category_matches(r,q) and q['difficulty']==level and i not in r['solo_seen']]
 if not candidates: candidates=[i for i in available(r,'quiz') if i not in r['solo_seen']]
 if not candidates:raise ValueError('Banco de perguntas insuficiente para o desafio.')
 i=random.choice(candidates);r['solo_seen'].append(i);q=BANK['quiz'][i];r['question_meta']={'difficulty':q['difficulty'],'category':q['category'],'display':q.get('display',q['answers'][0])};return [q['question'],*q['answers']]

def visible_words(r):
 if not r['question'] or r['phase']=='career':return 0
 total=len(r['question'][0].split())
 if r['status']=='ready':return 0
 if r['status']=='reveal':return total
 if r['status']=='answer':return r['frozen_words']
 return min(total,max(1,1+int((now()-r['word_start'])/WORD_SECONDS)))

def buzz(r,p,seen=None):
 if r['phase']!='career':
  count=visible_words(r)
  if isinstance(seen,int):count=max(0,min(count,seen))
  r['frozen_words']=count
 r['holder']=p;r['status']='answer';r['deadline']=now()+r['answer_seconds'];r['notice']=name(r,p)+' acionou o buzzer!';r['bot_plan']=None

def new_question(r):
 r['round']+=1; phase=r['phase']
 if phase=='team':
  # Team order is shuffled once at start; matching slots are fixed opponents.
  # Both teams cycle through the same slot, including after a full rotation.
  a,b=r['teams']; i=r['team_turn'] % r['size']; r['active']=[a[i],b[i]]; r['team_turn']+=1
 elif phase=='career': r['active']=[p for p in r['winners'] if p not in r['qualified']]
 elif phase=='semi': r['active']=r['bracket'][r['semi_index']][:]
 elif phase=='final': r['active']=r['finalists'][:]
 elif phase=='solo':r['active']=[r['host']]
 else: return
 r['question']=solo_pick(r) if phase=='solo' else pick(r,'career' if phase=='career' else 'quiz');r['word_start']=0;r['frozen_words']=0;r['bot_plan']=None; r['tried']=[];r['holder']=None;r['status']='buzz';r['deadline']=now()+r['buzz_seconds'];r['notice']='Valendo!';r['reveal']=None;r['pending']=None
 r['career_visible']=1 if phase=='career' else 0;r['career_step']=0;r['passed']=[];r['result_kind']=None
 if phase=='career':r['deadline']=0;r['notice']='Primeiro clube revelado. Dê seu palpite ou passe a pista.'
 else:r['status']='ready';r['deadline']=now()+READ_SECONDS;r['notice']='Prepare-se! A pergunta será revelada após a contagem.'

def reveal(r,notice,next_step=None,result='pass'):
 r['status']='reveal';r['deadline']=now()+REVEAL_SECONDS;r['notice']=notice;r['reveal']=r['question_meta']['display'];r['holder']=None;r['pending']=next_step;r['result_kind']=result

def advance(r):
 p=r['pending']; r['pending']=None
 # A unanimous pass consumes the question, not the team's duel slot.
 if p=='team_retry' and r['phase']=='team':r['team_turn']-=1
 if p=='solo_done':
  r['phase']='done';r['status']='done';r['deadline']=0;r['champion']=r['host'];return
 if p=='teamwon':
  r['winners']=r['teams'][0 if r['team_score'][0]>r['team_score'][1] else 1][:];r['qualified']=[]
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
 if all(x in r['passed'] for x in r['active']):
  if r['phase']=='team':reveal(r,'Os dois duelistas passaram. Nenhum ponto. A mesma dupla receberá outra pergunta.',next_step='team_retry')
  else:reveal(r,'Os dois duelistas passaram. Nenhum ponto.')

def fail(r,msg):
 wrong=r['holder']
 if wrong and wrong not in r['tried']:r['tried'].append(wrong)
 r['holder']=None
 if r['phase']=='solo':
  r['solo_prize']=PRIZES[10 if r['solo_correct']>=10 else 5 if r['solo_correct']>=5 else 0];r['solo_end']='Resposta errada ou tempo esgotado';reveal(r,msg+' Prêmio de segurança.', 'solo_done',result='wrong');return
 if r['phase']=='career':career_next_clue(r,msg);return
 opponent=next((p for p in r['active'] if p!=wrong),None)
 if opponent is None:reveal(r,msg,result='wrong');return
 award(r,opponent,reason=msg+' '+name(r,opponent)+' ganha 1 ponto!',result='wrong')

def tick(r):
 if r['phase'] in ('lobby','done') or not r['deadline'] or now()<r['deadline']:return
 if r['status']=='ready':r['status']='buzz';r['word_start']=now();r['deadline']=now()+max(r['buzz_seconds'],len(r['question'][0].split())*WORD_SECONDS+5);r['notice']='VALENDO! A pergunta está sendo revelada.'
 elif r['status']=='reveal':advance(r)
 elif r['status']=='answer':fail(r,name(r,r['holder'])+' deixou o tempo acabar.')
 elif r['status']=='buzz':
  if r['phase']=='solo':fail(r,'Tempo esgotado.')
  else:reveal(r,'Tempo de buzzer encerrado. Nenhum ponto.')
def award(r,p,reason=None,result='correct'):
 msg=reason or name(r,p)+' acertou!'; phase=r['phase']; step=None
 if phase=='solo':
  r['solo_correct']+=1;r['solo_prize']=PRIZES[r['solo_correct']];msg+=' Prêmio acumulado!';
  if r['solo_correct']==15:step='solo_done';r['solo_end']='Você chegou ao milhão!'
 elif phase=='team':
  t=0 if p in r['teams'][0] else 1;r['team_score'][t]+=1
  if r['team_score'][t]>=r['target']:step='teamwon';msg+=' Equipe classificada!'
 elif phase=='career':
  r['qualified'].append(p);msg+=' Vaga garantida!'
  if len(r['qualified'])>= (4 if r['size']==5 else 2):step='careerwon'
 else:
  r['duel_score'][p]+=1
  if r['duel_score'][p]>=r['target']:step='semiwon' if phase=='semi' else 'champion'
 reveal(r,msg,step,result=result)
def public_question(r):
 if not r['question'] or r['phase'] in ('lobby','done'):return None
 if r['phase']=='career':return r['question'][0] if r['status']=='reveal' else r['question'][0][:r['career_visible']]
 return ' '.join(r['question'][0].split()[:visible_words(r)])

def public(r,p):
 return {k:r[k] for k in ['code','size','individual','capacity','phase','status','teams','team_score','active','tried','holder','deadline','notice','reveal','round','qualified','winners','bracket','semi_index','finalists','duel_score','champion','target','host','buzz_seconds','answer_seconds','career_visible','career_step','passed','category','difficulty','career_difficulty','result_kind']} | {'players':{k:{'name':v['name'],'left':False,'bot':v.get('bot',False),'disconnected':bool(v.get('disconnect_at'))} for k,v in r['players'].items()} | {k:{'name':v['name'],'left':True} for k,v in r['former_players'].items()},'you':p,'question':public_question(r),'word_count':visible_words(r),'mode':r['mode'],'bot_level':r['bot_level'],'solo_correct':r['solo_correct'],'solo_prize':r['solo_prize'],'solo_end':r['solo_end'],'solo_next':PRIZES[min(15,r['solo_correct']+1)],'prizes':PRIZES,'server_time':now(),'read_seconds':READ_SECONDS,'reveal_seconds':REVEAL_SECONDS,'category_label':category_label(r),'categories':list(r['categories']),'difficulty_label':LEVELS[r['difficulty']],'career_difficulty_label':LEVELS[r['career_difficulty']],'question_difficulty':r['question_meta']['difficulty'] if r['question'] and r['phase'] not in ('lobby','done') else None,'question_category':CATEGORIES.get(r['question_meta']['category']) if r['question'] and r['phase'] not in ('lobby','done') else None}
def create(d):
 mode=d.get('mode','multi');bot_level=d.get('bot_level','media');
 if mode not in ('multi','solo','bots') or bot_level not in BOT_LEVELS:raise ValueError('Modo inválido.')
 size=2 if mode=='solo' else int(d.get('size',3));individual=mode=='solo' or d.get('individual',False) is True;target=int(d.get('target',10));buzz=int(d.get('buzz_seconds',20));ans=int(d.get('answer_seconds',18))
 if size not in ((2,3) if individual else (2,3,4,5)) or not 1<=target<=30 or not 5<=buzz<=120 or not 5<=ans<=60:raise ValueError('Configuração inválida.')
 category,categories=parse_categories(d if d.get('game')!='daily' else {'category':'geral'});difficulty=d.get('difficulty','mista');career_difficulty=d.get('career_difficulty','mista')
 if difficulty not in LEVELS or career_difficulty not in LEVELS:raise ValueError('Categoria ou dificuldade inválida.')
 code=''.join(random.choices('ABCDEFGHJKLMNPQRSTUVWXYZ23456789',k=5))
 while code in ROOMS:code=''.join(random.choices('ABCDEFGHJKLMNPQRSTUVWXYZ23456789',k=5))
 r=dict(code=code,category=category,categories=categories,difficulty=difficulty,career_difficulty=career_difficulty,question_meta={},size=size,individual=individual,capacity=1 if mode=='solo' else size if individual else 2*size,mode=mode,bot_level=bot_level,bot_plan=None,word_start=0,frozen_words=0,solo_correct=0,solo_prize=0,solo_end='',solo_seen=[],target=target,buzz_seconds=buzz,answer_seconds=ans,phase='lobby',status='lobby',players={},former_players={},teams=[[],[]],team_score=[0,0],active=[],tried=[],holder=None,deadline=0,notice='',reveal=None,round=0,qualified=[],winners=[],bracket=[],semi_index=0,finalists=[],duel_score={},champion=None,host=None,question=None,team_turn=0,decks={'quiz':[],'career':[]},last={'quiz':None,'career':None},pending=None,career_visible=0,career_step=0,passed=[],result_kind=None);ROOMS[code]=r;return r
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
 if r['mode']=='solo':r['phase']='solo';new_question(r);return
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
 r['former_players'].clear();r.update(solo_correct=0,solo_prize=0,solo_end='',solo_seen=[],bot_plan=None,word_start=0,frozen_words=0)
 r.update(phase='lobby',status='lobby',team_score=[0,0],active=[],tried=[],holder=None,deadline=0,notice=notice,reveal=None,round=0,qualified=[],winners=[],bracket=[],semi_index=0,finalists=[],duel_score={},champion=None,question=None,team_turn=0,pending=None,career_visible=0,career_step=0,passed=[],result_kind=None)

def competing(r,p):
 phase=r['phase']
 if phase in ('team','solo'):return True
 if phase=='career':return p in r['winners']
 if phase=='semi':return p in r['finalists'] or any(p in pair for pair in r['bracket'][r['semi_index']:])
 if phase=='final':return p in r['finalists']
 return False

def leave_room(r,p,reason='saiu da sala'):
 if p not in r['players']:return
 v=r['players'].pop(p);msg=v['name']+' '+reason+'.';print(f"Sala {r['code']}: {msg}",flush=True)
 if not any(not v.get('bot') for v in r['players'].values()):
  ROOMS.pop(r['code'],None);return
 if r['host']==p:r['host']=next(x for x,v in r['players'].items() if not v.get('bot'));msg+=' Novo anfitrião: '+name(r,r['host'])+'.'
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
  if not r['players']:ROOMS.pop(r['code'],None);continue
  limit=LOBBY_TIMEOUT if r['phase']=='lobby' else GAME_TIMEOUT
  for p,v in list(r['players'].items()):
   if v.get('bot'):continue
   if (v.get('disconnect_at') and t-v['disconnect_at']>=DISCONNECT_GRACE) or t-v['last_seen']>=limit:leave_room(r,p,'foi desconectado por inatividade')

def cleanup_loop():
 while True:
  time.sleep(.15)
  with LOCK:
   sweep()
   for r in list(ROOMS.values()):
    try:tick(r);bot_tick(r)
    except Exception as exc:print(f"Erro sala {r['code']}: {type(exc).__name__}: {exc}",flush=True)

def fill_bots(r):
 labels=['Zico','Romário','Rivaldo','Sócrates','Bebeto','Raí','Dunga','Juninho','Cafu','Tostão']
 for label in labels:
  if len(r['players'])>=r['capacity']:break
  n='Bot '+label
  if any(norm(v['name'])==norm(n) for v in r['players'].values()):continue
  p=join(r,{'name':n});r['players'][p].update(id=secrets.token_hex(5),bot=True)

def bot_tick(r):
 if r['mode']!='bots' or r['phase'] in ('lobby','done') or r['status'] not in ('buzz','answer'):return
 t=now();level=r['bot_level'];factor=BOT_LEVELS[level];difficulty=r['question_meta']['difficulty'];base={'muito_facil':.90,'facil':.78,'media':.59,'dificil':.37,'impossivel':.14}[difficulty]
 key=(r['round'],r['status'],r['career_step'],r['holder'])
 if not r['bot_plan'] or r['bot_plan']['key']!=key:
  actions=[]
  if r['status']=='answer':
   p=r['holder']
   if r['players'][p].get('bot'):
    actions.append((t+min(r['answer_seconds']-.3,random.uniform(1.4,4.5)/factor),p,'answer'))
  else:
   for p in r['active']:
    if not r['players'][p].get('bot') or p in r['tried'] or p in r['passed']:continue
    if r['phase']=='career':
     chance=min(.95,base*factor*(.45+.75*r['career_visible']/len(r['question'][0])))
     delay=random.uniform(2,5.5)/factor
    else:
     chance=min(.96,base*factor+.13);duration=len(r['question'][0].split())*WORD_SECONDS
     delay=max(.8,duration*random.uniform(.70,1.05)+random.uniform(.8,3.5)/factor)
     delay=min(delay,max(.5,r['deadline']-t-.35))
    actions.append((t+delay,p,'buzz' if random.random()<chance else 'pass'))
  r['bot_plan']={'key':key,'actions':sorted(actions)}
 plan=r['bot_plan']
 while plan['actions'] and plan['actions'][0][0]<=t:
  _,p,action=plan['actions'].pop(0)
  if action=='answer' and r['status']=='answer' and r['holder']==p:
   probability=min(.97,base*factor+.12)
   if r['phase']=='career':probability=min(.95,base*factor*(.55+.75*r['career_visible']/len(r['question'][0])))
   elif r['frozen_words']<len(r['question'][0].split()):probability*=.70+.30*r['frozen_words']/len(r['question'][0].split())
   if random.random()<probability:award(r,p)
   else:fail(r,name(r,p)+' errou.')
   return
  if r['status']!='buzz' or p not in r['active'] or p in r['tried'] or p in r['passed']:continue
  if action=='buzz':buzz(r,p);return
  vote_pass(r,p,r['round'],r['career_step'])
  if r['status']!='buzz' or r['career_step']!=key[2]:return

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
  if u.path in ('/manifest.webmanifest','/sw.js','/icon.svg','/icon-192.png','/icon-512.png'):
   path=ROOT/u.path[1:];data=path.read_bytes();self.send_response(200);self.send_header('Content-Type',{'/manifest.webmanifest':'application/manifest+json','/sw.js':'application/javascript','/icon.svg':'image/svg+xml','/icon-192.png':'image/png','/icon-512.png':'image/png'}[u.path]);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data);return
  if u.path=='/':
   data=(ROOT/'index.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Cache-Control','no-cache');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data);return
  if u.path=='/api/categories':
   with LOCK:
    counts={k:0 for k in BANK['categories']}
    for item in BANK['quiz']:counts[item['category']]+=1
    self.send_json({'categories':BANK['categories'],'counts':counts});return
  if u.path=='/api/state':
   q=parse_qs(u.query);code=q.get('code',[''])[0];p=q.get('token',[''])[0]
   with LOCK:
    r=ROOMS.get(code)
    if not r or p not in r['players']:self.send_json({'error':'Sala ou sessão não encontrada.'},404);return
    r['players'][p]['last_seen']=now();r['players'][p].pop('disconnect_at',None);tick(r);bot_tick(r);self.send_json(output(r,p));return
  self.send_json({'error':'Não encontrado'},404)
 def do_POST(self):
  if self.path!='/api/action':self.send_json({'error':'Não encontrado'},404);return
  try:
   length=int(self.headers.get('Content-Length',0))
   if length>10000:raise ValueError('Pedido muito grande.')
   d=json.loads(self.rfile.read(length));act=str(d.get('action',''))
   with LOCK:
    extra=arena_extra.api(d)
    if extra is not None:self.send_json(extra);return
    if act in ('create','join'):
     r=create(d) if act=='create' else ROOMS.get(str(d.get('code','')).upper())
     if not r:raise ValueError('Sala não encontrada.')
     p=join(r,d);r['players'][p]['id']=secrets.token_hex(5)
     if act=='create' and r['mode']=='bots':fill_bots(r)
     if act=='create' and r['mode'] in ('solo','bots'):start(r)
     self.send_json({'token':p,'code':r['code'],'state':output(r,p)});return
    r=ROOMS.get(d.get('code'));p=d.get('token')
    if act=='disconnect':
     if r and p in r['players']:r['players'][p]['disconnect_at']=now()
     self.send_json({'disconnected':True});return
    if act=='leave':
     if r and p in r['players']:leave_room(r,p)
     self.send_json({'left':True});return
    if not r or p not in r['players']:raise ValueError('Sessão inválida.')
    r['players'][p]['last_seen']=now();r['players'][p].pop('disconnect_at',None);tick(r);bot_tick(r)
    rid=d.get('request_id');history=r.setdefault('seen_actions',{}).setdefault(p,[])
    if isinstance(rid,str) and rid in history:self.send_json({'state':output(r,p)});return
    if arena_extra.action(r,p,d):pass
    elif act=='solo_stop':
     if r['phase']!='solo' or p!=r['host'] or r['status'] not in ('ready','buzz'):raise ValueError('Ação indisponível.')
     r['solo_end']='Você decidiu parar e garantir o prêmio.';r['phase']='done';r['status']='done';r['deadline']=0;r['champion']=p
    elif act=='team':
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
     buzz(r,p,d.get('word_count'))
    elif act=='answer':
     if r['status']!='answer' or p!=r['holder'] or d.get('round')!=r['round']:raise ValueError('Não é sua vez.')
     a=str(d.get('answer','')).strip()[:150]
     if not a:raise ValueError('Digite uma resposta.')
     r['last_guess']=a
     if correct_for_round(r,a):award(r,p)
     else:fail(r,name(r,p)+' errou.')
    elif act=='pass':
     if r['phase']=='solo':raise ValueError('O desafio do milhão não permite pular perguntas.')
     vote_pass(r,p,d.get('round'),d.get('career_step'))
    elif act=='skip':
     raise ValueError('Agora a pergunta só pode ser pulada por votação dos participantes ativos.')
    elif act=='restart':
     if p!=r['host'] or r['phase']!='done':raise ValueError('Ação indisponível.')
     reset_lobby(r)
     if r['mode'] in ('solo','bots'):start(r)
    else:raise ValueError('Ação inválida.')
    if isinstance(rid,str) and len(rid)<=80:
     history.append(rid);del history[:-100]
    self.send_json({'state':output(r,p)})
  except (ValueError,TypeError,KeyError,AttributeError,IndexError) as e:self.send_json({'error':str(e)},400)
import arena_extra
arena_extra.install(globals())
import arena_v10
arena_v10.install(globals())
import arena_transport
arena_transport.install(globals())
if __name__=='__main__':
 threading.Thread(target=cleanup_loop,daemon=True).start();port=int(os.environ.get('PORT','8080'));print(f'Cobra da Bola: http://localhost:{port}',flush=True);ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
