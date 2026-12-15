#!/usr/bin/env python3
"""Retraduz, como frase inteira, as falas de cena (.sx) que o autor quebrou em várias linhas.

O rascunho antigo traduziu cada linha solta ("War breeds war, fields are rampaged, " / "and hearts
are in confusion.") e saiu truncado ou repetido. Aqui: junta as linhas de um bloco, traduz a frase
inteira (ctranslate2, ADR-004) e refaz a divisão no MESMO número de linhas.

Uso (python do venv com ctranslate2):
  python tools/retraduz_blocos_sx.py --us-bra US.bra.original --csv sx_pt.csv --saida sx_pt2.csv \
      [--manual blocos_manual.tsv]
--manual: en_junto<TAB>pt_junto (\\n entre linhas = quebra exata; sem \\n, divide sozinho).
"""
import argparse
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mt_traduzir as M  # noqa: E402

TERMINA = re.compile(r'[.!?"”)\]]\s*$')
COMECA_MINUSCULA = re.compile(r'^\W*[a-z]')
MARCAS = re.compile(r'~|\^|\[|%|<|>|\n')


def blocos(rows):
    """Índices de linhas consecutivas que formam uma só frase (mais de uma linha)."""
    out, cur = [], []
    for i, (o, _t) in enumerate(rows):
        cur.append(i)
        prox = rows[i + 1][0] if i + 1 < len(rows) else ''
        fim = TERMINA.search(o.strip()) and not COMECA_MINUSCULA.match(prox.strip())
        if fim or i + 1 == len(rows):
            if len(cur) > 1:
                out.append(cur)
            cur = []
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--us-bra', required=True)
    ap.add_argument('--csv', required=True)
    ap.add_argument('--saida', required=True)
    ap.add_argument('--manual')
    ap.add_argument('--modelo', default='/tmp/mt/ct2')
    ap.add_argument('--spm', default='/tmp/mt/hf')
    a = ap.parse_args()
    with open(a.csv, encoding='utf-8-sig', newline='') as f:
        rows = [list(r) for r in csv.reader(f)][1:]
    manual = M.ler_manual(a.manual)
    charset = M.charset_fonte(a.us_bra)
    mt = M.MT(a.modelo, a.spm)
    alvo = [b for b in blocos(rows) if not any(MARCAS.search(rows[i][0]) for i in b)]
    juntos = [re.sub(r'\s+', ' ', ' '.join(rows[i][0].strip() for i in b)) for b in alvo]
    pedir = [j for j in juntos if j not in manual]
    tr = dict(zip(pedir, mt(pedir, forte=True)))
    mudou = 0
    for b, j in zip(alvo, juntos):
        if j in manual:
            pt = manual[j]
        else:
            pt, _ruins = M.limpa(tr[j], charset, j)
        linhas = pt.split('\n') if '\n' in pt else M.quebra(pt, len(b)).split('\n')
        if len(linhas) != len(b):
            linhas = M.quebra(' '.join(linhas), len(b)).split('\n')
        for i, l in zip(b, linhas):
            rows[i][1] = l.strip()
        mudou += len(b)
    with open(a.saida, 'w', encoding='utf-8-sig', newline='') as g:
        w = csv.writer(g)
        w.writerow(['original', 'traducao'])
        w.writerows(rows)
    print('blocos:', len(alvo), 'linhas alteradas:', mudou)
    with open(a.saida + '.blocos.txt', 'w', encoding='utf-8') as g:
        for b, j in zip(alvo, juntos):
            g.write('EN: %s\n' % j)
            g.write('PT: %s\n\n' % ' | '.join(rows[i][1] for i in b))


if __name__ == '__main__':
    main()
