#!/usr/bin/env python3
"""Reequilibra as quebras de linha (\\n) das falas pt-BR: evita linha terminando em artigo/preposição
("... Os" / "jovens não entendem a") e linhas muito desiguais. Mantém o número de linhas.

uso: requebra_falas.py ENTRADA.tsv SAIDA.tsv   (en<TAB>pt, com \\n escapado)
"""
import re
import sys
from functools import lru_cache

FUNC = set('o a os as um uma uns umas de da do das dos em na no nas nos e ou que se com por para pra ao aos à às '
           'meu minha meus minhas seu sua seus suas nosso nossa não nem mas como mais já só até sem sob sobre '
           'é foi vou vai são está estão eu você ele ela nós eles elas me te lhe lhes nos isso este esta esse essa'.split())
ESPECIAL = re.compile(r'%|[\[\]⑥①-⑭▼▲]|~')


def divide(palavras, k, limite=10**9):
    n = len(palavras)
    L = lambda i, j: len(' '.join(palavras[i:j]))

    @lru_cache(None)
    def best(i, r):
        if r == 1:
            return (L(i, n), float(L(i, n) ** 2), ()) if L(i, n) <= limite else None
        out = None
        for j in range(i + 1, n - r + 2):
            sub = best(j, r - 1)
            if sub is None:
                continue
            m, c, cuts = sub
            w = L(i, j)
            if w > limite:
                continue
            ult = palavras[j - 1].lower().strip('.,!?…;:"“”')
            pen = 0.0
            if ult in FUNC and not re.search(r'[.,!?…;:]$', palavras[j - 1]):
                pen += 400
            if re.search(r'[.!?…]$', palavras[j - 1]):
                pen -= 250
            elif re.search(r'[,;:]$', palavras[j - 1]):
                pen -= 80
            cand = (0, c + w * w + pen, (j,) + cuts)
            if out is None or cand[1] < out[1]:
                out = cand
        return out
    r = best(0, k)
    return r[2] if r else None


def requebra(pt, k):
    palavras = pt.replace('\\n', ' ').split()
    if len(palavras) < k:
        return pt
    lim = max(34, max(len(l) for l in pt.split('\\n'))) + 2
    cuts = divide(tuple(palavras), k, lim) or divide(tuple(palavras), k)
    linhas, ini = [], 0
    for j in cuts + (len(palavras),):
        linhas.append(' '.join(palavras[ini:j])); ini = j
    return '\\n'.join(linhas)


def ruim(linhas):
    for l in linhas[:-1]:
        p = l.split()
        if p and p[-1].lower().strip('.,!?…;:"“”') in FUNC and not re.search(r'[.,!?…;:]$', p[-1]):
            return True
    return False


def main(ent, sai):
    n = mud = 0
    with open(ent, encoding='utf-8') as f, open(sai, 'w', encoding='utf-8') as g:
        for lin in f:
            lin = lin.rstrip('\n')
            if '\t' not in lin:
                g.write(lin + '\n'); continue
            en, pt = lin.split('\t', 1)
            ls = pt.split('\\n')
            if len(ls) >= 2 and not ESPECIAL.search(pt) and en.count('\\n') == len(ls) - 1:
                n += 1
                tot = len(' '.join(pt.replace('\\n', ' ').split()))
                k = min(4, max(len(ls), -(-tot // 33)))  # linha longa vira mais uma linha (caixa mostra até 4)
                novo = requebra(pt, k)
                if (ruim(ls) or max(map(len, ls)) > 34) and novo != pt:
                    pt = novo; mud += 1
            g.write(en + '\t' + pt + '\n')
    print('multi-linha:', n, 'reequilibradas:', mud)


if __name__ == '__main__':
    main(*sys.argv[1:3])
