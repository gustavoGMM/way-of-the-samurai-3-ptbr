#!/usr/bin/env python3
"""Rascunho de tradução en -> pt-BR com modelo offline (ctranslate2 + opus-mt-tc-big-en-pt, ADR-004).

Entrada : JSON do corpus [{"en": ...}] (extrair_falas.py)  ou TSV 'id<TAB>texto'.
Saída   : TSV 'en<TAB>pt' (\\n e \\t escapados) + TSV de revisão com os casos suspeitos.
Regras  : traduz frase a frase (o modelo às vezes some com frases em textos longos); mantém o
          nº de linhas (\\n) do original refazendo a quebra; só caracteres que existem na fonte;
          strings com códigos (%x, [ ], < >) não são traduzidas (vão para revisão);
          o arquivo --manual (en<TAB>pt) tem precedência sobre o modelo.
"""
import argparse
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'src', 'wos3_adotado'))

SENT = re.compile(r'(?<=[.!?…])\s+(?=["\'(]?[A-Z])')
CODIGOS = re.compile(r'%|\[|\]|<|>|~c|[^\x00-\x7f\u2018\u2019\u201c\u201d\u2026]')  # códigos, cores, símbolos de botão, japonês
TROCAS = {'’': "'", '‘': "'", '“': '"', '”': '"', '«': '"', '»': '"', '–': '-', '—': '-', '…': '...',
          '\u00a0': ' ', 'º': 'o', 'ª': 'a'}


def esc(s):
    return s.replace('\\', '\\\\').replace('\n', '\\n').replace('\t', '\\t')


def unesc(s):
    return s.replace('\\n', '\n').replace('\\t', '\t')


def ler_manual(caminho):
    m = {}
    if caminho and os.path.exists(caminho):
        for linha in open(caminho, encoding='utf-8'):
            linha = linha.rstrip('\n')
            if linha.strip() and not linha.startswith('#') and '\t' in linha:
                a, b = linha.split('\t', 1)
                m[unesc(a)] = unesc(b)
    return m


def charset_fonte(us_bra):
    import wos3_bra as B
    from wos3_fonte import fonte as F
    with open(us_bra, 'rb') as f:
        _h, _e, ents = B.read_toc(f, os.path.getsize(us_bra))
        by = {e.name: e for e in ents}
        nif, db = B.read_file(f, by['US\\Font\\FontTexture.nif']), B.read_file(f, by['US\\Font\\FontDatabase.l'])
    _n, db1, _r = F.apply(nif, db)
    return {r[0] for r in F.FontDb(db1).recs}


# o modelo não conhece algumas maiúsculas acentuadas no início da palavra e devolve '?'
REPARO = [(r'\? s\b', 'Às'), (r'\? primeira\b', 'À primeira'), (r'\? timo', 'Ótimo'), (r'\? tima', 'Ótima'),
          (r'\? ltim', 'Últim'), (r'\? nfase', 'Ênfase'), (r'seq\s*\?\s*estr', 'sequestr')]


def conserta_acentos(pt, en):
    if pt.count('?') <= en.count('?'):
        return pt
    for pad, rep in REPARO:
        pt = re.sub(pad, rep, pt)
    return pt


def limpa(pt, charset, en=''):
    pt = conserta_acentos(pt, en)
    for a, b in TROCAS.items():
        pt = pt.replace(a, b)
    pt = re.sub(r'\.{4,}', '...', pt)
    pt = re.sub(r'-{2,}', '', pt)                      # lixo do modelo ("Droga----")
    pt = re.sub(r'([!?])\1{2,}', r'\1', pt)           # "?!!!" -> "?!"
    pt = re.sub(r'!{2,}(?=$|\s)', '!', pt) if '!!' not in en else pt
    pt = re.sub(r'\bPor que\?', 'Por quê?', pt)
    pt = re.sub(r'\s+', ' ', pt).strip()
    ruins = []
    out = []
    for c in pt:
        if c == '\n' or ord(c) in charset:
            out.append(c)
        else:
            d = unicodedata.normalize('NFKD', c)[0]
            if ord(d) in charset:
                out.append(d)
            else:
                ruins.append(c)
    return ''.join(out), ruins


def quebra(texto, n_linhas):
    """Divide em n_linhas equilibrando pelo nº de caracteres (só em espaços)."""
    if n_linhas <= 1:
        return texto
    pal = texto.split(' ')
    if len(pal) < n_linhas:
        return '\n'.join(pal + [''] * (n_linhas - len(pal)))
    total, alvo = len(texto), len(texto) / n_linhas
    linhas, atual = [], []
    for i, p in enumerate(pal):
        restantes = len(pal) - i
        faltam = n_linhas - len(linhas) - 1
        if atual and faltam > 0 and (len(' '.join(atual + [p])) > alvo * (len(linhas) + 1) - sum(len(x) for x in linhas) - len(linhas) * 0 + 1 and restantes > faltam):
            linhas.append(' '.join(atual))
            atual = []
        atual.append(p)
    linhas.append(' '.join(atual))
    while len(linhas) < n_linhas:
        linhas.append('')
    return '\n'.join(linhas)


def ruim(en, pt):
    """Heurística de saída defeituosa (repetição, tamanho absurdo, sobra de marcador)."""
    if not pt.strip() or '⁇' in pt or '>>' in pt:
        return True
    pal = re.findall(r'\w+', pt.lower())
    if any(pal[i] == pal[i + 1] and len(pal[i]) > 2 for i in range(len(pal) - 1)):
        return True
    if len(pal) >= 6 and len(set(pal)) < 0.5 * len(pal):
        return True
    ne = len(re.findall(r'\w+', en))
    if ne >= 3 and not 0.4 * ne <= len(pal) <= 2.6 * ne + 2:
        return True
    return False


class MT:
    def __init__(self, modelo, spm_dir, threads=2):
        import ctranslate2
        import sentencepiece
        self.tr = ctranslate2.Translator(modelo, device='cpu', inter_threads=1, intra_threads=threads,
                                         compute_type='int8')
        self.s = sentencepiece.SentencePieceProcessor(model_file=os.path.join(spm_dir, 'source.spm'))
        self.t = sentencepiece.SentencePieceProcessor(model_file=os.path.join(spm_dir, 'target.spm'))

    def __call__(self, frases, forte=False, bs=48):
        ordem = sorted(range(len(frases)), key=lambda i: len(frases[i]))
        out = [None] * len(frases)
        for k in range(0, len(ordem), bs):
            idx = ordem[k:k + bs]
            lote = [['>>pob<<'] + self.s.encode(frases[i], out_type=str) for i in idx]
            kw = dict(beam_size=5, repetition_penalty=1.3, no_repeat_ngram_size=2) if forte else \
                dict(beam_size=2, repetition_penalty=1.15, no_repeat_ngram_size=4)
            r = self.tr.translate_batch(lote, max_decoding_length=min(200, int(max(len(x) for x in lote) * 2.0) + 6), **kw)
            for i, x in zip(idx, r):
                out[i] = self.t.decode(x.hypotheses[0])
        return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--corpus', required=True)
    ap.add_argument('--saida', required=True)
    ap.add_argument('--revisao', required=True)
    ap.add_argument('--modelo', default='/tmp/mt/ct2')
    ap.add_argument('--spm', default='/tmp/mt/hf')
    ap.add_argument('--us-bra', required=True, help='US.bra original (para a lista de glifos da fonte)')
    ap.add_argument('--manual')
    ap.add_argument('--limite', type=int)
    a = ap.parse_args()
    corpus = json.load(open(a.corpus, encoding='utf-8'))
    textos = [x['en'] if isinstance(x, dict) else x for x in corpus][:a.limite]
    charset = charset_fonte(a.us_bra)
    manual = ler_manual(a.manual)
    mt = MT(a.modelo, a.spm)
    # 1) segmenta
    plano, seg_de = [], {}
    for s in textos:
        if s in manual or CODIGOS.search(s):
            continue
        logico = re.sub(r'\s+', ' ', s.replace('\n', ' ')).strip()
        segs = [x for x in SENT.split(logico) if x]
        seg_de[s] = segs
        plano += segs
    unicos = sorted(set(plano))
    sys.stderr.write('%d textos, %d segmentos únicos\n' % (len(textos), len(unicos)))
    cache = a.saida + '.cache.json'
    if os.path.exists(cache):
        tr = json.load(open(cache, encoding='utf-8'))
    else:
        tr = dict(zip(unicos, mt(unicos)))
        json.dump(tr, open(cache, 'w', encoding='utf-8'), ensure_ascii=False)
    # 2) segundas chances para saídas ruins
    maus = [x for x in unicos if ruim(x, tr[x])]
    if maus:
        for x, y in zip(maus, mt(maus, forte=True)):
            tr[x] = y
    maus2 = {x for x in maus if ruim(x, tr[x])}
    # 3) monta
    res, rev = {}, []
    for s in textos:
        if s in manual:
            res[s] = manual[s]
            continue
        if s not in seg_de:
            rev.append((s, '', 'codigo'))
            continue
        pt = ' '.join(tr[x] for x in seg_de[s])
        pt, ruins = limpa(pt, charset, s)
        pt = quebra(pt, s.count('\n') + 1)
        motivos = []
        if '?' in pt.replace('?!', '').replace('?\n', '') and pt.count('?') > s.count('?'):
            motivos.append('interrogacao_suspeita')
        if any(x in maus2 for x in seg_de[s]):
            motivos.append('saida_suspeita')
        if ruins:
            motivos.append('sem_glifo:' + ''.join(sorted(set(ruins))))
        if max(len(l) for l in pt.split('\n')) > max(60, 1.5 * max(len(l) for l in s.split('\n'))):
            motivos.append('linha_longa')
        res[s] = pt
        if motivos:
            rev.append((s, pt, ','.join(motivos)))
    with open(a.saida, 'w', encoding='utf-8') as f:
        for s, pt in res.items():
            if s != pt:
                f.write(esc(s) + '\t' + esc(pt) + '\n')
    with open(a.revisao, 'w', encoding='utf-8') as f:
        for s, pt, m in rev:
            f.write('%s\t%s\t%s\n' % (m, esc(s), esc(pt)))
    sys.stderr.write('traduzidos %d | para revisão %d\n' % (len(res), len(rev)))


if __name__ == '__main__':
    main()
