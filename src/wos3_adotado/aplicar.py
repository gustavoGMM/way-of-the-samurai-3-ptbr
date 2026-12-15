#!/usr/bin/env python3
"""aplicar.py - aplica a traducao ao jogo (Way of the Samurai 3).

Coloque na MESMA pasta do jogo (onde esta o US.bra): aplicar.py, wos3_bra.py, wos3_sx.py
e o arquivo traducao_falas.csv (colunas: original, traducao).

  python aplicar.py              cria US.bra traduzido (1a vez: guarda o original em US.bra.original)
  python aplicar.py --restaurar  volta o US.bra original
O jogo original NUNCA e lido do US.bra ja traduzido: sempre parte de US.bra.original.
"""
import csv
import os
import shutil
import struct
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import wos3_bra as B  # noqa: E402
import wos3_sx as S  # noqa: E402

BRA = 'US.bra'
ORIG = 'US.bra.original'
NOVO = 'US.bra.novo'
CSV = 'traducao_falas.csv'


def ler_traducoes(caminho):
    m = {}
    with open(caminho, newline='', encoding='utf-8-sig') as g:
        for r in csv.DictReader(g):
            t = (r.get('traducao') or '').replace('\r\n', '~n').replace('\n', '~n').strip('\r')
            if t.strip():
                m[r['original']] = t
    return m


def codigos_da_fonte(f, ents):
    for e in ents:
        if e.name.lower().endswith('fontdatabase.l'):
            d = B.read_file(f, e)
            n = (len(d) - 8) // 8
            return {struct.unpack('<H', d[8 + 8 * i:10 + 8 * i])[0] for i in range(n)}
    return None


def main():
    os.chdir(AQUI)
    if '--restaurar' in sys.argv:
        if not os.path.exists(ORIG):
            sys.exit('Nao achei %s. Nada a restaurar.' % ORIG)
        shutil.copyfile(ORIG, BRA)
        print('US.bra original restaurado.')
        return
    if not os.path.exists(BRA):
        sys.exit('Nao achei %s nesta pasta. Coloque aplicar.py na pasta do jogo.' % BRA)
    if not os.path.exists(CSV):
        sys.exit('Nao achei %s nesta pasta.' % CSV)
    if not os.path.exists(ORIG):
        print('Guardando o original em', ORIG, '(so na primeira vez, pode demorar)...')
        shutil.copyfile(BRA, ORIG)

    trad = ler_traducoes(CSV)
    print('Traducoes lidas:', len(trad))
    size = os.path.getsize(ORIG)
    repl, usadas, avisos = {}, set(), []
    with open(ORIG, 'rb') as f:
        _, _, ents = B.read_toc(f, size)
        fonte = codigos_da_fonte(f, ents)
        for e in ents:
            if not e.name.lower().endswith('.sx'):
                continue
            b = B.read_file(f, e)
            toks = S.parse(b)
            cn = S.call_names(toks)
            subs = {}
            for i, t in enumerate(toks):
                if t.op == 0x22 and cn.get(i) in S.FUNCOES_TEXTO and t.text in trad:
                    novo = trad[t.text]
                    subs[i] = novo
                    usadas.add(t.text)
                    if novo.count('~n') != t.text.count('~n'):
                        avisos.append('quebras de linha (~n) diferentes: %r' % t.text[:50])
            if subs:
                repl[e.name] = S.build(b, toks, S.make_new_tokens(toks, subs))
    nao = [k for k in trad if k not in usadas]
    if nao:
        print('Aviso: %d textos do CSV nao foram achados nos scripts (ex.: %r)' % (len(nao), nao[0][:50]))
    if fonte is not None:
        faltam = sorted({c for t in trad.values() for c in t if ord(c) not in fonte and c not in '\n\r'})
        if faltam:
            print('Aviso: caracteres que a fonte do jogo NAO tem:', ' '.join(faltam))
    for a in sorted(set(avisos))[:10]:
        print('Aviso:', a)
    print('Scripts alterados:', len(repl))
    if not repl:
        sys.exit('Nada pra aplicar.')

    try:
        B.pack(ORIG, repl, NOVO)
        n = B.verify(NOVO, repl)
    except Exception as ex:
        if os.path.exists(NOVO):
            os.remove(NOVO)
        sys.exit('ERRO, o US.bra nao foi alterado: %s' % ex)
    os.replace(NOVO, BRA)
    print('Pronto! US.bra atualizado (%d arquivos conferidos). Abra o jogo pelo Steam.' % n)
    print('Pra voltar ao original: python aplicar.py --restaurar')


if __name__ == '__main__':
    main()
