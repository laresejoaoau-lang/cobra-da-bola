"""V10: optional match rules, private lineups, training and match telemetry."""
import random, time, math, collections, copy, json
from pathlib import Path
LISTS=json.loads(Path(__file__).with_name("lists.json").read_text(encoding="utf8"))
import arena_extra as ex
import arena_db as db
G={}; OLD={}; X={}
LEVELS=ex.LEVELS
WEIGHTS=[[50,30,20,0,0],[10,35,45,10,0],[0,15,50,30,5],[0,0,30,50,20]]
def install(g):
 global G;G=g
 for k in ['create','start','reset_lobby','new_question','pick','award','advance','buzz','reveal','public','vote_pass','tick','bot_tick']:
  OLD[k]=g[k];g[k]=globals()[k]
 for k in ['action','arc_new','arc_submit','arc_advance','api']:
  X[k]=getattr(ex,k);setattr(ex,k,globals()[k])
 ex.ARCADE['training']='Treinamento';ex.ARCADE['lists']='Lista infinita'
 # Calls from the arcade and aid modules must use the same V10 rules.
 for k in ('pick','award','buzz','new_question'):setattr(ex,k,globals()[k])
 with db.db() as c:
  c.execute('CREATE TABLE IF NOT EXISTS knowledge(qid TEXT, profile TEXT, hit INTEGER NOT NULL, created REAL)')
  c.execute('CREATE INDEX IF NOT EXISTS knowledge_q ON knowledge(qid)')
 # Calibration uses full-question attempts only, not anticipatory guesses or passes.
 db.difficulty_map=knowledge_map
 db.difficulty=lambda qid,default:knowledge_map().get(qid,default)

def knowledge_map():
 with db.db() as c: rows=c.execute('SELECT qid, avg(hit) a, count(*) n FROM knowledge GROUP BY qid HAVING count(*)>=30').fetchall()
 return {r['qid']:LEVELS[0 if r['a']>=.8 else 1 if r['a']>=.6 else 2 if r['a']>=.4 else 3 if r['a']>=.1 else 4] for r in rows}

def create(d):
 r=OLD['create'](d)
 r['rules']={k:bool(d.get(k)) for k in ['lineup','require_ready','double_point','progressive','no_timeout','reverse_career','category_duel','comeback','captain_challenge']}
 r['rules']['pass_limit']=max(0,min(10,int(d.get('pass_limit',0))))
 r['rules']['best_of']=3 if d.get('best_of') else 1
 r['rules']['lineup'] &= r['game']=='classic' and not r['individual'] and r['mode']=='multi'
 r['rules']['require_ready'] &= r['mode']=='multi'
 r['team_names']=['Time Azul','Time Vermelho'];r['team_colors']=['#60a5fa','#f87171'];r['ready_players']=[];r['lineups']=[None,None];r['captain_used']=[];r['duel_turns']=0;r['retry_count']=0;r['slot_category']={};r['started_at']=0;r['summary']={};r['pass_total']=0;r['point_value']=1;r['team_final_score']=None;r['next_category']=None;r['category_offer']=None;r['training_type']=d.get('training_type','category');r['seen_actions']={}
 if r['game']=='lists':
  if r['mode']=='solo':r['mode']='bots'
  r['capacity']=2;r['individual']=True;r['size']=2;r['ranked']=False;r['target']=min(2,r['target'])
 if r['game']=='training':
  r['mode']='solo';r['capacity']=1;r['individual']=True;r['size']=1;r['ranked']=False;r['training_type']=r['training_type'] if r['training_type'] in ['category','mistakes','weak','career','reaction','anticipation'] else 'category'
 return r

def reset_lobby(r,notice=''):
 OLD['reset_lobby'](r,notice);r.update(ready_players=[],lineups=[None,None],captain_used=[],duel_turns=0,retry_count=0,slot_category={},summary={},started_at=0,pass_total=0,point_value=1,team_final_score=None,next_category=None,category_offer=None,seen_actions={})

def captains(r):
 return [next((p for p in t if p in r['players'] and not r['players'][p].get('bot')),t[0] if t else None) for t in r['teams']]

def start(r):
 if r['rules']['require_ready'] and any(p not in r['ready_players'] for p,v in r['players'].items() if not v.get('bot')):raise ValueError('Todos os jogadores precisam confirmar que estão prontos.')
 fixed=None
 if r['rules']['lineup']:
  if any(x is None or set(x)!=set(r['teams'][i]) for i,x in enumerate(r['lineups'])):raise ValueError('Os dois capitães precisam confirmar a escalação.')
  fixed=copy.deepcopy(r['lineups'])
 r['started_at']=G['now']();r['finished_at']=None;r['rule_seen']=set();r['training_used']=[];r['summary']={p:empty() for p in r['players']}
 if fixed:
  # Same slots as the confirmed lineups. Do not shuffle, even after a full cycle.
  if any(len(t)!=r['size'] for t in fixed):raise ValueError('Equipes incompletas.')
  r['teams']=fixed;r['phase']='team';G['new_question'](r);return
 OLD['start'](r)

def empty():return dict(correct=0,wrong=0,points=0,passes=0,fastest=None,streak=0,best=0,hard=0,early_wrong=0,clutch=0)
def stat(r,p):return r['summary'].setdefault(p,empty())

def new_question(r):
 r['point_value']=2 if r['rules']['double_point'] and r['phase'] in ('team','semi','final') and random.random()<.15 else 1
 r['round_counted']=False;r['category_offer']=None
 OLD['new_question'](r)
 if r['phase']=='team' and r['rules']['comeback'] and abs(r['team_score'][0]-r['team_score'][1])>=3:
  t=0 if r['team_score'][0]<r['team_score'][1] else 1
  r['category_offer']=captains(r)[t] if not r['players'].get(captains(r)[t],{}).get('bot') else None
 # No question text is sent before the transition (existing server serializer).

def pick(r,kind):
 oldcat=r['category'];oldlevel=r['difficulty'];oldcareer=r['career_difficulty'];olddeck=r['decks'][kind];special=False
 if kind=='quiz' and r['phase']=='team':
  slot=(r['team_turn']-1)%r['size']
  if r.get('next_category'):
   r['category']=r.pop('next_category');r['next_category']=None;special=True
  elif r['rules']['category_duel'] and len(G['category_scope'](r))>1:
   r['category']=r['slot_category'].setdefault(slot,random.choice(G['category_scope'](r)));special=True
  if r['rules']['progressive'] and oldlevel=='mista':
   ratio=max(r['team_score'])/r['target'];band=0 if ratio<.3 else 1 if ratio<.6 else 2 if ratio<.9 else 3
   r['difficulty']=random.choices(LEVELS,WEIGHTS[band])[0];special=True
 if kind=='quiz' and r['game']=='training':
  r['training_used']=r.get('training_used',[]);profile=r['players'][r['host']].get('profile'); candidates=[]
  if profile and r['training_type'] in ('mistakes','weak'):
   with db.db() as c:
    if r['training_type']=='mistakes':
     candidates=[int(x[0].split(':')[1]) for x in c.execute("SELECT DISTINCT qid FROM events WHERE profile=? AND result='wrong' AND qid LIKE 'quiz:%'",(profile,)) if x[0].split(':')[1].isdigit() and int(x[0].split(':')[1])<len(G['BANK']['quiz'])]
    else:
     row=c.execute("SELECT category FROM events WHERE profile=? AND result IN ('correct','wrong') GROUP BY category ORDER BY avg(result='correct'), count(*) DESC LIMIT 1",(profile,)).fetchone()
     if row:candidates=[i for i,q in enumerate(G['BANK']['quiz']) if q['category']==row[0]]
   candidates=[i for i in candidates if i not in r['training_used'] and G['category_matches'](r,G['BANK']['quiz'][i])]
   if candidates:r['decks'][kind]=G['mixed_deck'](candidates) if kind=='quiz' else random.sample(candidates,len(candidates))
 if special:
  r['rule_seen']=r.get('rule_seen',set());candidates=[i for i in ex.available(r,kind) if i not in r['rule_seen']]
  if not candidates:
   r['difficulty']=oldlevel;candidates=[i for i in ex.available(r,kind) if i not in r['rule_seen']]
  if not candidates:r['rule_seen'].clear();candidates=ex.available(r,kind)
  r['decks'][kind]=G['mixed_deck'](candidates) if kind=='quiz' else random.sample(candidates,len(candidates))
 if not r['decks'][kind] and not ex.available(r,kind):
  if kind=='quiz':r['difficulty']='mista'
  else:r['career_difficulty']='mista'
 try:
  q=OLD['pick'](r,kind)
  if special:r['rule_seen'].add(r['last'][kind])
  if r['game']=='training' and kind=='quiz':r['training_used'].append(r['last'][kind])
 finally:
  r['category']=oldcat;r['difficulty']=oldlevel;r['career_difficulty']=oldcareer
  if special:r['decks'][kind]=olddeck
 if kind=='career' and r['rules']['reverse_career']:q=[list(reversed(q[0])),*q[1:]]
 return q

def award(r,p,reason=None,result='correct'):
 val=r.get('point_value',1) if r['phase'] in ('team','semi','final') else 1
 if val==2:
  if reason:reason=reason.replace('ganha 1 ponto!', 'ganha 2 pontos!')
  if r['phase']=='team':r['team_score'][0 if p in r['teams'][0] else 1]+=1
  else:r['duel_score'][p]+=1
 OLD['award'](r,p,(reason or G['name'](r,p)+' acertou!')+(' • 2 pontos!' if val==2 else '') if val==2 else reason,result)
 # A double point must not cause a different duel slot; score target handled by original award.

def buzz(r,p,seen=None):
 # Existing backend clamps to the server-revealed prefix. A vote is a commitment for this question.
 if p in r['passed'] and r['phase']!='career':raise ValueError('Você já passou esta pergunta.')
 OLD['buzz'](r,p,seen)

def vote_pass(r,p,round_id,step):
 if r['phase']=='team' and r['rules']['pass_limit'] and r['retry_count']>=r['rules']['pass_limit']:raise ValueError('Limite de passes desta dupla atingido.')
 OLD['vote_pass'](r,p,round_id,step)
 if r['phase']!='career':stat(r,p)['passes']+=1

def reveal(r,notice,next_step=None,result='pass'):
 OLD['reveal'](r,notice,next_step,result)

def collect(r):
 if r.get('round_counted'):return
 r['round_counted']=True;rec=r.get('round_record');replay=r.get('replay') or {}
 if r['phase']=='team' and r['pending']=='teamwon':r['team_final_score']=list(r['team_score'])
 if r['result_kind']=='pass':r['pass_total']+=1
 if not rec:return
 p,res=rec
 if not p or res not in ('correct','wrong'):return
 s=stat(r,p);s[res]+=1;s['streak']=s['streak']+1 if res=='correct' else 0;s['best']=max(s['best'],s['streak'])
 reaction=replay.get('reaction')
 if reaction is not None:s['fastest']=reaction if s['fastest'] is None else min(s['fastest'],reaction)
 hard=r['question_meta'].get('difficulty') in ('dificil','impossivel')
 if res=='correct' and hard:s['hard']+=1
 full=r['phase']!='career' and replay.get('words',0)>=len(r['question'][0].split())
 if res=='wrong' and not full and r['phase']!='career':s['early_wrong']+=1
 if full and not r['players'].get(p,{}).get('bot'):
  with db.db() as c:c.execute('INSERT INTO knowledge VALUES(?,?,?,?)',(r['qid'],r['players'].get(p,{}).get('profile'),int(res=='correct'),time.time()))
 winner=p if res=='correct' else next((x for x in r['active'] if x!=p),None) if r['phase'] in ('team','semi','final') else None
 if winner:
  stat(r,winner)['points']+=r.get('point_value',1) if r['phase'] in ('team','semi','final') else 1
  if r['pending'] in ('teamwon','semiwon','champion'):stat(r,winner)['clutch']+=1

def advance(r):
 collect(r)
 if r['phase']=='team':
  if r['pending']=='team_retry':r['retry_count']+=1
  elif r['pending']!='teamwon':
   r['retry_count']=0;r['duel_turns']+=1
   if r['rules']['best_of']==3 and r['duel_turns']<3:r['pending']='team_retry'
   else:r['duel_turns']=0
 OLD['advance'](r)
 if r['phase']=='done':r['finished_at']=G['now']()

def tick(r):
 if r['rules']['no_timeout'] and r['phase'] in ('team','final','semi') and r['status']=='buzz' and r['deadline'] and G['now']()>=r['deadline']:
  r['deadline']=G['now']()+r['buzz_seconds']
 if r['game']=='lists' and r['phase']=='arcade':
  if r['status']=='reveal' and G['now']()>=r['deadline']:arc_advance(r)
  elif r['status']=='buzz':
   p=r['active'][0];a=r['arc']
   if r['players'][p].get('bot') and G['now']()>=a.get('list_bot_due',float('inf')):
    remaining=[x for i,x in enumerate(a['list_pool']['answers']) if i not in a['list_used']];hit=remaining and random.random()<max(.25,.92-.07*len(a['list_used']))*G['BOT_LEVELS'][r['bot_level']];arc_submit(r,p,random.choice(remaining)[0] if hit else None)
   elif G['now']()>=r['deadline']:arc_submit(r,p,None)
  return
 if r['game']=='training' and r['phase']=='arcade' and r['status']=='answer':
  if G['now']()>=r['deadline']:
   r['status']='buzz';arc_submit(r,r['host'],None)
  return
 OLD['tick'](r)
 if r['phase']=='done' and not r.get('finished_at'):r['finished_at']=G['now']()

def bot_tick(r):
 if r['phase'] in ('lobby','done','arcade') or r['status'] not in ('buzz','answer') or not any(v.get('bot') for v in r['players'].values()):return
 t=G['now']();base={'muito_facil':.88,'facil':.76,'media':.57,'dificil':.34,'impossivel':.12}[r['question_meta']['difficulty']];factor=G['BOT_LEVELS'][r['bot_level']]
 def traits(p):
  return next((x for x in ex.PERSONAS if x[0]==r['players'][p].get('persona')),('Professor',1,1,'geral'))
 def skill(p):
  _,speed,accuracy,category=traits(p);f=factor*accuracy*(1.15 if category==r['question_meta'].get('category') else 1)
  if r.get('adaptive'):
   if r['phase']=='team':diff=r['team_score'][0]-r['team_score'][1];diff=diff if p in r['teams'][0] else -diff
   else:diff=r['duel_score'].get(p,0)-max([v for k,v in r['duel_score'].items() if k!=p] or [0])
   f*=.90 if diff>=3 else 1.08 if diff<=-3 else 1
  return min(.97,base*f)
 key=(r['round'],r['status'],r['career_step'],r['holder'])
 if not r.get('bot_plan') or r['bot_plan']['key']!=key:
  actions=[]
  if r['status']=='answer':
   p=r['holder']
   if r['players'][p].get('bot'):actions=[(t+min(r['answer_seconds']-.2,random.uniform(1.5,4.8)/factor),p,'answer')]
  else:
   for p in r['active']:
    if not r['players'][p].get('bot') or p in r['tried'] or p in r['passed']:continue
    _,speed,accuracy,category=traits(p)
    # A bot considers only the fraction already visible; no planned instant answer based on hidden text.
    delay=random.uniform(1.0,2.7)/speed
    actions.append((t+delay,p,'consider'))
  r['bot_plan']={'key':key,'actions':sorted(actions)}
 plan=r['bot_plan']
 while plan['actions'] and plan['actions'][0][0]<=t:
  _,p,act=plan['actions'].pop(0)
  if p not in r['players']:continue
  chance=skill(p);_,speed,accuracy,category=traits(p)
  if r['phase']=='career':fraction=r['career_visible']/max(1,len(r['question'][0]))
  else:fraction=(r['frozen_words'] if r['status']=='answer' else G['visible_words'](r))/max(1,len(r['question'][0].split()))
  if act=='answer' and r['status']=='answer' and r['holder']==p:
   probability=min(.97,(chance+.12)*(.25+.75*fraction))
   if random.random()<probability:G['award'](r,p)
   else:G['fail'](r,G['name'](r,p)+' errou.')
   return
  if r['status']!='buzz' or p not in r['active'] or p in r['tried'] or p in r['passed']:continue
  risk=.18 if traits(p)[0]=='Apressado' else .07
  if fraction>=.30 and random.random()<min(.85,(chance+risk)*(.20+.80*fraction)):
   G['buzz'](r,p);return
  if fraction>=.95 and random.random()<max(.25,.85-chance) or r['phase']=='career' and random.random()<.42:
   try:G['vote_pass'](r,p,r['round'],r['career_step'])
   except ValueError:pass # pass limit reached: continue thinking
   if r['status']!='buzz' or r['career_step']!=key[2]:return
   if p in r['passed']:continue
  plan['actions'].append((t+random.uniform(1.0,2.5)/speed,p,'consider'));plan['actions'].sort()

def public(r,p):
 s=OLD['public'](r,p);caps=captains(r);s.update(version='11.0',live_summary=r.get('summary',{}),rules=r['rules'],captains=caps,ready_players=r['ready_players'],lineup_confirmed=[x is not None for x in r['lineups']],my_lineup=next((r['lineups'][i] for i,t in enumerate(r['teams']) if p in t),None) if r['phase']=='lobby' else None,team_names=r['team_names'],team_colors=r['team_colors'],point_value=r['point_value'],retry_count=r['retry_count'],duel_turns=r['duel_turns'],category_offer=r['category_offer'],captain_used=r['captain_used'],training_type=r['training_type'])
 if r['phase']=='done':s.update(match_summary=r['summary'],pass_total=r['pass_total'],duration_seconds=max(0,int((r.get('finished_at') or G['now']())-r['started_at'])),team_final_score=r['team_final_score'])
 if r['game']=='training' and r['phase']=='arcade' and r['training_type'] in ('reaction','anticipation') and r['status'] in ('buzz','answer'):
  n=r.get('training_frozen',0) if r['status']=='answer' else max(1,1+int((G['now']()-r['training_word_start'])/r['word_seconds']))
  s['question']=' '.join(r['question'][0].split()[:n])
  s['word_count']=len(s['question'].split());s.pop('visual',None)
 if r['game']=='lists' and r['phase']=='arcade':
  a=r['arc'];s['list_used']=[a['list_pool']['answers'][i][0] for i in a['list_used']];s['source']=a['list_pool']['source'] if r['status']=='reveal' else None
 if r['game']=='championship' and r['phase']=='arcade' and r['arc'].get('groups') and r['arc']['stage']=='Grupos':
  s['arcade']['stage']='Grupo '+chr(65+r['arc']['group_idx']);s['arcade']['groups']=r['arc']['groups']
 if r['status']=='reveal' and r.get('qid','').startswith(('quiz:','career:')) and r['game']!='lists':
  kind,i=r['qid'].split(':');item=G['BANK'][kind][int(i)];s['source']=item.get('source');s['explanation']=item.get('explanation')
 return s

def action(r,p,d):
 a=d.get('action')
 if r['game']=='training' and r['phase']=='arcade' and r['training_type'] in ('reaction','anticipation'):
  if a=='train_buzz':
   if r['status']!='buzz' or p!=r['host'] or d.get('round')!=r['round']:raise ValueError('Buzzer indisponível.')
   r['training_frozen']=min(len(r['question'][0].split()),max(1,1+int((G['now']()-r['training_word_start'])/r['word_seconds'])))
   reaction=round(G['now']()-r['training_word_start'],2);st=stat(r,p);st['fastest']=reaction if st['fastest'] is None else min(st['fastest'],reaction)
   r['status']='answer';r['deadline']=G['now']()+r['answer_seconds'];return True
  if a=='arc_answer':
   if r['status']!='answer' or d.get('round')!=r['round']:raise ValueError('Acione o buzzer primeiro.')
   r['status']='buzz';return X['action'](r,p,d)
 if a=='ready':
  if r['phase']!='lobby':raise ValueError('Apenas no lobby.')
  if p in r['ready_players']:r['ready_players'].remove(p)
  else:r['ready_players'].append(p)
  return True
 if a in ('lineup','team_identity'):
  if r['phase']!='lobby' or p not in captains(r):raise ValueError('Apenas o capitão no lobby.')
  t=captains(r).index(p)
  if a=='lineup':
   if not r['rules']['lineup']:raise ValueError('Escalação não habilitada.')
   ids=d.get('order');mapping={r['players'][x]['id']:x for x in r['teams'][t]}
   if not isinstance(ids,list) or len(ids)!=r['size'] or set(ids)!=set(mapping):raise ValueError('Escalação inválida ou incompleta.')
   r['lineups'][t]=[mapping[x] for x in ids]
  else:
   n=str(d.get('name','')).strip()[:24];color=d.get('color')
   if n:r['team_names'][t]=n
   if color in ['#60a5fa','#f87171','#a3e635','#fbbf24','#c084fc','#22d3ee']:r['team_colors'][t]=color
  return True
 if a=='team' and r['phase']=='lobby':r['lineups']=[None,None];r['ready_players']=[];return False
 if a=='category_next':
  if p!=r.get('category_offer') or r['phase']!='team' or r['status'] not in ('ready','buzz') or d.get('category') not in G['category_scope'](r):raise ValueError('Escolha indisponível.')
  r['next_category']=d['category'];r['category_offer']=None;return True
 if a=='contest' and r['rules']['captain_challenge'] and r['phase']=='team':
  c=r.get('contest');t=next((i for i,x in enumerate(r['teams']) if c and c['player'] in x),None)
  if t is None or captains(r)[t]!=p or t in r['captain_used'] or r['status']!='reveal' or c['requested'] or d.get('round')!=r['round']:raise ValueError('Desafio do capitão indisponível.')
  r['captain_used'].append(t);c['requested']=True;r['deadline']=G['now']()+20;r['notice']='Desafio do capitão: votação aberta.';return True
 if a=='return_lobby':
  if p!=r['host'] or r['phase']!='done':raise ValueError('Apenas o anfitrião ao final da partida.')
  reset_lobby(r,'Pronto para a revanche.');return True
 return X['action'](r,p,d)

def arc_new(r):
 if r['game']=='lists':
  a=r['arc'];r['round']+=1;r['status']='buzz';r['reveal']=None;r['holder']=None;r['passed']=[];r['tried']=[];r['replay']=None;r['result_kind']=None;r['qid']='list:'+str(r['round']);a['submitted']={};a['list_used']=[]
  if not a.get('list_deck'):a['list_deck']=list(range(len(LISTS)));random.shuffle(a['list_deck'])
  item=LISTS[a['list_deck'].pop()];a['list_pool']=item;r['question']=[item['question'],''];r['question_meta']={'category':item['category'],'difficulty':'media','display':''};r['active']=[a['queue'][(r['round']-1)%2]];r['deadline']=G['now']()+r['answer_seconds'];a['list_bot_due']=G['now']()+random.uniform(2,5);return
 if r['game']=='championship' and len(r['players'])>=6:
  a=r['arc']
  if not a.get('groups'):
   players=a['alive'];a['groups']=[players[::2],players[1::2]];a['group_idx']=0;a['group_rounds']=0
  X['arc_new'](r)
  if a['stage']=='Grupos':
   r['active']=a['groups'][a['group_idx']][:];a['bot_due']={p:G['now']()+random.uniform(3,8) for p in r['active'] if r['players'][p].get('bot')}
  return
 if r['game']!='training':return X['arc_new'](r)
 # Reuse the arcade renderer and scoring, but select career/review pools separately.
 X['arc_new'](r)
 if r['training_type']=='career':r['question']=G['pick'](r,'career');r['career_visible']=len(r['question'][0])
 if r['training_type'] in ('reaction','anticipation'):r['training_word_start']=G['now']();r['training_frozen']=0

def arc_submit(r,p,answer=None):
 if r['game']=='lists':
  a=r['arc']
  if r['status']!='buzz' or p not in r['active']:raise ValueError('Não é sua vez.')
  pool=a['list_pool']['answers'];match=next((i for i,aliases in enumerate(pool) if answer is not None and G['norm'](str(answer)) in [G['norm'](x) for x in aliases]),None)
  opponent=next(x for x in a['queue'] if x!=p);st=stat(r,p)
  if match is None or match in a['list_used']:
   st['wrong' if answer is not None else 'passes']+=1;a['scores'][opponent]+=1;stat(r,opponent)['points']+=1;r['notice']=G['name'](r,opponent)+' venceu a lista!';r['status']='reveal';r['deadline']=G['now']()+r['reveal_seconds'];r['reveal']=' | '.join(x[0] for x in pool);return
  a['list_used'].append(match);st['correct']+=1
  if len(a['list_used'])==len(pool):
   a['scores'][p]+=1;st['points']+=1;r['status']='reveal';r['deadline']=G['now']()+r['reveal_seconds'];r['reveal']='Lista completa! '+ ' | '.join(x[0] for x in pool);return
  r['active']=[opponent];r['deadline']=G['now']()+r['answer_seconds'];a['list_bot_due']=G['now']()+random.uniform(2,6);return
 if r['status']!='buzz' or p not in r['active'] or p in r['arc']['submitted']:raise ValueError('Rodada indisponível.')
 st=stat(r,p);hit=answer is not None and G['correct_for_round'](r,str(answer));st['correct' if hit else 'passes' if answer is None else 'wrong']+=1
 if hit:st['points']+=1;st['streak']+=1;st['best']=max(st['best'],st['streak']);st['hard']+=int(r['question_meta']['difficulty'] in ('dificil','impossivel'))
 else:st['streak']=0
 return X['arc_submit'](r,p,answer)

def arc_advance(r):
 if r['game']=='lists':
  if max(r['arc']['scores'].values())>=r['target']:return ex.arc_end(r)
  return arc_new(r)
 if r['game']=='championship' and r['arc'].get('groups') and r['arc']['stage']=='Grupos':
  a=r['arc'];a['group_rounds']+=1
  if a['group_rounds']>=5:
   if a['group_idx']==0:a['group_idx']=1;a['group_rounds']=0
   else:
    seeds=[sorted(group,key=lambda p:a['scores'][p],reverse=True)[:2] for group in a['groups']];a['stage']='Semifinais';a['pairings']=[[seeds[0][0],seeds[1][1]],[seeds[1][0],seeds[0][1]]];a['winners']=[];a['pair_index']=0;a['baseline']=dict(a['scores'])
  return arc_new(r)
 if r['game']=='training' and r['round']>=10:return ex.arc_end(r)
 return X['arc_advance'](r)

def api(d):return X['api'](d)
