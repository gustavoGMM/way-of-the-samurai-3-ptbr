#!/usr/bin/env python3
"""Corrige restos de inglês/termos inconsistentes na tradução automática (aplica em TSV en<TAB>pt ou CSV)."""
import csv
import re
import sys

SUBS = [
    (r'os "Basics"', 'o "Básico"'), (r'"Basics"', '"Básico"'), (r'"Weapons"', '"Armas"'),
    (r'"Parry"', '"Aparar"'), (r'"Strong Attack"', '"Ataque Forte"'),
    (r'\b[Aa]taques Blunt\b', lambda m: m.group(0)[:-5] + 'contundentes'),
    (r'\b([Aa])taque Blunt\b', lambda m: m.group(1) + 'taque Contundente'),
    (r'\bBlunt\b', 'Contundente'),
    (r'"Pulling"', '"Puxar"'), (r'"Pushing"', '"Empurrar"'), (r'"Targets"', '"Alvos"'), (r'"Kicking"', '"Chutes"'),
    (r'"Parrying"', '"Aparar"'), (r'"Fighting"', '"Luta"'), (r'"Switching Targets"', '"Mudar de Alvo"'),
    (r'"Skills Matched"', '"Hab. Compatíveis"'), (r'"Skills Learned"', '"Hab. Aprendidas"'), (r'"Skills"', '"Habilidades"'),
    (r'"Apologizing"', '"Pedir Desculpas"'), (r'Pare se for embora!', 'Pare com isso!'),
    (r'Glimpse of Death', 'Vislumbre da Morte'), (r'Instant Kills?', 'Morte Instantânea'), (r'Chain Kill', 'Morte em Cadeia'),
]


def corrige(s):
    for a, b in SUBS:
        s = re.sub(a, b, s)
    return s


if __name__ == '__main__':
    ent, sai = sys.argv[1:3]
    n = 0
    if ent.endswith('.csv'):
        rows = list(csv.reader(open(ent, encoding='utf-8-sig', newline='')))
        for r in rows[1:]:
            novo = corrige(r[1]); n += novo != r[1]; r[1] = novo
        csv.writer(open(sai, 'w', encoding='utf-8-sig', newline='')).writerows(rows)
    else:
        with open(ent, encoding='utf-8') as f, open(sai, 'w', encoding='utf-8') as g:
            for l in f:
                l = l.rstrip('\n')
                if '\t' in l:
                    en, pt = l.split('\t', 1); novo = corrige(pt); n += novo != pt; l = en + '\t' + novo
                g.write(l + '\n')
    print('alteradas', n)
