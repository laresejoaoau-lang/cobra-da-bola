"""V8 extensions; all actions are validated on the server."""
import os, random, time, hashlib, secrets, datetime, math, copy
import arena_db as db

ARCADE={'survival':'Sobrevivência','speed':'Contra o relógio','marathon':'Maratona de carreiras','king':'Rei da mesa','championship':'Campeonato','daily':'Desafio diário'}
PERSONAS=[('Apressado',1.25,.85,'recordes'),('Calculista',.78,1.10,'historia'),('Historiador',.92,1,'historia'),('Clubista',1,1,'brasileirao'),('Europeu',1,1,'europa'),('Scout',1.05,1,'transferencias'),('Professor',.95,1.08,'geral'),('Cobra',1.10,1.12,'geral'),('Capitão',.98,1,'selecoes')]
LEVELS=['muito_facil','facil','media','dificil','impossivel']
def day():return datetime.datetime.now(datetime.timezone.utc).date().isoformat()
def qid(kind,i):return f'{kind}:{i}'
def pid(r,p):return r['players'].get(p,{}).get('profile')
def install(g):
 # Functions reference the original module's shared globals; wrappers preserve V7.
 global G;G=g
 for key in ['create','join','start','reset_lobby','new_question','pick','solo_pick','public','tick','award','fail','reveal','advance','buzz','bot_tick','fill_bots','leave_room','visible_words','vote_pass','available','correct']:
  OLD[key]=g[key]
 for key in OLD:g[key]=globals().get(key,OLD[key])
 for key,payload in db.edits().items():
  try:apply_edit(key,payload)
  except (ValueError,KeyError,IndexError):pass
OLD={};G={}
def create(d):
 r=OLD['create'](d);r.update(game=d.get('game','classic'),ranked=bool(d.get('ranked',False)),adaptive=bool(d.get('adaptive',False)),public_room=bool(d.get('public_room',False)),replace_bots=bool(d.get('replace_bots',False)),sudden=bool(d.get('sudden',False)),handicap=max(0,min(3,int(d.get('handicap',0)))),read_seconds=max(1,min(10,float(d.get('read_seconds',4)))),word_seconds=max(.18,min(.9,float(d.get('word_seconds',.55)))),reveal_seconds=max(3,min(15,float(d.get('reveal_seconds',6)))),chat=[],blocked=[],finished_record=False,aid={'skip':3,'letters':1,'students':1,'choices':1},aid_text='',replay=None,contest=None,round_record=None,arc=None)
 if r['game'] not in ['classic',*ARCADE]:G['ROOMS'].pop(r['code'],None);raise ValueError('Modo inválido.')
 if r['game']!='classic':
  if r['game'] in ('survival','king','championship') and r['mode']=='solo':raise ValueError('Escolha amigos ou bots para este modo.')
  r['individual']=True;r['capacity']=1 if r['game'] in ('speed','daily') or r['mode']=='solo' else max(2,min(10,int(d.get('arcade_count',3))));r['size']=r['capacity'];r['ranked']=False
  r['arc_duration']=int(d.get('duration',120));r['arc_duration']=r['arc_duration'] if r['arc_duration'] in (60,120,180) else 120
 if r['mode']!='multi' or r['individual'] is False or r['size']!=2 or r['game']!='classic':r['ranked']=False
 return r
def join(r,d):
 if r.get('blocked') and G['norm'](str(d.get('name',''))) in r['blocked']:raise ValueError('Nome bloqueado nesta sala.')
 profile=db.profile(d.get('profile_token'))
 if profile and any(v.get('profile')==profile['id'] for v in r['players'].values()):raise ValueError('Perfil já está na sala.')
 p=OLD['join'](r,d)
 if profile:
  r['players'][p]['profile']=profile['id']
 return p
def reset_lobby(r,notice=''):
 OLD['reset_lobby'](r,notice);r.update(finished_record=False,aid={'skip':3,'letters':1,'students':1,'choices':1},aid_text='',replay=None,contest=None,round_record=None,arc=None)
def available(r,kind):
 if not r.get('adaptive'):return OLD['available'](r,kind)
 lvl=r['difficulty'] if kind=='quiz' else r['career_difficulty'];mapping=db.difficulty_map();return [i for i,q in enumerate(G['BANK'][kind]) if (kind!='quiz' or G['category_matches'](r,q)) and (lvl=='mista' or mapping.get(qid(kind,i),q['difficulty'])==lvl)] or OLD['available'](r,kind)
def pick(r,kind):
 if not r['decks'][kind]:
  candidates=available(r,kind);history=set().union(*(db.seen(v.get('profile')) for v in r['players'].values() if not v.get('bot')));fresh=[i for i in candidates if qid(kind,i) not in history];old=[i for i in candidates if i not in fresh];r['decks'][kind]=(G['mixed_deck'](old)+G['mixed_deck'](fresh)) if kind=='quiz' else random.sample(old,len(old))+random.sample(fresh,len(fresh))
 result=OLD['pick'](r,kind);r['qid']=qid(kind,r['last'][kind]);q=G['BANK'][kind][r['last'][kind]]
 if r.get('adaptive'):r['question_meta']['difficulty']=db.difficulty(r['qid'],q['difficulty'])
 return result
def solo_pick(r):
 try:result=OLD['solo_pick'](r)
 except ValueError:
  r['solo_seen']=[];result=OLD['solo_pick'](r)
 r['qid']=qid('quiz',r['solo_seen'][-1]);return result
def new_question(r):
 r.update(aid_text='',aid_options=[],replay=None,contest=None,round_record=None,last_guess='(tempo esgotado)')
 OLD['new_question'](r)
 if r['status']=='ready':r['deadline']=G['now']()+r['read_seconds']
 if r.get('handicap') and r['phase']=='final' and r['round']==1 and r['mode']=='bots':r['duel_score'][r['host']]=min(r['handicap'],r['target']-1)
def visible_words(r):
 if r['phase'] in ('arcade','done','lobby'):return 0
 if not r.get('question') or r['phase']=='career':return 0
 if r['status']=='buzz':return min(len(r['question'][0].split()),max(1,1+int((G['now']()-r['word_start'])/r['word_seconds'])))
 return OLD['visible_words'](r)
def buzz(r,p,seen=None):
 OLD['buzz'](r,p,seen);r['replay']={'player':p,'words':r.get('frozen_words',0),'excerpt':' '.join(r['question'][0].split()[:r['frozen_words']]) if r['phase']!='career' else ' | '.join(r['question'][0][:r['career_visible']]),'reaction':round(max(0,G['now']()-r['word_start']),2) if r['phase']!='career' else None}
def award(r,p,reason=None,result='correct'):
 if result=='correct':r['round_record']=(p,'correct')
 if r.get('sudden') and r['phase'] in ('final','semi','team'):
  if r['phase']=='team':scores=r['team_score'];i=0 if p in r['teams'][0] else 1;other=scores[1-i];mine=scores[i]
  else:mine=r['duel_score'][p];other=max(v for k,v in r['duel_score'].items() if k!=p)
  target=r['target'];r['target']=max(target,other+2) if mine+1>=target else target
  try:OLD['award'](r,p,reason,result)
  finally:r['target']=target
 else:OLD['award'](r,p,reason,result)
def fail(r,msg):
 p=r.get('holder');r['round_record']=(p,'wrong')
 if p and r.get('last_guess')!='(tempo esgotado)' and r['mode']=='multi' and r['phase'] in ('team','semi','final') and not r['players'][p].get('bot'):
  snap={k:copy.deepcopy(r[k]) for k in ['team_score','duel_score','tried','holder','pending','status']};OLD['fail'](r,msg);r['contest']={'player':p,'snapshot':snap,'votes':{},'requested':False,'resolved':False,'answer':r.get('last_guess','(tempo esgotado)')};return
 OLD['fail'](r,msg)
 if r['phase']=='career':record(r);r['round_record']=None

def reveal(r,notice,next_step=None,result='pass'):
 OLD['reveal'](r,notice,next_step,result);r['deadline']=G['now']()+r['reveal_seconds']
 if result=='pass':r['round_record']=(None,'pass')
def record(r):
 rec=r.get('round_record');r['round_record']=None
 if not rec or not r.get('qid'):return
 p,res=rec;
 for x in r['active']:
  if x!=p and pid(r,x):db.event(pid(r,x),r['qid'],r['question_meta'].get('category') or 'career','seen')
 people=[p] if p else [x for x in r['active'] if not r['players'].get(x,{}).get('bot')]
 for x in people:
  if not x or r['players'].get(x,{}).get('bot'):continue
  db.event(pid(r,x),r['qid'],r['question_meta'].get('category') or 'career',res,(r.get('replay') or {}).get('reaction') if p else None)
def finish(r):
 if r.get('finished_record'):return
 r['finished_record']=True;champ=r.get('champion');players=[p for p,v in r['players'].items() if not v.get('bot')];ranked=r.get('ranked') and len(players)==2 and all(pid(r,p) for p in players)
 ratings={p:db.stats(pid(r,p))['elo'] for p in players} if ranked else {}
 if r['mode']=='multi' and r['game']=='classic' and r['individual'] and r['size']==2 and len(players)==2 and champ in players:
  db.rivalry_record(pid(r,players[0]),pid(r,players[1]),pid(r,champ))
 for p in players:
  win=p==champ and (r['mode']!='solo' or (r['solo_correct']==15 if r['game']=='classic' else r['arc']['scores'][p]>=10 if r['game']=='daily' else r['arc']['scores'][p]>=r['target']))
  delta=0
  if ranked:
   other=next(x for x in players if x!=p);a=ratings[p];b=ratings[other];delta=round(32*(int(win)-1/(1+10**((b-a)/400))))
  db.finish(pid(r,p),r.get('game') if r.get('game')!='classic' else r['mode'],win,r.get('solo_prize',0),delta,ranked=ranked)
def advance(r):
 record(r);OLD['advance'](r)
 if r['phase']=='done':finish(r)
def tick(r):
 if r['phase']=='arcade':arc_tick(r);return
 if r['phase']=='done':finish(r);return
 if r['status']=='ready' and r['deadline'] and G['now']()>=r['deadline']:
  r['status']='buzz';r['word_start']=G['now']();r['deadline']=G['now']()+max(r['buzz_seconds'],len(r['question'][0].split())*r['word_seconds']+5);r['notice']='VALENDO!';return
 OLD['tick'](r)
def correct(s,answers):
 if OLD['correct'](s,answers):return True
 # Unambiguous initials/abbreviations only if the bank explicitly supports them; avoid surname guesses on club questions.
 a=G['norm'](s);return bool(a) and len(a)>=3 and any(a==G['norm'](b).replace(' ','') for b in answers)
def fill_bots(r):
 OLD['fill_bots'](r)
 for i,(p,v) in enumerate((x for x in r['players'].items() if x[1].get('bot'))):
  v['persona']=PERSONAS[i%len(PERSONAS)][0];v['name']='Bot '+v['persona']
def bot_tick(r):
 if r['phase']=='arcade':return
 if not any(v.get('bot') for v in r['players'].values()):return
 # Existing bot engine remains authoritative; personalize its scheduling and skill when planning.
 oldmode=r['mode'];oldlevel=r['bot_level'];r['mode']='bots'
 if r.get('adaptive') and r['mode']=='bots' and r['round']>=5 and r['round']%5==0 and not r.get('bot_plan'):
  pts=r['duel_score'].get(r['host'],0);opp=max([v for p,v in r['duel_score'].items() if p!=r['host']] or [0]);oldlevel='facil' if opp-pts>=3 else 'dificil' if pts-opp>=3 else oldlevel
 r['bot_level']=oldlevel
 try:
  before=r.get('bot_plan');holder=r.get('holder');persona=r['players'].get(holder,{}).get('persona');info=next((x for x in PERSONAS if x[0]==persona),None)
  if info and r['status']=='answer':
   cat=r['question_meta'].get('category');modifier=info[2]*(1.12 if info[3]==cat else 1);orig=G['BOT_LEVELS'][oldlevel];G['BOT_LEVELS'][oldlevel]=orig*modifier
  else:orig=None
  try:OLD['bot_tick'](r)
  finally:
   if orig is not None:G['BOT_LEVELS'][oldlevel]=orig
  plan=r.get('bot_plan')
  if plan and plan is not before:
   t=G['now']();actions=[]
   for due,p,a in plan['actions']:
    info=next((x for x in PERSONAS if x[0]==r['players'][p].get('persona')),None);actions.append((t+max(.4,(due-t)/(info[1] if info else 1)),p,a))
   plan['actions']=sorted(actions)
 finally:r['mode']=oldmode;r['bot_level']=oldlevel
def leave_room(r,p,reason='saiu da sala'):
 if p in r['players'] and r.get('replace_bots') and r['mode']=='multi' and r['phase'] not in ('lobby','done','arcade') and any(x!=p and not v.get('bot') for x,v in r['players'].items()) and G['competing'](r,p):
  # Replace identity in every live tournament structure; old secret is revoked.
  v=r['players'].pop(p);new=secrets.token_urlsafe(18);r['players'][new]={'name':'Bot substituto '+v['name'],'id':secrets.token_hex(5),'bot':True,'persona':'Professor','last_seen':G['now']()};r['former_players'][p]=v
  def replace(x):
   if isinstance(x,str):return new if x==p else x
   if isinstance(x,list):return [replace(a) for a in x]
   if isinstance(x,dict):return {replace(k):replace(a) for k,a in x.items()}
   return x
  for k in ['teams','active','tried','holder','qualified','winners','bracket','finalists','duel_score','passed']:r[k]=replace(r[k])
  if r['host']==p:r['host']=next(x for x,v in r['players'].items() if not v.get('bot'))
  r['bot_plan']=None;r['contest']=None;r['notice']=v['name']+' saiu; bot substituto entrou.';print(r['notice'],flush=True);return
 if r['phase']=='arcade' and p in r['players']:
  if r['arc']:r['arc']['alive']=[x for x in r['arc']['alive'] if x!=p]
  OLD['leave_room'](r,p,reason)
  if r['code'] in G['ROOMS'] and r['phase']=='arcade':reset_lobby(r,'Participante saiu; reinicie a partida.')
  return
 OLD['leave_room'](r,p,reason)
def start(r):
 if r['game']=='classic':return OLD['start'](r)
 if len(r['players'])!=r['capacity']:raise ValueError('Aguarde todos os jogadores.')
 r['phase']='arcade';players=list(r['players']);random.shuffle(players);t=G['now']();r['arc']={'alive':players,'scores':{p:0 for p in players},'lives':{p:3 for p in players},'submitted':{},'start':t,'end':t+r['arc_duration'] if r['game']=='speed' else 0,'queue':players[:],'stage':'Grupos' if r['game']=='championship' else '', 'pairings':[], 'pair_index':0,'winners':[], 'seen':[], 'day':day(),'bot_due':{},'answer':'','turns':0}
 if r['game']=='daily':
  ids=list(range(len(G['BANK']['quiz'])));random.Random('cobra-'+day()).shuffle(ids);r['arc']['daily_ids']=ids[:10]
 arc_new(r)
def arc_new(r):
 a=r['arc'];game=r['game'];r['round']+=1;a['submitted']={};a['answer']='';r['reveal']=None;r['notice']='Valendo!';r['status']='buzz';r['holder']=None;r['tried']=[];r['passed']=[];r['replay']=None;r['result_kind']=None
 if game=='daily':
  i=a['daily_ids'][r['round']-1];q=G['BANK']['quiz'][i];r['qid']=qid('quiz',i);r['question_meta']={'difficulty':q['difficulty'],'category':q['category'],'display':q.get('display',q['answers'][0])};r['question']=[q['question'],*q['answers']]
 else:r['question']=pick(r,'career' if game=='marathon' else 'quiz')
 r['career_visible']=1;r['active']=a['queue'][:2] if game=='king' else a['pairings'][a['pair_index']][:] if game=='championship' and a['stage']!='Grupos' else a['alive'][:]
 r['deadline']=G['now']()+r['buzz_seconds'];a['bot_due']={p:G['now']()+random.uniform(3,8)/G['BOT_LEVELS'][r['bot_level']] for p in r['active'] if r['players'][p].get('bot')}
def arc_end(r,p=None):
 a=r['arc'];r['champion']=p or max(a['scores'],key=a['scores'].get);r['phase']='done';r['status']='done';r['deadline']=0;r['notice']='Desafio encerrado.'
 if r['game']=='daily':db.daily_save(a['day'],pid(r,r['host']),a['scores'][r['host']],round(G['now']()-a['start'],2))
 finish(r)
def arc_submit(r,p,answer=None):
 a=r['arc'];game=r['game']
 if r['status']!='buzz' or p not in r['active'] or p in a['submitted']:raise ValueError('Você já respondeu ou não está nesta rodada.')
 hit=G['correct_for_round'](r,str(answer)) if answer is not None else False;a['submitted'][p]='correct' if hit else 'pass' if answer is None else 'wrong'
 if not r['players'][p].get('bot'):db.event(pid(r,p),r['qid'],r['question_meta'].get('category') or 'career',a['submitted'][p],G['now']()-(r['deadline']-r['buzz_seconds']))
 if hit:a['scores'][p]+=1
 elif game=='survival':a['lives'][p]-=1
 if game=='marathon' and hit:arc_reveal(r);return
 if game=='marathon' and r['career_visible']<len(r['question'][0]):
  if answer is not None and not hit and any(a['submitted'].get(x)!='wrong' for x in r['active']):
   r['career_visible']+=1;a['submitted']={x:v for x,v in a['submitted'].items() if v=='wrong'};r['deadline']=G['now']()+r['buzz_seconds'];a['bot_due']={x:G['now']()+random.uniform(2,5) for x in r['active'] if r['players'][x].get('bot') and x not in a['submitted']};return
  # A pass votes for another clue; wrong answers stay locked until next career.
  eligible=[x for x in r['active'] if a['submitted'].get(x)!='wrong']
  if eligible and all(a['submitted'].get(x)=='pass' for x in eligible):
   r['career_visible']+=1;a['submitted']={x:v for x,v in a['submitted'].items() if v=='wrong'};r['deadline']=G['now']()+r['buzz_seconds'];a['bot_due']={x:G['now']()+random.uniform(2,5) for x in eligible if r['players'][x].get('bot')};return
 if all(x in a['submitted'] for x in r['active']):arc_reveal(r)
def arc_reveal(r):
 a=r['arc'];game=r['game'];r['status']='reveal';r['reveal']=r['question_meta']['display'];r['deadline']=G['now']()+min(r['reveal_seconds'],2 if game=='speed' else 5);r['notice']='Resposta revelada.'
 if game=='survival':a['alive']=[p for p in a['alive'] if a['lives'][p]>0]
 if game=='king':
  hits=[p for p in r['active'] if a['submitted'].get(p)=='correct'];winner=hits[0] if len(hits)==1 else None
  if winner:
   loser=next(x for x in r['active'] if x!=winner);a['queue']=[winner]+[x for x in a['queue'] if x not in (winner,loser)]+[loser]
def arc_advance(r):
 a=r['arc'];game=r['game']
 if game=='survival' and len(a['alive'])<=1:arc_end(r,a['alive'][0] if a['alive'] else None);return
 if game=='speed' and G['now']()>=a['end'] or game=='daily' and r['round']>=10 or game in ('marathon','king') and max(a['scores'].values())>=r['target']:arc_end(r);return
 if game=='championship':
  if a['stage']=='Grupos' and r['round']>=5:
   seeds=sorted(a['alive'],key=lambda p:a['scores'][p],reverse=True)[:4];a['stage']='Semifinais' if len(seeds)>=3 else 'Final';a['pairings']=([ [seeds[0],seeds[3]],[seeds[1],seeds[2]]] if len(seeds)==4 else [[seeds[1],seeds[2]]] if len(seeds)==3 else [seeds]);a['winners']=[seeds[0]] if len(seeds)==3 else [];a['pair_index']=0;a['baseline']=dict(a['scores'])
  elif a['stage']!='Grupos':
   active=r['active'];scores={p:a['scores'][p]-a['baseline'][p] for p in active};winner=max(scores,key=scores.get)
   if scores[winner]>=r['target'] and len(set(scores.values()))>1:
    if a['stage']=='Final':arc_end(r,winner);return
    a['winners'].append(winner);a['pair_index']+=1
    if a['pair_index']>=len(a['pairings']):a['stage']='Final';a['pairings']=[a['winners'][:2]];a['pair_index']=0;a['baseline']=dict(a['scores'])
 arc_new(r)
def arc_tick(r):
 a=r['arc'];t=G['now']()
 if r['game']=='speed' and t>=a['end']:arc_end(r);return
 if r['status']=='reveal':
  if t>=r['deadline']:arc_advance(r)
  return
 for p,due in list(a['bot_due'].items()):
  if r['status']!='buzz':return
  if due<=t and p not in a['submitted']:
   a['bot_due'].pop(p,None);chance={'muito_facil':.9,'facil':.78,'media':.57,'dificil':.35,'impossivel':.12}[r['question_meta']['difficulty']]*G['BOT_LEVELS'][r['bot_level']];arc_submit(r,p,r['question'][1] if random.random()<chance else None)
 if r['status']=='buzz' and t>=r['deadline']:
  for p in r['active']:
   if r['status']!='buzz':break
   if p not in a['submitted']:arc_submit(r,p,None)
  if r['status']=='buzz' and r['deadline']<=t:arc_reveal(r)
def public(r,p):
 if r['phase']=='arcade':
  # V7's public serializer cannot handle a career list in a non-career phase.
  q=r['question'];r['question']=None
  try:s=OLD['public'](r,p)
  finally:r['question']=q
  s['question']=q[0][:r['career_visible']] if r['game']=='marathon' else q[0];s['question_difficulty']=r['question_meta']['difficulty'];s['question_category']=G['CATEGORIES'].get(r['question_meta']['category']);s['arcade']={k:r['arc'][k] for k in ['scores','lives','alive','submitted','stage','end']};s['arcade']['submitted']={x:(v if x==p or r['status']=='reveal' else 'responded') for x,v in s['arcade']['submitted'].items()}
 else:s=OLD['public'](r,p)
 contest=r.get('contest');s.update(game=r['game'],ranked=r['ranked'],chat=r['chat'][-25:],aid=r['aid'],aid_text=r['aid_text'],aid_options=r.get('aid_options',[]),replay=r['replay'],contest={k:contest[k] for k in ['player','votes','requested','resolved','answer']} if contest and r['status']=='reveal' else None,read_seconds=r['read_seconds'],reveal_seconds=r['reveal_seconds'],word_seconds=r['word_seconds'],word_start=r['word_start'],question_id=r.get('qid') if r['status']=='reveal' else None)
 if r['phase']=='done' and r.get('arc'):s['arcade']={'scores':r['arc']['scores'],'lives':r['arc']['lives']}
 if r.get('qid','').startswith('quiz:') and r.get('question') and r['status']!='ready' and (r['phase']=='arcade' or r['status']=='reveal' or visible_words(r)==len(r['question'][0].split())):
  s['visual']=G['BANK']['quiz'][int(r['qid'].split(':')[1])].get('visual')
 return s

def action(r,p,d):
 act=d.get('action');player=r['players'][p]
 if act=='chat':
  text=str(d.get('text','')).strip()[:160]
  if not text or G['now']()-player.get('last_chat',0)<1:raise ValueError('Aguarde antes de enviar outra mensagem.')
  player['last_chat']=G['now']();r['chat'].append({'name':player['name'],'text':text});r['chat']=r['chat'][-40:];return True
 if act=='kick':
  if p!=r['host'] or r['phase']!='lobby':raise ValueError('Somente o anfitrião no lobby.')
  target=next((k for k,v in r['players'].items() if v.get('id')==d.get('player')),None)
  if not target or target==p:raise ValueError('Jogador inválido.')
  if d.get('block'):r['blocked'].append(G['norm'](r['players'][target]['name']))
  leave_room(r,target,'foi removido pelo anfitrião');return True
 if act=='report':
  if r['status']!='reveal' or d.get('round')!=r['round']:raise ValueError('Denuncie durante o resultado.')
  if player.get('last_report')==r['round']:raise ValueError('Já denunciou esta rodada.')
  player['last_report']=r['round'];db.report(r['qid'],r['question'][0],r['question_meta']['display'],d.get('reason','Revisar'));return True
 if act in ('contest','contest_vote'):
  c=r.get('contest')
  if not c or c['resolved'] or r['status']!='reveal' or d.get('round')!=r['round']:raise ValueError('Contestação indisponível.')
  if act=='contest':
   if c['player']!=p or c['requested']:raise ValueError('Apenas quem respondeu pode contestar.')
   c['requested']=True;r['deadline']=G['now']()+20;r['notice']='Resposta contestada. Os demais humanos votam.'
  else:
   voters=[x for x,v in r['players'].items() if x!=c['player'] and not v.get('bot')]
   if not c['requested'] or p not in voters or p in c['votes']:raise ValueError('Voto indisponível.')
   c['votes'][p]=bool(d.get('accept'))
   if len(c['votes'])==len(voters):
    c['resolved']=True
    if all(c['votes'].values()):
     r.update(c['snapshot']);award(r,c['player'],'Contestação aceita por unanimidade. Ponto corrigido!');r['contest']=c
    else:r['notice']='Contestação rejeitada.';r['deadline']=G['now']()+3
  return True
 if act=='aid_choose':
  if r['phase']!='solo' or p!=r['host'] or r['status']!='buzz' or d.get('round')!=r['round'] or d.get('choice') not in r.get('aid_options',[]):raise ValueError('Alternativa indisponível.')
  buzz(r,p);r['last_guess']=d['choice'];award(r,p) if G['correct'](d['choice'],r['question'][1:]) else fail(r,'Resposta errada.');return True
 if act=='aid':
  kind=d.get('kind')
  if r['phase']!='solo' or p!=r['host'] or r['status']!='buzz' or kind not in r['aid'] or r['aid'][kind]<=0:raise ValueError('Ajuda indisponível.')
  r['aid'][kind]-=1;a=r['question_meta']['display'];pool=list({q.get('display',q['answers'][0]) for q in G['BANK']['quiz'] if q['category']==r['question_meta']['category'] and q.get('display',q['answers'][0])!=a});random.shuffle(pool)
  if kind=='skip':new_question(r)
  elif kind=='letters':r['aid_text']='Cartas: '+ ' '.join(w[:max(1,len(w)//3)]+'_'*(len(w)-max(1,len(w)//3)) for w in a.split())
  elif kind=='choices':opts=[a]+pool[:3];random.shuffle(opts);r['aid_options']=opts;r['aid_text']='Placas: escolha uma alternativa.'
  else:
   opts=[a if random.random()<.7 or not pool else random.choice(pool) for _ in range(3)];r['aid_text']='Universitários: '+' | '.join(opts)
  return True
 if r['phase']=='arcade' and act in ('arc_answer','pass'):
  if d.get('round')!=r['round']:raise ValueError('Rodada mudou.')
  answer=str(d.get('answer','')).strip()[:150] if act=='arc_answer' else None
  if act=='arc_answer' and not answer:raise ValueError('Digite uma resposta.')
  arc_submit(r,p,answer);return True
 return False

def apply_edit(key,payload):
 kind,i=key.split(':');i=int(i)
 if kind not in ('quiz','career'):raise ValueError('Tipo inválido.')
 if not isinstance(payload,dict) or payload.get('difficulty') not in LEVELS or not isinstance(payload.get('answers'),list) or not payload['answers'] or not all(isinstance(x,str) and x.strip() for x in payload['answers']):raise ValueError('Dados inválidos.')
 if kind=='quiz' and (payload.get('category') not in G['BANK']['categories'] or not isinstance(payload.get('question'),str) or not payload['question'].strip()):raise ValueError('Pergunta/categoria inválida.')
 if kind=='career' and (not isinstance(payload.get('clues'),list) or not payload['clues'] or not all(isinstance(x,str) and x.strip() for x in payload['clues'])):raise ValueError('Carreira inválida.')
 if i==len(G['BANK'][kind]):G['BANK'][kind].append(payload)
 elif 0<=i<len(G['BANK'][kind]):G['BANK'][kind][i]=payload
 else:raise ValueError('ID inválido.')
def admin_ok(token):return bool(os.getenv('COBRA_ADMIN_KEY')) and isinstance(token,str) and secrets.compare_digest(token,os.getenv('COBRA_ADMIN_KEY'))
def api(d):
 act=d.get('action');p=db.profile(d.get('profile_token'))
 if act=='profile_create':return {'token':db.register(d.get('name',''))}
 if act=='profile':return {'profile':db.stats(p['id']) if p else None,'ranking':db.ranking(),'season':db.season(),'seasonal':db.seasonal_ranking(),'daily':db.daily_rank(day())}
 if act=='rooms':return {'rooms':[{'code':r['code'],'name':G['name'](r,r['host']),'game':r['game'],'count':len(r['players']),'capacity':r['capacity']} for r in G['ROOMS'].values() if r['public_room'] and r['phase']=='lobby' and r['host'] and len(r['players'])<r['capacity']]}
 if act.startswith('admin_'):
  if not admin_ok(d.get('admin_key')):raise ValueError('Chave administrativa inválida ou não configurada.')
  if act=='admin_list':return {'reports':db.reports(),'counts':{k:len(G['BANK'][k]) for k in ('quiz','career')}}
  if act=='admin_get':
   kind,i=str(d['qid']).split(':');i=int(i)
   if kind not in ('quiz','career') or not 0<=i<len(G['BANK'][kind]):raise ValueError('ID inválido.')
   return {'item':G['BANK'][kind][i]}
  if act=='admin_save':
   key=str(d['qid']);payload=d['item'];apply_edit(key,payload);db.edit(key,payload);return {'saved':True}
 return None
