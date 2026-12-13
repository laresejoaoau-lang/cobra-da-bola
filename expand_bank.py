#!/usr/bin/env python3
"""Build a larger Cobra database from public structured football records.
No network is used by the running game. Download/import is a separate build step.
The existing array indices are preserved, because the V10 stores statistics by index.
All targets are checked before writing. A failed import never writes a partial bank.
Python standard library only. Local source files may be supplied with --data-dir.
"""
import argparse, collections as C, csv, gzip, io, itertools, json, math, os, random, re, shutil, tempfile, unicodedata, urllib.request
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
TM = 'https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data/'
TM_DOC = 'https://github.com/dcaribou/transfermarkt-datasets'
WC = 'https://raw.githubusercontent.com/jfjelstul/worldcup/master/data-csv/'
WC_DOC = 'https://github.com/jfjelstul/worldcup/blob/master/data-csv/'
LEVELS = ['muito_facil', 'facil', 'media', 'dificil', 'impossivel']
QUIZ_TARGET = dict(zip(LEVELS, [1250,1250,4500,2000,1000]))
CAREER_TARGET = dict(zip(LEVELS, [125,125,450,200,100]))
CUTOFF = '2024-12-31'
COUNTRIES = dict(x.split('|') for x in '''Brazil|Brasil;Argentina|Argentina;Uruguay|Uruguai;Paraguay|Paraguai;Chile|Chile;Colombia|Colômbia;Peru|Peru;Ecuador|Equador;Bolivia|Bolívia;Venezuela|Venezuela;Germany|Alemanha;West Germany|Alemanha Ocidental;East Germany|Alemanha Oriental;France|França;Spain|Espanha;Italy|Itália;England|Inglaterra;Netherlands|Países Baixos;Portugal|Portugal;Belgium|Bélgica;Switzerland|Suíça;Austria|Áustria;Croatia|Croácia;Serbia|Sérvia;Serbia and Montenegro|Sérvia e Montenegro;Yugoslavia|Iugoslávia;Slovenia|Eslovênia;Slovakia|Eslováquia;Czech Republic|República Tcheca;Czechia|República Tcheca;Czechoslovakia|Tchecoslováquia;Poland|Polônia;Hungary|Hungria;Romania|Romênia;Bulgaria|Bulgária;Russia|Rússia;Soviet Union|União Soviética;Ukraine|Ucrânia;Denmark|Dinamarca;Sweden|Suécia;Norway|Noruega;Finland|Finlândia;Iceland|Islândia;Ireland|Irlanda;Republic of Ireland|Irlanda;Northern Ireland|Irlanda do Norte;Scotland|Escócia;Wales|País de Gales;Greece|Grécia;Turkey|Turquia;Türkiye|Turquia;United States|Estados Unidos;United States of America|Estados Unidos;USA|Estados Unidos;Canada|Canadá;Mexico|México;Costa Rica|Costa Rica;Honduras|Honduras;Panama|Panamá;Jamaica|Jamaica;Trinidad and Tobago|Trinidad e Tobago;El Salvador|El Salvador;Haiti|Haiti;Cuba|Cuba;Australia|Austrália;New Zealand|Nova Zelândia;Japan|Japão;South Korea|Coreia do Sul;Korea Republic|Coreia do Sul;North Korea|Coreia do Norte;Korea DPR|Coreia do Norte;China|China;China PR|China;Iran|Irã;IR Iran|Irã;Iraq|Iraque;Saudi Arabia|Arábia Saudita;Qatar|Catar;United Arab Emirates|Emirados Árabes Unidos;Kuwait|Kuwait;Israel|Israel;Indonesia|Indonésia;Dutch East Indies|Índias Orientais Holandesas;Morocco|Marrocos;Tunisia|Tunísia;Algeria|Argélia;Egypt|Egito;Nigeria|Nigéria;Ghana|Gana;Cameroon|Camarões;Senegal|Senegal;Ivory Coast|Costa do Marfim;Côte d'Ivoire|Costa do Marfim;South Africa|África do Sul;Angola|Angola;Togo|Togo;Zaire|Zaire;DR Congo|República Democrática do Congo;Cape Verde|Cabo Verde;Bosnia and Herzegovina|Bósnia e Herzegovina;Albania|Albânia;Montenegro|Montenegro;North Macedonia|Macedônia do Norte;Georgia|Geórgia;Armenia|Armênia;Azerbaijan|Azerbaijão;Belarus|Belarus;Lithuania|Lituânia;Latvia|Letônia;Estonia|Estônia;Luxembourg|Luxemburgo;Malta|Malta;Cyprus|Chipre;Kosovo|Kosovo;Belgian Congo|Congo Belga;Mozambique|Moçambique;Guinea|Guiné;Guinea-Bissau|Guiné-Bissau;Mali|Mali;Burkina Faso|Burkina Faso;Gabon|Gabão;Congo|Congo;Benin|Benin;Kenya|Quênia;Uganda|Uganda;Zambia|Zâmbia;Zimbabwe|Zimbábue;Equatorial Guinea|Guiné Equatorial;Sierra Leone|Serra Leoa;Liberia|Libéria;Gambia|Gâmbia;Madagascar|Madagascar;Mauritania|Mauritânia;Libya|Líbia;Sudan|Sudão;Ethiopia|Etiópia;Tanzania|Tanzânia;Burundi|Burundi;Rwanda|Ruanda;Somalia|Somália;Namibia|Namíbia;Botswana|Botsuana;Lesotho|Lesoto;Eswatini|Essuatíni;Malawi|Maláui;Mauritius|Maurício;Seychelles|Seicheles;Comoros|Comores;Djibouti|Djibuti;Chad|Chade;Niger|Níger;Central African Republic|República Centro-Africana;Eritrea|Eritreia;South Sudan|Sudão do Sul;Syria|Síria;Jordan|Jordânia;Lebanon|Líbano;Palestine|Palestina;Oman|Omã;Bahrain|Bahrein;Yemen|Iêmen;Afghanistan|Afeganistão;Pakistan|Paquistão;India|Índia;Bangladesh|Bangladesh;Sri Lanka|Sri Lanka;Nepal|Nepal;Bhutan|Butão;Maldives|Maldivas;Uzbekistan|Uzbequistão;Kazakhstan|Cazaquistão;Kyrgyzstan|Quirguistão;Tajikistan|Tajiquistão;Turkmenistan|Turcomenistão;Mongolia|Mongólia;Thailand|Tailândia;Vietnam|Vietnã;Malaysia|Malásia;Singapore|Singapura;Philippines|Filipinas;Myanmar|Mianmar;Cambodia|Camboja;Laos|Laos;Brunei|Brunei;Timor-Leste|Timor-Leste;Hong Kong|Hong Kong;Macau|Macau;Chinese Taipei|Taiwan;Taiwan|Taiwan;Dominican Republic|República Dominicana;Puerto Rico|Porto Rico;Guatemala|Guatemala;Nicaragua|Nicarágua;Belize|Belize;Suriname|Suriname;Guyana|Guiana;French Guiana|Guiana Francesa;Aruba|Aruba;Curaçao|Curaçao;Bermuda|Bermudas;Bahamas|Bahamas;Barbados|Barbados;Grenada|Granada;Dominica|Dominica;Saint Lucia|Santa Lúcia;Saint Kitts and Nevis|São Cristóvão e Névis;Antigua and Barbuda|Antígua e Barbuda;Saint Vincent and the Grenadines|São Vicente e Granadinas;Fiji|Fiji;Solomon Islands|Ilhas Salomão;Vanuatu|Vanuatu;Papua New Guinea|Papua-Nova Guiné;Tahiti|Taiti;New Caledonia|Nova Caledônia;Samoa|Samoa;Tonga|Tonga;American Samoa|Samoa Americana;Cook Islands|Ilhas Cook;Andorra|Andorra;San Marino|San Marino;Liechtenstein|Liechtenstein;Faroe Islands|Ilhas Faroé;Gibraltar|Gibraltar'''.split(';'))
ALIASES = {'Países Baixos':['Holanda','Netherlands'],'Estados Unidos':['EUA','USA'],'Alemanha Ocidental':['RFA','West Germany','Alemanha'],'República Tcheca':['Chéquia','Czech Republic'],'Coreia do Sul':['Coreia','South Korea'],'União Soviética':['URSS','USSR'],'Inglaterra':['England'],'Brasil':['Brazil'],'Costa do Marfim':['Ivory Coast'],'Catar':['Qatar'],'Irã':['Iran'],'Emirados Árabes Unidos':['EAU','UAE'],'Tchecoslováquia':['Czechoslovakia'],'Iugoslávia':['Yugoslavia'],'Bayern de Munique':['Bayern','Bayern Munich'],'Inter de Milão':['Inter Milan','Internazionale'],'Milan':['AC Milan'],'Manchester United':['Man United','Man Utd'],'Manchester City':['Man City'],'Tottenham':['Tottenham Hotspur','Spurs'],'Paris Saint-Germain':['PSG','Paris SG'],'Borussia Dortmund':['Dortmund','BVB'],'Atlético de Madrid':['Atletico Madrid','Atlético Madrid'],'Sporting CP':['Sporting Lisboa','Sporting'],'Porto':['FC Porto'],'Palmeiras':['SE Palmeiras'],'Flamengo':['CR Flamengo'],'Corinthians':['SC Corinthians'],'Vasco da Gama':['Vasco'],'São Paulo':['São Paulo FC','SPFC']}
FAMOUS = set('Brasil|Argentina|Alemanha|Alemanha Ocidental|França|Espanha|Itália|Inglaterra|Países Baixos|Portugal|Uruguai|Real Madrid|Barcelona|Manchester United|Manchester City|Liverpool|Arsenal|Chelsea|Tottenham|Bayern de Munique|Borussia Dortmund|Milan|Inter de Milão|Juventus|Paris Saint-Germain|Atlético de Madrid|Benfica|Porto|Ajax|Flamengo|Palmeiras|Corinthians|Santos|São Paulo|Grêmio|Internacional|Vasco da Gama|Botafogo|Fluminense|Boca Juniors|River Plate'.split('|'))
CLUB_MAP = {'Bayern Munich':'Bayern de Munique','Bayern München':'Bayern de Munique','Inter Milan':'Inter de Milão','FC Internazionale Milano':'Inter de Milão','AC Milan':'Milan','FC Barcelona':'Barcelona','Manchester United FC':'Manchester United','Manchester City FC':'Manchester City','Tottenham Hotspur':'Tottenham','FC Porto':'Porto','SL Benfica':'Benfica','Paris SG':'Paris Saint-Germain','Paris Saint-Germain FC':'Paris Saint-Germain','Real Madrid CF':'Real Madrid','Atlético Madrid':'Atlético de Madrid','Atl. Madrid':'Atlético de Madrid','Ajax Amsterdam':'Ajax','CR Flamengo':'Flamengo','SE Palmeiras':'Palmeiras','SC Corinthians Paulista':'Corinthians','São Paulo Futebol Clube':'São Paulo','Grêmio FBPA':'Grêmio','CA River Plate':'River Plate','CA Boca Juniors':'Boca Juniors','Sport Club Internacional':'Internacional','Santos FC':'Santos','Fluminense FC':'Fluminense','Botafogo FR':'Botafogo','Cruzeiro Esporte Clube':'Cruzeiro','Vasco da Gama':'Vasco da Gama','FC Liverpool':'Liverpool','Liverpool FC':'Liverpool','Arsenal FC':'Arsenal','Chelsea FC':'Chelsea'}

def norm(s):
    return ' '.join(re.sub(r'[^a-z0-9 ]',' ',unicodedata.normalize('NFKD',str(s).lower()).encode('ascii','ignore').decode()).split())

def unique(xs):
    seen=set(); out=[]
    for x in xs:
        x=str(x).strip(); k=norm(x)
        if k and k not in seen: seen.add(k); out.append(x)
    return out

def valid(s):
    return bool(s and str(s).strip().lower() not in {'na','nan','none','null','not applicable','unknown','-','?','n/a'})

def num(s,default=0):
    try:
        n=float(s);return n if math.isfinite(n) else default
    except (TypeError,ValueError): return default

def pt(s): return COUNTRIES.get(s,s)
def club(s): return CLUB_MAP.get(s,s)
def aliases(s,raw=None): return unique([s]+([raw] if raw and valid(raw) else [])+ALIASES.get(s,[]))
def nice_date(s):
    try: y,m,d=s[:10].split('-');return f'{d}/{m}/{y}'
    except ValueError:return str(s)
def wc_year(r):
    if 'Men' not in r.get('tournament_name',''):return None
    try:return int(r['tournament_name'][:4])
    except (KeyError,ValueError):return None

def career_club(s):
    if not valid(s): return False
    return not re.search(r'\b(U\s?\d{1,2}|Under\s?\d{1,2}|Youth|Jugend|Academy|Primavera|Retired|Without Club|Without a club|Unknown|Free agent|Career break|Unattached|Reserves)\b',s,re.I)

class Reader:
    def __init__(self,directory,cache):self.directory=Path(directory) if directory else None;self.cache=Path(cache)
    def rows(self,provider,name):
        prefix=provider+'_'; compressed=provider=='tm'; fname=name+'.csv'+('.gz' if compressed else '')
        p=None
        if self.directory:
            for path in (self.directory/(prefix+name+'.csv'),self.directory/(prefix+name+'.csv.gz'),self.directory/provider/(name+'.csv'),self.directory/provider/(name+'.csv.gz'),self.directory/fname if provider in ('tm','br','lib') else self.directory/('wc_'+fname)):
                if path.is_file():p=path;break
        if p is None:
            p=self.cache/(prefix+fname)
            if not p.exists():
                url=(TM if compressed else WC)+fname
                if provider=='br':url='https://raw.githubusercontent.com/adaoduque/Brasileirao_Dataset/master/campeonato-brasileiro-full.csv'
                if provider=='lib':url='https://raw.githubusercontent.com/ricardo-mattoss/Brazilian-Soccer-Data/master/Data/Libertadores_Matches.csv'
                urls=[url]+(['https://datahub.io/football/worldcup/_r/-/'+fname] if provider=='wc' else [])
                for i,url in enumerate(urls):
                    print('Baixando',url,flush=True)
                    try:
                        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'CobraDaBola/10.1 (data import)'}),timeout=75) as resp, open(p.with_suffix(p.suffix+'.part'),'wb') as out:
                            shutil.copyfileobj(resp,out)
                        p.with_suffix(p.suffix+'.part').replace(p);break
                    except OSError:
                        if i==len(urls)-1:raise
        opener=gzip.open if p.suffix=='.gz' else open
        with opener(p,'rt',encoding='utf-8-sig',newline='') as f:
            reader=csv.DictReader(f)
            if not reader.fieldnames or len(reader.fieldnames)<2: raise ValueError('CSV inválido: '+str(p))
            yield from reader

def player_aliases(name,first='',last='',extra=()):
    return unique([name, ' '.join(x for x in (first,last) if valid(x)),*extra])

def new_q(cat,q,ans,source,record,explanation,ease,kind,reference_date):
    ans=unique(ans)
    if not ans or not q: return None
    return dict(category=cat,question=q,answers=ans,display=ans[0],source=source,source_record=str(record),explanation=explanation,verification='derivada de registro estruturado; sem auditoria humana individual',reference_date=str(reference_date),kind=kind,_ease=ease)

def rank_quota(base,selected,quota):
    """Preserve existing difficulty labels; fill exact remaining quotas by editorial ease ordering."""
    counts=C.Counter(x['difficulty'] for x in base)
    needed={d:quota[d]-counts[d] for d in LEVELS}
    if min(needed.values())<0 or sum(needed.values())!=len(selected):raise ValueError('Quotas incompatíveis: '+str(needed))
    ordered=sorted(selected,key=lambda x:(-x['_ease'],norm(x.get('question',x['answers'][0])))); start=0
    for d in LEVELS:
        end=start+needed[d]
        for x in ordered[start:end]:x['difficulty']=d;x.pop('_ease',None)
        start=end
    return selected

def select_unique(pool,n,seen,rng,distinct_player=False):
    pool=[x for x in pool if x and norm(x['question']) not in seen]
    # Sample broadly across ease deciles instead of keeping only obscure or only famous facts.
    pool.sort(key=lambda x:(-x['_ease'],norm(x['question'])))
    chunks=[pool[i*len(pool)//5:(i+1)*len(pool)//5] for i in range(5)]
    for c in chunks:rng.shuffle(c)
    out=[]; used=set()
    while len(out)<n and any(chunks):
        for c in chunks:
            while c and len(out)<n:
                x=c.pop();k=norm(x['question']);pid=x.get('_pid')
                if k in seen or (distinct_player and pid in used):continue
                seen.add(k);out.append(x);used.add(pid);break
    if len(out)!=n: raise ValueError(f'Banco insuficiente: {len(out)} de {n} itens únicos do grupo.')
    return out

def connected_path(records):
    """Only use an actual connected series of observed transfer edges. Never invent missing clubs."""
    segments=[];chain=[];last=None
    # The source contains dates, but no reliable order for multiple different transfers on the same date.
    bydate=C.defaultdict(set)
    for d,a,b in records:bydate[d].add((a,b))
    for d,edges in sorted(bydate.items()):
        if len(edges)!=1:
            if chain:segments.append(chain)
            chain=[];last=None;continue
        a,b=next(iter(edges))
        if a==b:continue
        if last!=a:
            if chain:segments.append(chain)
            chain=[(None,a)]
        chain.append((d,b));last=b
    if chain:segments.append(chain)
    if not segments:return []
    return max(segments,key=lambda x:(len(set(y for _,y in x)),len(x)))

def game_cat(code,ctype=''):
    code=str(code).upper()
    if code in {'BR1','BRA1'}:return 'brasileirao','Brasileirão Série A'
    if code in {'LIB','LIBE','LIBERTADORES'}:return 'libertadores','Libertadores'
    if code=='CL':return 'champions','Champions League'
    if code in {'FIWC','WM'}:return None,None # Fjelstul covers this competition independently
    if code in {'EURO','EM','AMCA','AFCON','ASIA','COPAAMERICA'}:return 'selecoes',{'EURO':'Eurocopa','EM':'Eurocopa','AMCA':'Copa América','COPAAMERICA':'Copa América','AFCON':'Copa Africana de Nações','ASIA':'Copa da Ásia'}[code]
    names={'GB1':'Premier League','ES1':'La Liga','IT1':'Serie A italiana','L1':'Bundesliga','FR1':'Ligue 1','PO1':'Campeonato Português','NL1':'Eredivisie','BE1':'Campeonato Belga','TR1':'Campeonato Turco','SC1':'Campeonato Escocês','EL':'Liga Europa','UCEL':'Conference League'}
    return ('europa',names[code]) if code in names else (None,None)

def import_tm(reader,rng,base):
    print('Lendo jogadores, clubes e transferências...',flush=True)
    players={};names=C.Counter(); popularity={}
    for p in reader.rows('tm','players'):
        pid=p.get('player_id');n=p.get('name','')
        if not pid or not valid(n):continue
        players[pid]={k:p.get(k,'') for k in ['name','first_name','last_name','country_of_birth','position','date_of_birth']};names[norm(n)]+=1
        caps=max(0,num(p.get('international_caps')));value=max(0,num(p.get('highest_market_value_in_eur')),num(p.get('market_value_in_eur')))
        popularity[pid]=math.log10(1+value)*7+min(25,caps*.25)
    clubrows={c.get('club_id'):c for c in reader.rows('tm','clubs') if c.get('club_id') and valid(c.get('name'))}
    clubnames={cid:club(c['name']) for cid,c in clubrows.items()}
    def cname(cid,raw):return clubnames.get(cid,club(raw))
    records=C.defaultdict(list); movements=C.defaultdict(dict); club_month=C.defaultdict(dict)
    for t in reader.rows('tm','transfers'):
        pid=t.get('player_id');date=t.get('transfer_date','')[:10];a=t.get('from_club_name','');b=t.get('to_club_name','')
        if pid not in players or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',date) or date>CUTOFF or date<'1980-01-01' or not career_club(a) or not career_club(b):continue
        a=cname(t.get('from_club_id'),a);b=cname(t.get('to_club_id'),b)
        if not career_club(a) or not career_club(b) or norm(a)==norm(b):continue
        if popularity[pid]>=30:records[pid].append((date,a,b))
        short={k:t.get(k,'') for k in ['transfer_date','to_club_name']}
        if popularity[pid]>=30:movements[(pid,date[:4],a)][b]=short
        club_month[(date[:7],a,b)][pid]=short
    print('Jogadores:',len(players),'com transferências:',len(records),flush=True)
    existing_names={norm(a) for x in base['career'] for a in x['answers']}
    existing_paths={tuple(norm(c.split(' • ')[-1]) for c in x['clues']) for x in base['career']}
    careers=[]
    for pid,rec in records.items():
        p=players[pid];name=p['name'];pa=player_aliases(name,p.get('first_name'),p.get('last_name'))
        if names[norm(name)]>1 or any(norm(a) in existing_names for a in pa):continue
        chain=connected_path(rec)
        if len(set(c for _,c in chain))<3:continue
        key=tuple(norm(c) for _,c in chain)
        if key in existing_paths:continue
        existing_paths.add(key)
        clues=[(d[:4]+' • ' if d else '')+c for d,c in chain]
        careers.append(dict(clues=clues,answers=pa,source=TM_DOC,source_record='transfers.csv / player_id='+pid,player_reference=f'https://www.transfermarkt.com/-/profil/spieler/{pid}',explanation='Sequência conectada de passagens registradas: '+' → '.join(clues)+'. Não afirma que a primeira pista seja o primeiro clube profissional.',verification='derivada de transferências registradas; trajetória parcial, sem auditoria humana individual',reference_date='até '+CUTOFF,_ease=popularity[pid]+3*sum(c in FAMOUS for _,c in chain),_pid=pid))
    # Choose from the best-known players first, preserving diversity and avoiding namesake duplicates.
    careers.sort(key=lambda c:(-c['_ease'],norm(c['answers'][0])))
    taken=[];allnames=set(existing_names)
    required=sum(CAREER_TARGET.values())-len(base['career'])
    for x in careers:
        if len(taken)>=required:break
        if any(norm(a) in allnames for a in x['answers']):continue
        taken.append(x);allnames.update(norm(a) for a in x['answers'])
    if len(taken)!=required:raise ValueError(f'Carreiras novas insuficientes: {len(taken)}/{required}.')
    print('Carreiras selecionadas:',len(taken),flush=True)
    # One mystery transfer per distinct player; month + endpoints are explicit and all matching players are accepted.
    mysteries=[]; transfer_q=[]
    # V10 used two phrasings of transfer questions; normalize the year/player context.
    old_transfer=C.defaultdict(list)
    for q in base['quiz']:
        if q['category']!='transferencias':continue
        m=re.search(r'(?:Para qual clube (.+?) foi em (\d{4}), depois de atuar pelo |Em (\d{4}), qual clube (.+?) passou a defender, após sua passagem pelo )',q['question'],re.I)
        if m:
            n,y=(m.group(1),m.group(2)) if m.group(1) else (m.group(4),m.group(3));old_transfer[(norm(n),y)].append(q)
    def already_used(p,year,a,b):
        for nm in player_aliases(p['name'],p.get('first_name'),p.get('last_name')):
            for q in old_transfer.get((norm(nm),year),[]):
                if norm(a) in norm(q['question']) or any(norm(x) in {norm(z) for z in aliases(b)} for x in q['answers']):return True
        return False
    for (month,a,b),people in club_month.items():
        if len(people)!=1:continue
        pid,t=next(iter(people.items()));p=players[pid]
        if names[norm(p['name'])]>1:continue
        if max(popularity[pid],0)<35 or already_used(p,month[:4],a,b):continue
        pa=player_aliases(p['name'],p.get('first_name'),p.get('last_name'))
        q=new_q('transferencias',f'Qual jogador teve uma transferência registrada de {a} para {b} em {month[5:7]}/{month[:4]}?',pa,TM_DOC,f'transfers.csv / {pid} / {t["transfer_date"]} / {a} → {b}',f'{p["name"]}: {a} → {b}, em {nice_date(t["transfer_date"])}.',popularity[pid]+5*(a in FAMOUS)+5*(b in FAMOUS),'transferencia_misteriosa',month)
        if q:q['_pid']=pid;q['_event']=(pid,month[:4],a,b);mysteries.append(q)
    for (pid,year,a),dests in movements.items():
        if len(dests)!=1:continue
        b,t=next(iter(dests.items()));p=players[pid]
        if names[norm(p['name'])]>1 or already_used(p,year,a,b):continue
        q=new_q('transferencias',f'Para qual clube {p["name"]} se transferiu a partir de {a} em {year}?',aliases(b,t.get('to_club_name')),TM_DOC,f'transfers.csv / {pid} / {t["transfer_date"]}',f'{p["name"]}: {a} → {b}.',popularity[pid]+7*(b in FAMOUS),'destino_transferencia',year)
        if q:q['_pid']=pid;q['_event']=(pid,year,a,b);transfer_q.append(q)
    # Distinct biographical facts. Avoid treating citizenship as actual national-team representation.
    bio=[]
    pos={'Goalkeeper':'goleiro','Defence':'defensor','Midfield':'meio-campista','Attack':'atacante','Defense':'defensor'}
    for pid,p in players.items():
        if names[norm(p['name'])]>1 or popularity[pid]<36:continue
        country=p.get('country_of_birth','')
        if country in COUNTRIES:
            v=pt(country);q=new_q('idolos',f'Em qual país nasceu o jogador {p["name"]}?',aliases(v,country),TM_DOC,'players.csv / '+pid,f'{p["name"]} nasceu em {v}.',popularity[pid]+8,'nascimento',p.get('date_of_birth','histórico'))
            if q:bio.append(q)
        role=pos.get(p.get('position',''))
        if role:
            ans={'goleiro':['goleiro','guarda-redes','gol'],'defensor':['defensor','defesa','zagueiro','lateral'],'meio-campista':['meio-campista','meia','meio campo','volante'],'atacante':['atacante','ataque','avançado']}[role]
            q=new_q('idolos',f'Em qual setor de campo {p["name"]} é principalmente classificado em seu perfil: gol, defesa, meio-campo ou ataque?',ans,TM_DOC,'players.csv / '+pid,f'O setor registrado é {role}.',popularity[pid]+16,'posicao', 'ficha do jogador no conjunto de dados')
            if q:bio.append(q)
    # Aggregate club location/stadium questions only when the source has an explicit value.
    for cid,c in clubrows.items():
        name=clubnames[cid];stad=c.get('stadium_name','')
        if valid(stad) and len(stad)>3:
            cat='brasileirao' if c.get('domestic_competition_id')=='BR1' else 'europa'
            q=new_q(cat,f'Qual estádio é associado ao {name} na ficha histórica de clubes usada pelo jogo?', [stad], TM_DOC,'clubs.csv / '+cid,f'O estádio registrado para {name} é {stad}.',55+25*(name in FAMOUS),'estadio_clube', 'ficha do clube no conjunto de dados')
            if q:bio.append(q)
    # Historical games, one independent prompt per match; exact date avoids repeat-fixture ambiguity.
    games={};match_q=[]
    for g in reader.rows('tm','games'):
        d=g.get('date','')[:10];code=g.get('competition_id');cat,comp=game_cat(code,g.get('competition_type'))
        if not cat or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',d) or d>CUTOFF:continue
        a=cname(g.get('home_club_id'),g.get('home_club_name',''));b=cname(g.get('away_club_id'),g.get('away_club_name',''))
        if not valid(a) or not valid(b) or a==b:continue
        try:h=int(g['home_club_goals']);v=int(g['away_club_goals'])
        except (KeyError,ValueError,TypeError):continue
        if min(h,v)<0 or max(h,v)>25:continue
        gid=g.get('game_id'); games[gid]=({k:g.get(k) for k in ['home_club_id','away_club_id']},cat,comp,a,b,h,v,d)
        famous=(a in FAMOUS)+(b in FAMOUS); stage=str(g.get('round','')).lower();importance=15 if ('final' in stage and 'quarter' not in stage) else 0
        ease=30+15*famous+importance+min(8, (int(d[:4])-1990)/5)
        ctx=f'em {nice_date(d)}, por {comp}'
        if h!=v and rng.random()<.52:
            winner=a if h>v else b;loser=b if h>v else a
            q=new_q(cat,f'Qual equipe derrotou {loser} {ctx}, pelo placar de {max(h,v)} a {min(h,v)}?',aliases(winner),TM_DOC,'games.csv / '+gid,f'{a} {h}–{v} {b}.',ease+7,'vencedor_partida',d)
        else:
            who=a if rng.random()<.5 else b;goals=h if who==a else v;opp=b if who==a else a
            q=new_q(cat,f'Quantos gols {who} marcou contra {opp} {ctx}? (Sem disputa de pênaltis.)',[str(goals)],TM_DOC,'games.csv / '+gid,f'{a} {h}–{v} {b}.',ease-4,'gols_partida',d)
        if q:match_q.append(q)
    print('Partidas válidas:',len(games),flush=True)
    # Goal scorer facts from appearance records. Do not infer from a transfer or a roster.
    scorers=C.defaultdict(dict)
    try:
        for a in reader.rows('tm','appearances'):
            gid=a.get('game_id');pid=a.get('player_id')
            if gid not in games or pid not in players or num(a.get('goals'))<=0:continue
            side=a.get('player_club_id') or a.get('player_current_club_id')
            # Do not use current club as a fallback for historical identity.
            side=a.get('player_club_id')
            if not side:continue
            key=(gid,side);scorers[key][pid]=int(num(a.get('goals')))
    except (OSError,ValueError) as exc:
        print('Aviso: tabela de gols por jogador indisponível; demais fatos permanecem utilizáveis:',exc,flush=True)
    for (gid,side),pids in scorers.items():
        g,cat,comp,a,b,h,v,d=games[gid]
        if side==g.get('home_club_id'):who,opp=a,b
        elif side==g.get('away_club_id'):who,opp=b,a
        else:continue
        if len(pids)!=1:continue # unique recorded scorer only
        pid,n=next(iter(pids.items()));p=players[pid]
        # A single credited scorer must account for all team goals, avoiding own-goal ambiguities.
        if n!=(h if who==a else v):continue
        q=new_q(cat,f'Qual jogador marcou todos os {n} gol'+('s' if n!=1 else '')+f' de {who} contra {opp}, em {nice_date(d)}, por {comp}?',player_aliases(p['name'],p.get('first_name'),p.get('last_name')),TM_DOC,f'appearances.csv / {gid} / {pid}',f'{p["name"]} marcou {n}; placar {a} {h}–{v} {b}.',popularity[pid]+8*((a in FAMOUS)+(b in FAMOUS)),'artilheiro_partida',d)
        if q:match_q.append(q)
    return taken,mysteries,transfer_q,bio,match_q

def wc_names(row):
    f=row.get('family_name','');g=row.get('given_name','');return ' '.join(x for x in (g,f) if valid(x)).strip()

def import_wc(reader,rng):
    print('Lendo Copas do Mundo...',flush=True)
    people={};player_meta={};match={};rosters=C.defaultdict(dict);starters=C.defaultdict(dict);quiz=[];lists=[];lineup=[];connections=[]
    for p in reader.rows('wc','players'):
        if p.get('female')=='1':continue
        pid=p.get('player_id');name=wc_names(p)
        if not pid or not name:continue
        url=p.get('player_wikipedia_link','');extra=[]
        if valid(url):
            slug=unquote(urlsplit(url).path.split('/')[-1]).replace('_',' ');slug=re.sub(r'\s*\([^)]*\)\s*$','',slug)
            if slug and not slug.startswith('List of'):extra.append(slug)
        people[pid]=player_aliases(name,extra=extra);player_meta[pid]=p
    for r in reader.rows('wc','matches'):
        y=wc_year(r)
        if y is None or y>2022:continue
        m=r.get('match_id');a=pt(r['home_team_name']);b=pt(r['away_team_name']);d=r.get('match_date','');stage=r.get('stage_name','')
        if not m or not valid(a) or not valid(b):continue
        match[m]=(r,y,a,b,d,stage)
        h,v=r.get('home_team_score'),r.get('away_team_score')
        if not (valid(h) and valid(v)):continue
        fame=(a in FAMOUS)+(b in FAMOUS);ease=42+12*fame+(20 if stage=='final' else 8 if 'final' in stage else 0)+(y-1950)/7
        # Unique fact per game. Include date for potential repeat fixtures.
        if rng.random()<.45 and valid(r.get('stadium_name')):
            ans=[r['stadium_name']];question=f'Em qual estádio ocorreu {a} × {b} na Copa do Mundo de {y}, em {nice_date(d)}?';kind='estadio_copa'
        elif h!=v and rng.random()<.65:
            winner=a if int(h)>int(v) else b;loser=b if winner==a else a;ans=aliases(winner);question=f'Qual seleção derrotou {loser} na Copa do Mundo de {y}, em {nice_date(d)}, por {max(int(h),int(v))} a {min(int(h),int(v))}?';kind='vencedor_copa'
        else:
            who,opp,goals=(a,b,h) if rng.random()<.5 else (b,a,v);ans=[goals];question=f'Quantos gols {who} marcou contra {opp} na Copa do Mundo de {y}, em {nice_date(d)}, sem contar pênaltis da disputa?';kind='placar_copa'
        q=new_q('copa',question,ans,WC_DOC+'matches.csv',m,f'{a} {h}–{v} {b}; estádio: {r.get("stadium_name","")}.',ease,kind,y)
        if q:quiz.append(q)
    for r in reader.rows('wc','squads'):
        y=wc_year(r);pid=r.get('player_id');team=r.get('team_id')
        if y is None or y>2022 or pid not in people or not team:continue
        key=(y,team,pt(r['team_name']));rosters[key][pid]=r
    def pool_for(ids):
        names=[people[p] for p in ids];freq=C.Counter(norm(n) for x in names for n in set(x))
        # Surnames accepted only when unique in the roster and not excessively short.
        families=C.Counter(norm(player_meta[p].get('family_name','')) for p in ids)
        result=[]
        for p in ids:
            aa=[n for n in people[p] if freq[norm(n)]==1];f=player_meta[p].get('family_name','')
            if valid(f) and len(norm(f))>=4 and families[norm(f)]==1:aa.append(f)
            if not aa:return []
            result.append(unique(aa))
        return result
    for (y,tid,team),roster in rosters.items():
        if len(roster)<15:continue
        ids=sorted(roster);pool=pool_for(ids)
        if len(pool)!=len(ids):continue
        lists.append(dict(question=f'Cite jogadores inscritos no elenco de {team} na Copa do Mundo masculina de {y}.',category='copa',source=WC_DOC+'squads.csv',source_record=f'WC-{y} / {tid}',answers=pool,reference_date=str(y),verification='elenco registrado no CSV Fjelstul'))
        for pid,r in roster.items():
            shirt=r.get('shirt_number');name=people[pid][0]
            if y>=1954 and str(shirt).isdigit() and 1<=int(shirt)<=26:
                # Distinct fact per player per edition; all aliases remain available for open response.
                if sum(x.get('shirt_number')==shirt for x in roster.values())!=1:continue
                q=new_q('copa',f'Quem usou a camisa {shirt} de {team} na Copa do Mundo masculina de {y}?',people[pid],WC_DOC+'squads.csv',f'{y} / {tid} / {pid}',f'{name} foi inscrito com a camisa {shirt}.',40+14*(team in FAMOUS)+(y-1950)/5,'camisa_selecao',y)
                if q:quiz.append(q)
    for a in reader.rows('wc','player_appearances'):
        m=a.get('match_id');pid=a.get('player_id');tid=a.get('team_id')
        if m not in match or pid not in people or a.get('starter','').lower() not in {'1','true','t','yes'}:continue
        starters[(m,tid)][pid]=a
    # Keep only complete and distinct starting XIs. Source does not provide reliable pre-1970 lineups.
    starters={k:v for k,v in starters.items() if len(v)==11 and len({norm(people[p][0]) for p in v})==11}
    byplayer=C.defaultdict(list)
    def fixture(k):
        m,tid=k;r,y,a,b,d,stage=match[m];team,opp=(a,b) if tid==r.get('home_team_id') else (b,a);return team,opp,d,y
    for k,xi in starters.items():
        m,tid=k;team,opp,d,y=fixture(k);ids=sorted(xi);rng.shuffle(ids)
        hidden=max(ids,key=lambda p:num(player_meta[p].get('count_tournaments'))+rng.random()*.8)
        visible=[people[p][0] for p in ids if p!=hidden]
        q=new_q('desafios',f'Qual jogador completa os titulares de {team} contra {opp} na Copa de {y} ({nice_date(d)}): '+', '.join(visible)+'?',people[hidden],WC_DOC+'player_appearances.csv',f'{m} / {tid}',f'{people[hidden][0]} iniciou o jogo. Onze titulares: '+', '.join(people[p][0] for p in ids)+'.',45+15*(team in FAMOUS)+(y-1950)/6,'escalacao_historica',y)
        if q:q['_match']=m;lineup.append(q)
        for pid in xi:byplayer[pid].append(k)
    # Actual co-starters in three specified fixtures. Include all possible answers from intersection.
    used=set();targets=sorted(byplayer,key=lambda p:(-len(byplayer[p]),p))
    for pid in targets:
        games=byplayer[pid]
        if len(games)<3:continue
        for _ in range(min(20,len(games)*2)):
            ks=tuple(sorted(rng.sample(games,3)))
            if ks in used:continue
            used.add(ks);common=set.intersection(*(set(starters[k]) for k in ks))
            if not 1<=len(common)<=6:continue
            anchors=[]
            for k in ks:
                options=sorted(set(starters[k])-common-set(anchors))
                if not options:break
                anchors.append(rng.choice(options))
            if len(anchors)!=3:continue
            text=[]
            for k,p in zip(ks,anchors):
                team,opp,d,y=fixture(k);text.append(f'{people[p][0]} ({team} × {opp}, {nice_date(d)})')
            ans=unique([a for p in sorted(common) for a in people[p]])
            q=new_q('desafios',('Qual jogador' if len(common)==1 else 'Cite um jogador que')+' também foi titular nas três partidas da Copa do Mundo, ao lado de '+ '; '.join(text)+'?',ans,WC_DOC+'player_appearances.csv','; '.join(m+'/'+t for m,t in ks),'Titulares em comum: '+', '.join(people[p][0] for p in sorted(common))+'.',47+4*len(common),'conexao_jogadores','Copas até 2022')
            if q:q['_pid']=pid;connections.append(q)
            if len(connections)>=5000:break
        if len(connections)>=5000:break
    print('Elencos:',len(lists),'escalações:',len(lineup),'conexões:',len(connections),flush=True)
    return quiz,lists,lineup,connections

def import_south_america(reader,rng):
    sources={'br':('brasileirao','Brasileirão Série A','https://github.com/adaoduque/Brasileirao_Dataset/blob/master/campeonato-brasileiro-full.csv'), 'lib':('libertadores','Libertadores','https://github.com/ricardo-mattoss/Brazilian-Soccer-Data/blob/master/Data/Libertadores_Matches.csv')}
    out=[];brnames={'Gremio':'Grêmio','Sao Paulo':'São Paulo','Sao Caetano':'São Caetano','Goias':'Goiás','Vasco':'Vasco da Gama','Atletico-MG':'Atlético Mineiro','Atlético-MG':'Atlético Mineiro','Athletico-PR':'Athletico Paranaense','Vitoria':'Vitória','Parana':'Paraná','Criciuma':'Criciúma'}
    for provider,(cat,comp,source) in sources.items():
        try:
            for r in reader.rows(provider,'matches'):
                if provider=='br':
                    try:dd,mm,yy=r['data'].split('/');d=f'{yy}-{mm}-{dd}'
                    except (ValueError,KeyError):continue
                    a,b=r.get('mandante',''),r.get('visitante','');h,v=r.get('mandante_Placar'),r.get('visitante_Placar');rec=r.get('ID','');arena=r.get('arena','').strip()
                else:
                    d=r.get('datetime','')[:10];a,b=r.get('home_team',''),r.get('away_team','');h,v=r.get('home_goal'),r.get('away_goal');rec=d+' / '+a+' × '+b;arena=''
                if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',d) or d>CUTOFF or not valid(a) or not valid(b):continue
                try:h=int(h);v=int(v)
                except (TypeError,ValueError):continue
                ar,br=a,b;a,b=brnames.get(a,a),brnames.get(b,b);fame=(a in FAMOUS)+(b in FAMOUS);ease=41+12*fame+min(12,max(0,int(d[:4])-2005)/2)
                if h!=v and rng.random()<.68:
                    winner,loser,raw=(a,b,ar) if h>v else (b,a,br)
                    ans=aliases(winner,raw);question=f'Qual clube derrotou {loser} por {max(h,v)} a {min(h,v)} no {comp}, em {nice_date(d)}?'
                elif valid(arena) and rng.random()<.6:
                    ans=[arena];question=f'Em qual estádio ocorreu {a} × {b} pelo {comp}, em {nice_date(d)}?'
                else:
                    who,opp,goals=(a,b,h) if rng.random()<.5 else (b,a,v);ans=[str(goals)];question=f'Quantos gols {who} marcou contra {opp} pelo {comp}, em {nice_date(d)}?'
                q=new_q(cat,question,ans,source,rec,f'{a} {h}–{v} {b}.',ease,provider+'_partida',d)
                if q:out.append(q)
        except (OSError,ValueError) as e:print('Aviso: fonte adicional indisponível:',provider,e,flush=True)
    return out

def choose_additions(base,tm,wc,rng):
    careers,mysteries,transfer,bio,matches=tm;wquiz,lists,lineups,connections=wc
    seen={norm(q['question']) for q in base['quiz']};out=[]
    # Mandatory challenge targets. Preserve old items; add exact new, source-backed challenge counts.
    old_kinds=C.Counter(x.get('kind') for x in base['quiz'])
    def need(kind,n):return max(0,n-old_kinds[kind])
    out+=select_unique(mysteries,need('transferencia_misteriosa',500),seen,rng,True)
    # Limit same fixture to one lineup question.
    bymatch={}
    for q in sorted(lineups,key=lambda q:-q['_ease']):bymatch.setdefault(q['_match'],q)
    out+=select_unique(list(bymatch.values()),need('escalacao_historica',300),seen,rng)
    out+=select_unique(connections,need('conexao_jogadores',500),seen,rng)
    events={x.get('_event') for x in out if x.get('_event')}
    transfer=[x for x in transfer if x.get('_event') not in events]
    # Fill other questions by category and type, avoiding one dataset/template taking over.
    groups=C.defaultdict(list)
    for q in itertools.chain(transfer,bio,matches,wquiz):
        if q and norm(q['question']) not in seen:groups[(q['category'],q['kind'])].append(q)
    # One question per match where possible across general score/scorer questions.
    for key,pool in groups.items():
        rng.shuffle(pool);pool.sort(key=lambda q:q['_ease']+rng.uniform(-28,28),reverse=False)
    group_count=C.Counter();category_count=C.Counter(q['category'] for q in itertools.chain(base['quiz'],out));target=sum(QUIZ_TARGET.values())-len(base['quiz'])
    used_fact=set();limits={'destino_transferencia':1250,'posicao':750,'nascimento':1250,'camisa_selecao':850,'estadio_clube':450,'gols_partida':1200,'vencedor_partida':1500,'artilheiro_partida':1750,'br_partida':900,'lib_partida':650}
    def next_candidate(key):
        p=groups[key]
        while p:
            q=p.pop();k=norm(q['question']); fact=(q['kind'],q['source_record'])
            if k in seen or fact in used_fact:continue
            seen.add(k);used_fact.add(fact);return q
        return None
    while len(out)<target:
        live=[k for k,p in groups.items() if p and group_count[k[1]]<limits.get(k[1],1000)]
        if not live:
            # A hard cap avoids low-quality padding. Report an incomplete import instead of pretending.
            raise ValueError(f'Candidatos distintos insuficientes: {len(out)}/{target} perguntas novas.')
        # Rotate among categories that have fewer items, and among distinct question types.
        k=min(live,key=lambda k:(category_count[k[0]],group_count[k[1]],k))
        q=next_candidate(k)
        if q:out.append(q);group_count[k[1]]+=1;category_count[k[0]]+=1
    rank_quota(base['quiz'],out,QUIZ_TARGET);rank_quota(base['career'],careers,CAREER_TARGET)
    # Sort by stable, deterministic seed, without moving the legacy indices.
    rng.shuffle(out);rng.shuffle(careers)
    for q in itertools.chain(out,careers):
        for key in list(q):
            if key.startswith('_'):q.pop(key)
    return out,careers,lists

def check(bank,lists,full=False):
    for k in ('quiz','career'):
        for x in bank[k]:
            if not x.get('answers') or x.get('difficulty') not in LEVELS:raise ValueError('Entrada inválida em '+k)
            if k=='quiz' and (not x.get('question') or x.get('category') not in bank['categories']):raise ValueError('Pergunta inválida')
            if k=='career' and not x.get('clues'):raise ValueError('Carreira inválida')
    for x in lists:
        if len(x.get('answers',[]))<2 or not x.get('source'):raise ValueError('Lista inválida')
    if len({norm(x['question']) for x in lists})!=len(lists):raise ValueError('Listas duplicadas')
    for key,field in [('quiz','question'),('career',None)]:
        vals=[norm(x[field] if field else x['answers'][0]) for x in bank[key]]
        if len(vals)!=len(set(vals)):raise ValueError('Duplicatas normalizadas em '+key)
    if full:
        if C.Counter(q['difficulty'] for q in bank['quiz'])!=QUIZ_TARGET:raise ValueError('Quota de perguntas incorreta')
        if C.Counter(q['difficulty'] for q in bank['career'])!=CAREER_TARGET:raise ValueError('Quota de carreiras incorreta')
        if len(lists)!=300:raise ValueError('Quota de listas incorreta')
        for k,n in [('transferencia_misteriosa',500),('escalacao_historica',300),('conexao_jogadores',500)]:
            if sum(q.get('kind')==k for q in bank['quiz'])!=n:raise ValueError('Quota de '+k+' incorreta')
    return True

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--data-dir',help='CSVs locais: subpastas tm e wc ou prefixos tm_ e wc_.');parser.add_argument('--check',action='store_true',help='Valida somente os arquivos atuais, sem download.');parser.add_argument('--cache-dir',help='Pasta para guardar CSVs baixados.');parser.add_argument('--require-full',action='store_true',help='No modo --check, exige todas as metas do importador.');args=parser.parse_args()
    qpath=ROOT/'questions.json';lpath=ROOT/'lists.json';base=json.loads(qpath.read_text(encoding='utf8'));lst=json.loads(lpath.read_text(encoding='utf8'))
    if args.check or (len(base['quiz'])==10000 and len(base['career'])==1000 and len(lst)==300):
        check(base,lst,full=args.require_full or len(base['quiz'])==10000);print('Banco válido:',len(base['quiz']),'perguntas,',len(base['career']),'carreiras,',len(lst),'listas.');return
    rng=random.Random(10100)
    with tempfile.TemporaryDirectory(prefix='cobra-import-') as tmp:
        cache=Path(args.cache_dir or tmp);cache.mkdir(parents=True,exist_ok=True);reader=Reader(args.data_dir,cache)
        tm=import_tm(reader,rng,base);wc=import_wc(reader,rng);south=import_south_america(reader,rng);covered={q['category'] for q in south};tm[-1][:]=[q for q in tm[-1] if q['category'] not in covered or q['kind']=='artilheiro_partida'];tm[-1].extend(south)
        out,careers,listpool=choose_additions(base,tm,wc,rng)
        existing={norm(x['question']) for x in lst};rng.shuffle(listpool)
        for x in listpool:
            if len(lst)>=300:break
            k=norm(x['question'])
            if k not in existing:lst.append(x);existing.add(k)
        base['quiz'].extend(out);base['career'].extend(careers)
        base['notes']+='\nV10.1 importação estruturada: '+TM_DOC+' (CC0 conforme repositório) e The Fjelstul World Cup Database, Joshua C. Fjelstul, Ph.D., https://github.com/jfjelstul/worldcup, CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/. Dados derivados, não integralmente auditados; carreiras importadas são sequências registradas, não necessariamente completas. Dados adicionais de partidas: Adão Duque (https://github.com/adaoduque/Brasileirao_Dataset) e Ricardo Mattos (https://github.com/ricardo-mattoss/Brazilian-Soccer-Data), conforme disponibilidade e licença da origem. Recorte de transferências e partidas de clubes até 31/12/2024; Copas até 2022.'
        check(base,lst,full=True)
        # Write only after the whole database has passed every check.
        qp=qpath.with_suffix('.json.tmp');lp=lpath.with_suffix('.json.tmp')
        qp.write_text(json.dumps(base,ensure_ascii=False,indent=1),encoding='utf8');lp.write_text(json.dumps(lst,ensure_ascii=False,indent=1),encoding='utf8')
        qp.replace(qpath);lp.replace(lpath)
        print('IMPORTAÇÃO CONCLUÍDA:',len(base['quiz']),'perguntas,',len(base['career']),'carreiras,',len(lst),'listas.',flush=True)
        print('Dificuldades:',dict(C.Counter(q['difficulty'] for q in base['quiz'])),flush=True)
if __name__=='__main__':main()
