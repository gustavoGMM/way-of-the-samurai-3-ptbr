#!/usr/bin/env python3
"""Pós-edição do CSV de falas de cena: desduplica/repara (posedicao_mt) e aplica correções manuais.

Uso: python3 tools/pos_sx.py ENTRADA.csv SAIDA.csv [correcoes.tsv]
correcoes.tsv: original<TAB>traducao (\\n = quebra real; '~n' fica como está). Vale por texto exato.
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import posedicao_mt as P  # noqa: E402


def main():
    ent, sai = sys.argv[1:3]
    over = {}
    if len(sys.argv) > 3:
        for l in open(sys.argv[3], encoding='utf-8'):
            l = l.rstrip('\n')
            if '\t' in l:
                a, b = l.split('\t', 1)
                over[a.replace('\\n', '\n')] = b.replace('\\n', '\n')
    with open(ent, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    hdr, rows = rows[0], rows[1:]
    for r in rows:
        o, t = r
        if '~n' not in t and '\n' not in t:
            t = P.casa_pontuacao_final(P.desduplica(P.reparo(t, o), o).rstrip(' '), o)
        r[1] = over.get(o, t)
    nao = [k for k in over if k not in {r[0] for r in rows}]
    ruins = [(o, t) for o, t in rows if o.count('~n') != t.count('~n') or o.count('\n') != t.count('\n')]
    with open(sai, 'w', encoding='utf-8-sig', newline='') as g:
        w = csv.writer(g)
        w.writerow(hdr)
        w.writerows(rows)
    print('linhas:', len(rows), '| correções sem alvo:', len(nao), '| quebras diferentes:', len(ruins))
    for o, t in ruins[:10]:
        print('  ', repr(o)[:60], '->', repr(t)[:60])


if __name__ == '__main__':
    main()
