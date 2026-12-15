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


ESPACO = 10


def carrega(caminho):
    raw = open(caminho, 'rb').read()
    n = struct.unpack_from('<H', raw, 0)[0]
    W = {struct.unpack_from('<4H', raw, 8 + 8 * i)[0]: struct.unpack_from('<4H', raw, 8 + 8 * i)[3] for i in range(n)}
    W[0x20] = ESPACO  # o build estreita o espaço (build_fonte --espaco)
    return W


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


FIM = re.compile(r'[.!?…"”»]$')


ABREV = {'Sr.', 'Sra.', 'Srta.', 'Dr.', 'Dra.', 'Mr.', 'Mrs.', 'St.', 'Sto.', 'Sta.'}
FIMF = re.compile(r'[.!?…]+["”»\')]*$')


def frases(pal):
    """Divide as palavras em frases (fim em . ! ? … e próxima palavra começando em maiúscula/aspas/dígito)."""
    out, cur = [], []
    for i, w in enumerate(pal):
        cur.append(w)
        if FIMF.search(w) and w not in ABREV and i + 1 < len(pal) and re.match(r'[A-ZÁÉÍÓÚÂÊÔÃÕÇ"“«¿¡0-9]', pal[i + 1]):
            out.append(' '.join(cur)); cur = []
    if cur:
        out.append(' '.join(cur))
    return out


def quebra(W, texto, lim, sep='\n', k_en=1):
    """Refaz as quebras pela largura em pixels, com no máximo K linhas (K = 2 se o original tinha 1 linha,
    senão 3; o motor já quebra sozinho as falas de 1 linha). Listas de opções (3+ linhas, cada uma terminando
    em pontuação e cabendo) ficam como estão. Devolve None se não couber em K linhas."""
    linhas = texto.split('\n')
    if len(linhas) >= 2 and all(FIM.search(l.strip()) and lag(W, l) <= lim + 60 for l in linhas):
        return sep.join(linhas)
    pal = ' '.join(linhas).split()
    if not pal:
        return sep.join(linhas)
    fr = frases(pal)
    # Regra do dono: uma frase por linha (opções de resposta uma embaixo da outra; frase nunca invade a linha da outra)
    if 2 <= len(fr) <= (4 if k_en >= 4 else 3) and all(lag(W, f) <= lim + 20 for f in fr) \
            and (k_en >= 2 or lag(W, ' '.join(pal)) > 0.5 * lim):
        return sep.join(fr)
    K = 2 if k_en <= 1 else min(4, max(3, k_en)) if k_en >= 4 else 3
    tot = lag(W, ' '.join(pal))
    kmin = min(k_en, K, len(pal), 2)  # prefere 2 linhas: a caixa mostra ~2 por vez e rola o resto
    if tot <= 0.5 * lim:
        kmin = 1
    for k in range(max(kmin, -(-tot // lim)), K + 1):
        cuts = divide(W, tuple(pal), k, lim)
        if cuts is not None:
            out, ini = [], 0
            for j in cuts + (len(pal),):
                out.append(' '.join(pal[ini:j])); ini = j
            return sep.join(out)
    return None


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
            simples = not re.search(r'~n~n|^~n|~n$|\n\n|^\n|\n$', pt)
            if ESPECIAL.search(pt.replace('~n', '')) or not simples:
                out.append(r); continue
            tot += 1
            real = '\n' in pt  # SetSelif usa \n real; legendas usam ~n: a saída mantém o mesmo separador
            novo = quebra(W, pt.replace('~n', '\n'), lim, '\n' if real else '~n', en.count('~n') + en.count('\n') + 1)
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
                novo = quebra(W, pt.replace('\\n', '\n'), lim, '\\n', en.count('\\n') + 1)
                if novo is None:
                    nao.append(pt); g.write(lin + '\n'); continue
                if novo != pt:
                    mud += 1; pt = novo
                g.write(en + '\t' + pt + '\n')
    print('falas:', tot, 'alteradas:', mud, 'não cabem em 4 linhas:', len(nao))
    open(sai + '.nao_cabem.txt', 'w', encoding='utf-8').write('\n'.join(nao))


if __name__ == '__main__':
    main()
