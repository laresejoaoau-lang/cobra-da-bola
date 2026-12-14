#!/usr/bin/env python3
"""Optional, strict career-only import from a pinned OpenFootballBase release.
Requires duckdb for Parquet. The game itself does not require duckdb or internet.
Never modifies the existing bank unless --apply is used and the target is met.
"""
import argparse, collections as C, hashlib, json, random, re, shutil, tarfile, tempfile, urllib.request
from pathlib import Path
from career_import import LEVELS, CAREER_TARGET, norm, club, unique, rank_quota, FAMOUS
from expand_bank import check
ROOT=Path(__file__).resolve().parent
URL='https://github.com/florentfougeres/OpenFootballBase-Data/releases/download/data-1.46.4/openfootballbase-data.tar.gz'
SHA='3113017271465f8e77dd6f6502b21828a891526ee740ef196af6910c6df943d0'
DOC='https://github.com/florentfougeres/OpenFootballBase-Data'

def extract(archive, dest):
    h=hashlib.sha256()
    with open(archive,'rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    if h.hexdigest()!=SHA:raise ValueError('SHA256 não corresponde à versão fixada. Não foi extraído.')
    with tarfile.open(archive,'r:gz') as f:
        for m in f:
            target=(dest/m.name).resolve()
            if not target.is_relative_to(dest.resolve()):raise ValueError('Caminho inseguro na base.')
            if m.isdir():target.mkdir(parents=True,exist_ok=True)
            elif m.isfile():
                target.parent.mkdir(parents=True,exist_ok=True)
                with f.extractfile(m) as src, target.open('wb') as out:shutil.copyfileobj(src,out)
            else:raise ValueError('Tipo de arquivo não permitido: '+m.name)

def table_paths(root,table):
    found=[]
    for p in root.rglob('*.parquet'):
        if p.stem==table or p.stem.startswith(table+'.') or table in p.relative_to(root).parts[:-1]:found.append(p)
    if not found:
        for m in root.rglob('manifest.json'):
            obj=json.loads(m.read_text(encoding='utf8')).get('tables',{}).get(table,{})
            if isinstance(obj,dict) and isinstance(obj.get('path'),str):
                for base in (m.parent,root):
                    p=base/obj['path']
                    if p.is_file():found.append(p)
    return sorted(set(found))

def rows(root,table):
    # JSON fixtures make the transformation testable without external packages.
    f=root/(table+'.json')
    if f.exists():yield from json.loads(f.read_text(encoding='utf8'));return
    paths=table_paths(root,table)
    if not paths:raise ValueError('Tabela ausente: '+table)
    try:import duckdb
    except ImportError as e:raise RuntimeError('Instale DuckDB: python -m pip install duckdb') from e
    with duckdb.connect() as db:
        rel=db.read_parquet([str(p) for p in paths],union_by_name=True)
        cur=rel.execute();names=[x[0] for x in cur.description]
        while batch:=cur.fetchmany(8192):
            for r in batch:yield dict(zip(names,r))

def intv(v):
    try:return int(v)
    except (ValueError,TypeError):return None

def path_key(clues):
    return tuple(norm(re.sub(r'^\d{4}[^•]*•\s*','',str(s)).replace(' (empréstimo)','')) for s in clues)

def candidates(career_rows,base):
    groups=C.defaultdict(list)
    for r in career_rows:
        if r.get('player_qid') and r.get('player'):groups[r['player_qid']].append(r)
    old_names={norm(x) for c in base for x in c['answers']};old_paths={path_key(c['clues']) for c in base};out=[]
    for pid,rs in groups.items():
        name=str(rs[0]['player']).strip()
        if not name or norm(name) in old_names:continue
        if any(intv(r.get('seq')) is None for r in rs):continue
        rs.sort(key=lambda r:intv(r['seq']))
        # Multiple source versions or inconsistent ordering are not safe to merge.
        if len({intv(r['seq']) for r in rs})!=len(rs):continue
        clubs=[];clues=[];apps=0;lastyear=0;records=[];bad=False
        for r in rs:
            raw=str(r.get('club_name') or '').strip();year=intv(r.get('start_year'));end=intv(r.get('end_year'))
            if year and year>2024:break
            if not raw or not year or year<1900:bad=True;break
            if re.search(r'\b(?:U[- ]?\d{1,2}|Under[- ]?\d{1,2}|Academy|Youth|Reserves|Primavera|II|B|C)\b$',raw,re.I):bad=True;break
            if year<lastyear:bad=True;break
            lastyear=year;label=club(raw);clubs.append(label);apps+=max(0,intv(r.get('apps')) or 0)
            if not r.get('source_title'):bad=True;break
            rev=intv(r.get('source_revid'));lang=str(r.get('source_lang') or 'en')
            if not re.fullmatch(r'[a-z-]{2,12}',lang):bad=True;break
            source=f'https://{lang}.wikipedia.org/w/index.php?oldid={rev}' if rev else DOC
            if source not in records:records.append(source)
            loan=r.get('loan') in (True,1,'true','True','1')
            span=f'{year}–{end}' if end and year<=end<=2024 else str(year)
            clues.append(f'{span} • {label}'+(' (empréstimo)' if loan else ''))
        if bad or len(set(clubs))<2 or len(clubs)>22 or apps<50:continue
        # The published senior sequence is used as recorded, not inferred from match statistics.
        key=path_key(clues)
        if key in old_paths:continue
        old_paths.add(key);old_names.add(norm(name))
        famous=sum(x in FAMOUS for x in set(clubs));ease=5*famous+min(apps,700)/50
        out.append(dict(answers=[name],clues=clues,source=DOC,source_record=f'career / {pid}',source_urls=records,explanation='Passagens profissionais registradas pela fonte até 2024: '+' → '.join(clues)+'.',verification='derivada de sequência profissional estruturada; auditoria humana pendente',reference_date='até 2024; base data-1.46.4',_ease=ease))
    return out

def build(base,root):
    pool=candidates(rows(root,'career'),base['career']);need=1000-len(base['career'])
    if need<0:raise ValueError('Banco atual excede a meta; não serão removidos jogadores.')
    # Keep notable players first, not arbitrary records. Difficulty labels are estimates.
    pool.sort(key=lambda x:(-x['_ease'],norm(x['answers'][0])))
    print(f'{len(pool)} trajetórias candidatas passaram pelos filtros; faltam {need}.',flush=True)
    if len(pool)<need:raise ValueError('Base insuficiente após os filtros. Banco atual preservado.')
    selected=rank_quota(base['career'],pool[:need],CAREER_TARGET)
    random.Random(105).shuffle(selected);base['career'].extend(selected)
    if len(base['career'])!=1000 or C.Counter(x['difficulty'] for x in base['career'])!=CAREER_TARGET:raise ValueError('Meta ou distribuição não atingida.')
    return base

def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--archive');g.add_argument('--download',action='store_true');g.add_argument('--data-dir');p.add_argument('--apply',action='store_true');a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='cobra-ofb-') as tmp:
        root=Path(tmp);bankpath=ROOT/'questions.json';bank=json.loads(bankpath.read_text(encoding='utf8'));lists=json.loads((ROOT/'lists.json').read_text(encoding='utf8'))
        if a.data_dir:root=Path(a.data_dir)
        else:
            archive=Path(a.archive) if a.archive else root/'source.tar.gz'
            if a.download:
                print('Baixando base oficial fixada...',flush=True)
                with urllib.request.urlopen(URL,timeout=120) as resp,archive.open('wb') as f:shutil.copyfileobj(resp,f)
            dest=root/'data';dest.mkdir();extract(archive,dest);root=dest
        result=build(bank,root);check(result,lists)
        if a.apply:
            target=bankpath.with_suffix('.json.tmp');target.write_text(json.dumps(result,ensure_ascii=False,indent=1),encoding='utf8');target.replace(bankpath)
        print('Validação concluída: 1.000 carreiras. '+('Banco atualizado.' if a.apply else 'Simulação; nenhum arquivo alterado.'))
if __name__=='__main__':main()
