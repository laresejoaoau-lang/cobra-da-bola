#!/usr/bin/env python3
"""Append a reviewed JSON collection of quiz entries without changing existing indices.
No automatic question generation. Full mode checks exactly 600 questions in each category.
Input entries follow questions.json / quiz schema and must have source, explanation, style.
"""
import argparse, collections as C, json, re
from pathlib import Path
from urllib.parse import urlparse
from career_import import norm, LEVELS
from expand_bank import check,quota_for
ROOT=Path(__file__).resolve().parent
STOP=set('qual quem quais de da do das dos a o os as um uma em e para pelo pela por foi era ficou conhecido conhecida jogador clube time equipe futebol campeonato conquista titulo ganhou venceu conquistou campeao final profissional carreira brasileiro brasileira mundial copa selecao atacante meia goleiro treinador com se no na nos nas ao aos que seu sua'.split())
def words(s):return set(norm(s).split())-STOP
def signature(q):return words(q['question']),{norm(a) for a in q['answers']}
def append(bank,items):
    old=list(bank['quiz']);seen={norm(q['question']) for q in old};sig=C.defaultdict(list)
    for q in old:sig[q['category']].append(signature(q))
    for q in items:
        if q.get('category') not in bank['categories'] or q.get('difficulty') not in LEVELS:raise ValueError('Categoria ou nível inválido.')
        if not all(q.get(k) for k in ['question','answers','source','explanation','style','verification','reference_date']):raise ValueError('Entrada sem campos editoriais obrigatórios.')
        if not isinstance(q['answers'],list) or not all(isinstance(a,str) and a.strip() for a in q['answers']):raise ValueError('Respostas inválidas.')
        if urlparse(q['source']).scheme!='https' or not urlparse(q['source']).netloc:raise ValueError('Fonte identificável HTTPS obrigatória.')
        text=norm(q['question']);tokens,answers=signature(q)
        if text in seen:raise ValueError('Enunciado duplicado: '+q['question'])
        for t,a in sig[q['category']]:
            if a&answers and len(t&tokens)>=3 and len(t&tokens)/max(1,min(len(t),len(tokens)))>=.8:raise ValueError('Possível duplicata semântica: '+q['question'])
        if re.search(r'\b\d{1,2}/\d{1,2}/\d{4}\b',q['question']) or re.search(r'quantos (?:gols|pontos|chutes|passes) .{0,150}(?:contra|partida|jogo)',text):raise ValueError('Pergunta de partida isolada: '+q['question'])
        q=dict(q);q.setdefault('display',q['answers'][0]);seen.add(text);sig[q['category']].append((tokens,answers));old.append(q)
    bank['quiz']=old;bank['editorial_counts']=dict(C.Counter(q['category'] for q in old));return bank

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input');p.add_argument('--apply',action='store_true');p.add_argument('--require-full',action='store_true');a=p.parse_args()
    bpath=ROOT/'questions.json';b=json.loads(bpath.read_text(encoding='utf8'));lists=json.loads((ROOT/'lists.json').read_text(encoding='utf8'));items=json.loads(Path(a.input).read_text(encoding='utf8'));b=append(b,items if isinstance(items,list) else items['quiz']);check(b,lists,full=a.require_full)
    for cat,n in b['editorial_counts'].items():print(cat,n,'/ 600')
    if a.apply:
        tmp=bpath.with_suffix('.json.tmp');tmp.write_text(json.dumps(b,ensure_ascii=False,indent=1),encoding='utf8');tmp.replace(bpath)
    else:print('Simulação: nenhum arquivo alterado.')
if __name__=='__main__':main()
