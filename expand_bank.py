#!/usr/bin/env python3
"""V10.3: validate the editorial quiz. Optional import ONLY for careers, never quiz questions."""
import argparse, collections as C, json, random, re, tempfile
from pathlib import Path
from career_import import Reader, import_careers, rank_quota, CAREER_TARGET, LEVELS, norm
ROOT=Path(__file__).resolve().parent
def quota_for(n):
    weights=[125,125,450,200,100]
    raw=[n*x for x in weights]; counts=[x//1000 for x in raw]
    for i in sorted(range(5),key=lambda i:(-(raw[i]%1000),i))[:n-sum(counts)]:counts[i]+=1
    return dict(zip(LEVELS,counts))
def check(bank,lists,full=False):
    if full and any(sum(q['category']==cat for q in bank['quiz'])<600 for cat in bank['categories']):raise ValueError('Meta de 600 perguntas por categoria não atingida.')
    quiz=bank['quiz'];careers=bank['career'];cats=bank['categories']
    if any(q['difficulty'] not in LEVELS for q in quiz):raise ValueError('Dificuldade inválida.')
    if len({norm(q['question']) for q in quiz})!=len(quiz):raise ValueError('Perguntas repetidas.')
    for q in quiz:
        if q['category'] not in cats or not q.get('answers') or not q.get('question') or not q.get('source') or not q.get('style'):raise ValueError('Pergunta inválida.')
        if re.search(r'\b\d{1,2}/\d{1,2}/\d{4}\b',q['question']) or 'sem disputa de pênaltis' in q['question'].lower() or 'sem contar a disputa de pênaltis' in q['question'].lower():raise ValueError('Pergunta de placar/data bloqueada.')
    for cat in cats:
        n=bank['editorial_counts'][cat]
        target=quota_for(n)
        if n!=sum(q['category']==cat for q in quiz):raise ValueError('Contagem inválida: '+cat)
        if C.Counter(q['difficulty'] for q in quiz if q['category']==cat)!=target:raise ValueError('Distribuição da categoria inválida: '+cat)
    if len({norm(c['answers'][0]) for c in careers})!=len(careers):raise ValueError('Carreiras duplicadas.')
    if not all(c.get('answers') and c.get('clues') and c.get('difficulty') in LEVELS for c in careers):raise ValueError('Carreira inválida.')
    if len(careers)==1000 and C.Counter(c['difficulty'] for c in careers)!=CAREER_TARGET:raise ValueError('Quota de carreiras inválida.')
    if not all(len(x.get('answers',[]))>=2 for x in lists):raise ValueError('Lista inválida.')
    return True
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');parser.add_argument('--require-full',action='store_true');parser.add_argument('--require-600-per-category',action='store_true');parser.add_argument('--careers-only',action='store_true');parser.add_argument('--data-dir');parser.add_argument('--cache-dir');a=parser.parse_args()
    p=ROOT/'questions.json';bank=json.loads(p.read_text(encoding='utf8'));lists=json.loads((ROOT/'lists.json').read_text(encoding='utf8'))
    # Old build command may still run on Render. Explicitly explain that its quota is no longer in force.
    if a.require_full:print('AVISO: --require-full é legado; as 10.000 perguntas foram substituídas pelo banco editorial. Validando apenas a meta editorial atual.',flush=True)
    check(bank,lists,full=a.require_600_per_category)
    if a.careers_only and len(bank['career'])<1000:
        with tempfile.TemporaryDirectory(prefix='cobra-career-') as tmp:
            cache=Path(a.cache_dir or tmp);cache.mkdir(parents=True,exist_ok=True);rng=random.Random(10100)
            candidates=import_careers(Reader(a.data_dir,cache),rng,bank);rank_quota(bank['career'],candidates,CAREER_TARGET)
            # Preserve the first 277 packaged slots; only append careers. Stable ordering on repeat builds.
            rng.shuffle(candidates)
            for c in candidates:
                for key in list(c):
                    if key.startswith('_'):c.pop(key)
            bank['career'].extend(candidates);check(bank,lists)
            tmpfile=p.with_suffix('.json.tmp');tmpfile.write_text(json.dumps(bank,ensure_ascii=False,indent=1),encoding='utf8');tmpfile.replace(p)
    print(f"Banco editorial válido: {len(bank['quiz'])} perguntas, {len(bank['career'])} carreiras, {len(lists)} listas. Nenhuma pergunta gerada por importação automática.",flush=True)
if __name__=='__main__':main()
