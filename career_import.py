#!/usr/bin/env python3
"""Optional career-only import from Transfermarkt records.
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

def import_careers(reader,rng,base):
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
    return taken
