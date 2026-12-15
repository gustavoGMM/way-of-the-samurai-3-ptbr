#!/usr/bin/env python3
"""Pós-edição do rascunho de tradução automática (ADR-004): conserta acentos perdidos e remove repetições.

Uso:
  python3 tools/posedicao_mt.py falas  ENTRADA.tsv SAIDA.tsv     # en<TAB>pt (\\n escapado)
O modelo costuma (a) devolver '?' no lugar de maiúsculas acentuadas e (b) repetir a frase em textos
curtos ("Fui derrotado... fui derrotado."). Aqui só se apaga o que for repetição; nada é inventado.
"""
import difflib
import re
import sys

REPARO = [(r'\? s\b', 'Às'), (r'\? primeira\b', 'À primeira'), (r'\? timo', 'Ótimo'), (r'\? tima', 'Ótima'),
          (r'\? ltim', 'Últim'), (r'\? nfase', 'Ênfase'), (r'seq\s*\?\s*estr', 'sequestr'),
          (r'\? nico', 'Único'), (r'\? nica', 'Única'), (r'\? ', 'É ')]
FIM = re.compile(r'([.,!?…;:]+)(\s+|(?:\\n)+)')


def norm(s):
    return re.sub(r'[^\w]+', ' ', s.lower()).strip()


def reparo(pt, en):
    if pt.count('?') <= en.count('?'):
        return pt
    for pad, rep in REPARO[:-1]:
        pt = re.sub(pad, rep, pt)
    return pt


def tem_repeticao(en):
    seg = [norm(x) for x in FIM.split(en) if norm(x)]
    return len(seg) != len(set(seg))


def desduplica(pt, en):
    """Apaga segmentos (entre sinais de pontuação) que repetem o anterior, se o original não repete."""
    if tem_repeticao(en) or '\\n' in pt or '\n' in pt:
        return pt  # com quebras de linha o nº de linhas tem de ficar igual: não mexe
    partes = re.split(r'((?:[.,!?…;:]+(?:\s+|(?:\\n)+)?)|(?:\\n)+)', pt)
    # partes = [texto, sep, texto, sep, ...]
    textos = partes[0::2]
    seps = partes[1::2] + ['']
    saida_t, saida_s = [], []
    for k, (t, s) in enumerate(zip(textos, seps)):
        n = norm(t)
        if saida_t and n and len(n) > 3:
            ant = norm(saida_t[-1])
            if n == ant or (len(n) > 10 and difflib.SequenceMatcher(None, n, ant).ratio() > 0.8):
                # mantém o separador final mais forte (o do segmento repetido), descarta o texto
                if k == len(textos) - 1 and s.strip():
                    saida_s[-1] = s  # o repetido era o último: herda a pontuação final
                continue
        saida_t.append(t)
        saida_s.append(s)
    out = ''.join(a + b for a, b in zip(saida_t, saida_s))
    # fecha com a pontuação do original quando o que sobrou terminou em vírgula/ponto de reticências torto
    return out


def casa_pontuacao_final(pt, en):
    fim_en = re.search(r'[.!?…]+$', en.strip())
    if fim_en and fim_en.group(0) not in ('.', '!', '?', '...', '!!', '?!', '!?', '!!!', '…', '?!!', '!?!'):
        fim_en = None
    fim_pt = re.search(r'[.,;:!?…]+$', pt.strip())
    if fim_en and fim_pt and fim_pt.group(0) != fim_en.group(0) and len(pt.strip()) < 40:
        return pt.strip()[:fim_pt.start()] + fim_en.group(0)
    return pt


def main():
    modo, ent, sai = sys.argv[1:4]
    assert modo == 'falas'
    n = 0
    with open(ent, encoding='utf-8') as f, open(sai, 'w', encoding='utf-8') as g:
        for linha in f:
            linha = linha.rstrip('\n')
            if '\t' not in linha:
                continue
            en, pt = linha.split('\t', 1)
            novo = casa_pontuacao_final(desduplica(reparo(pt, en), en).rstrip(' '), en)
            if novo != pt:
                n += 1
            g.write(en + '\t' + novo + '\n')
    print('linhas alteradas:', n)


if __name__ == '__main__':
    main()
