#!/usr/bin/env python3
"""Extrai as falas únicas (inglês) de US\\Transition\\As*.l para um JSON de corpus (fora do git).

Uso: extrair_falas.py --us-bra US.bra.original --saida games/wos3/corpus/falas_en.json
Saída: lista [{"en": texto, "n": ocorrências, "arq": [até 3 arquivos]}] ordenada por n desc.
Só texto com letras latinas; strings japonesas ficam de fora. Somente leitura.
"""
import argparse
import collections
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'src', 'wos3_adotado'))
import wos3_bra as B  # noqa: E402
from wos3_ai import blob as AI  # noqa: E402

TRANS = 'US\\Transition\\'
FORA = {TRANS + 'DefinitionToseiString.l', TRANS + 'AsPackFile.l'}  # o pack repete os individuais


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--us-bra', required=True)
    ap.add_argument('--saida', required=True)
    a = ap.parse_args()
    cont, onde = collections.Counter(), collections.defaultdict(list)
    with open(a.us_bra, 'rb') as f:
        _h, _e, ents = B.read_toc(f, os.path.getsize(a.us_bra))
        for e in ents:
            if not e.name.startswith(TRANS) or e.name in FORA:
                continue
            for s in AI.Blob(B.read_file(f, e)).strings:
                if re.search('[A-Za-z]', s):
                    cont[s] += 1
                    if len(onde[s]) < 3:
                        onde[s].append(e.name.split('\\')[-1])
    out = [{'en': s, 'n': n, 'arq': onde[s]} for s, n in cont.most_common()]
    os.makedirs(os.path.dirname(os.path.abspath(a.saida)), exist_ok=True)
    with open(a.saida, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False)
    print(len(out), 'textos únicos;', sum(cont.values()), 'ocorrências;', sum(len(s) for s in cont), 'caracteres únicos')


if __name__ == '__main__':
    main()
