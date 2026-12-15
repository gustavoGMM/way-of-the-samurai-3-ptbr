#!/usr/bin/env python3
"""Reequilibra quebras de linha das falas medindo a largura REAL dos glifos (FontDatabase.l).

uso: requebra_px.py FONTDB.l ENTRADA.tsv SAIDA.tsv LARGURA [--sx]
  ENTRADA/SAIDA: en<TAB>pt (\\n escapado) ou, com --sx, CSV original,traducao com ~n.
Cada fala vira o menor número de linhas (até 4) em que nenhuma linha passa de LARGURA (px do atlas),
com linhas equilibradas, sem terminar em artigo/preposição e preferindo quebrar após pontuação.
Falas com códigos (% ~ ícones de botão) não são tocadas. Imprime as que não cabem em 4 linhas.
"""
import csv
import re
import struct
import sys
from functools import lru_cache

FUNC = set('o a os as um uma uns umas de da do das dos em na no nas nos e ou que se com por para pra ao aos à às '
           'meu minha meus minhas seu sua seus suas nosso nossa não nem mas como mais já só até sem sob sobre '
           'é foi vou vai são está estão eu você ele ela nós eles elas me te lhe lhes isso este esta esse essa'.split())
ESPECIAL = re.compile(r'%|~|[①-⑭▼▲▶◀↵]|\^')


def carrega(caminho):
    raw = open(caminho, 'rb').read()
    n = struct.unpack_from('<H', raw, 0)[0]
    return {struct.unpack_from('<4H', raw, 8 + 8 * i)[0]: struct.unpack_from('<4H', raw, 8 + 8 * i)[3] for i in range(n)}


def lag(W, s):
    return sum(W.get(ord(c), 12) for c in s)


def divide(W, palavras, k, lim):
    n = len(palavras)

    @lru_cache(None)
    def L(i, j):
        return lag(W, ' '.join(palavras[i:j]))

    @lru_cache(None)
    def best(i, r):
        if r == 1:
            return (float(L(i, n) ** 2), ()) if L(i, n) <= lim else None
        out = None
        for j in range(i + 1, n - r + 2):
            sub = best(j, r - 1)
            w = L(i, j)
            if sub is None or w > lim:
                continue
            p = palavras[j - 1]
            ult = p.lower().strip('.,!?…;:"“”')
            pen = 0.0
            if ult in FUNC and not re.search(r'[.,!?…;:]$', p):
                pen += 40000
            if re.search(r'[.!?…]$', p):
                pen -= 6000
            elif re.search(r'[,;:]$', p):
                pen -= 2000
            c = sub[0] + w * w + pen
            if out is None or c < out[0]:
                out = (c, (j,) + sub[1])
        return out
    r = best(0, k)
    return r[1] if r else None


def _segmento(W, palavras, kmin, lim):
    tot = lag(W, ' '.join(palavras))
    if tot <= 0.5 * lim:
        kmin = 1  # fala curta: uma linha só
    kmin = min(kmin, len(palavras))
    for k in range(max(kmin, -(-tot // lim)), 5):
        cuts = divide(W, tuple(palavras), k, lim)
        if cuts is not None:
            linhas, ini = [], 0
            for j in cuts + (len(palavras),):
                linhas.append(' '.join(palavras[ini:j])); ini = j
            return linhas
    return None


FIM = re.compile(r'[.!?…"”»]$')


def quebra(W, texto, lim, sep='\n'):
    """Quebras que terminam em pontuação final são estruturais (opções de menu, falas separadas) e ficam;
    as demais são refeitas pela largura em pixels."""
    linhas = texto.split('\n')
    segs, cur = [], []
    for l in linhas:
        cur.append(l)
        if FIM.search(l.strip()):
            segs.append(cur); cur = []
    if cur:
        segs.append(cur)
    saida = []
    for sg in segs:
        pal = ' '.join(sg).split()
        if not pal:
            continue
        r = _segmento(W, pal, len(sg), lim)
        if r is None:
            return None
        saida += r
    if len(saida) > 4 and len(linhas) <= 4:
        return None
    return sep.join(saida)


def main():
    a = sys.argv[1:]
    sx = '--sx' in a
    a = [x for x in a if x != '--sx']
    W = carrega(a[0]); ent, sai, lim = a[1], a[2], int(a[3])
    nao, mud, tot = [], 0, 0
    if sx:
        rows = list(csv.reader(open(ent, encoding='utf-8-sig', newline='')))
        out = [rows[0]]
        for r in rows[1:]:
            en, pt = r[0], r[1]
            simples = '~n' not in pt or not re.search(r'~n~n|^~n|~n$', pt)
            if ESPECIAL.search(pt.replace('~n', '')) or not simples:
                out.append(r); continue
            tot += 1
            novo = quebra(W, pt.replace('~n', '\n'), lim, '~n')
            if novo is None:
                nao.append(pt.replace('~n', '|')); out.append(r); continue
            if novo != pt:
                mud += 1; r = [en, novo] + r[2:]
            out.append(r)
        with open(sai, 'w', encoding='utf-8-sig', newline='') as f:
            csv.writer(f).writerows(out)
    else:
        with open(ent, encoding='utf-8') as f, open(sai, 'w', encoding='utf-8') as g:
            for lin in f:
                lin = lin.rstrip('\n')
                if '\t' not in lin:
                    g.write(lin + '\n'); continue
                en, pt = lin.split('\t', 1)
                if ESPECIAL.search(pt.replace('\\n', ' ')):
                    g.write(lin + '\n'); continue
                tot += 1
                novo = quebra(W, pt.replace('\\n', '\n'), lim, '\\n')
                if novo is None:
                    nao.append(pt); g.write(lin + '\n'); continue
                if novo != pt:
                    mud += 1; pt = novo
                g.write(en + '\t' + pt + '\n')
    print('falas:', tot, 'alteradas:', mud, 'não cabem em 4 linhas:', len(nao))
    open(sai + '.nao_cabem.txt', 'w', encoding='utf-8').write('\n'.join(nao))


if __name__ == '__main__':
    main()
