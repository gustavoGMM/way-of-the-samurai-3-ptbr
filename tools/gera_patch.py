#!/usr/bin/env python3
"""Gera o patch do instalador (ADR-006): deltas cópia/inserção no domínio DESCOMPRIMIDO, por entrada do .bra,
mais delta bruto do exe. Nada do jogo vai inteiro: só diferenças em relação ao original.

Uso: gera_patch.py --orig-dir PASTA_ORIGINAIS --novo-us US.bra --novo-gl GL.bra --novo-exe EXE --saida patch.bin
(PASTA_ORIGINAIS tem US.bra.original, GL.bra.original, WayOfTheSamurai3.exe.original)

Formato do patch (depois comprimido com bz2):
  'WOS3PTBR' u32 tamanho_json  json  fluxo_de_ops
  op: 0x00 u32 off u32 len (copia da fonte) | 0x01 u32 len bytes (insere) | 0xFF fim
"""
import argparse
import bz2
import hashlib
import json
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src', 'wos3_adotado'))
import wos3_bra as B  # noqa: E402

CH = 16


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sha_arq(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def delta(a, b):
    """Lista de ops [('c', off, len) | ('i', bytes)] que reconstrói b a partir de a."""
    idx = {}
    for q in range(0, len(a) - CH + 1, 4):
        idx.setdefault(a[q:q + CH], q)
    ops, lit, p, n = [], 0, 0, len(b)
    while p <= n - CH:
        q = idx.get(b[p:p + CH])
        if q is None:
            p += 1
            continue
        e = CH
        while b[p + e:p + e + 4096] == a[q + e:q + e + 4096] and p + e + 4096 <= n and q + e + 4096 <= len(a):
            e += 4096
        while p + e < n and q + e < len(a) and b[p + e] == a[q + e]:
            e += 1
        while p > lit and q > 0 and b[p - 1] == a[q - 1]:
            p -= 1; q -= 1; e += 1
        if p > lit:
            ops.append(('i', b[lit:p]))
        if ops and ops[-1][0] == 'c' and ops[-1][1] + ops[-1][2] == q:
            ops[-1] = ('c', ops[-1][1], ops[-1][2] + e)
        else:
            ops.append(('c', q, e))
        p += e
        lit = p
    if lit < n:
        ops.append(('i', b[lit:]))
    return ops


def codifica(ops):
    out = bytearray()
    for o in ops:
        if o[0] == 'c':
            out += struct.pack('<BII', 0, o[1], o[2])
        else:
            out += struct.pack('<BI', 1, len(o[1])) + o[1]
    out += b'\xff'
    return bytes(out)


def aplica(a, ops):
    return b''.join(a[o[1]:o[1] + o[2]] if o[0] == 'c' else o[1] for o in ops)


def entradas_alteradas(orig, novo):
    """Nomes das entradas cujo bloco difere; devolve [(nome, dados_orig, dados_novo)]."""
    res = []
    with open(orig, 'rb') as fo, open(novo, 'rb') as fn:
        _h, _e, eo = B.read_toc(fo, os.path.getsize(orig))
        _h, _e, en = B.read_toc(fn, os.path.getsize(novo))
        po = {e.name: e for e in eo}
        if [e.name for e in eo] != [e.name for e in en]:
            sys.exit('lista de arquivos do .bra mudou; não suportado')
        for e in en:
            o = po[e.name]
            fo.seek(o.off); fn.seek(e.off)
            if o.cs == e.cs and fo.read(16 + o.cs) == fn.read(16 + e.cs):
                continue
            res.append((e.name, B.read_file(fo, o), B.read_file(fn, e)))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--orig-dir', required=True)
    ap.add_argument('--novo-us', required=True)
    ap.add_argument('--novo-gl', required=True)
    ap.add_argument('--novo-exe', required=True)
    ap.add_argument('--saida', required=True)
    ap.add_argument('--versao', default='BETA 1.0')
    a = ap.parse_args()
    fluxo = bytearray()
    arquivos = []

    # exe (delta bruto)
    po = os.path.join(a.orig_dir, 'WayOfTheSamurai3.exe.original')
    o, n = open(po, 'rb').read(), open(a.novo_exe, 'rb').read()
    ops = delta(o, n)
    assert aplica(o, ops) == n
    arquivos.append({'nome': 'WayOfTheSamurai3.exe', 'tipo': 'raw', 'orig_sha': sha(o), 'novo_sha': sha(n),
                     'novo_tam': len(n), 'ops': len(fluxo)})
    fluxo += codifica(ops)
    print('exe: %d ops' % len(ops))

    for nome, novo in (('GL.bra', a.novo_gl), ('US.bra', a.novo_us)):
        orig = os.path.join(a.orig_dir, nome + '.original')
        alt = entradas_alteradas(orig, novo)
        ents = []
        for i, (en, do, dn) in enumerate(alt):
            ops = delta(do, dn)
            assert aplica(do, ops) == dn, en
            ents.append({'nome': en, 'novo_sha': sha(dn), 'ds': len(dn), 'ops': len(fluxo)})
            fluxo += codifica(ops)
            if i % 50 == 0:
                print('%s: %d/%d' % (nome, i, len(alt)), flush=True)
        arquivos.append({'nome': nome, 'tipo': 'bra', 'orig_sha': sha_arq(orig), 'entradas': ents})
        print('%s: %d entradas alteradas' % (nome, len(ents)))

    meta = json.dumps({'versao': a.versao, 'arquivos': arquivos}, ensure_ascii=True).encode()
    bruto = b'WOS3PTBR' + struct.pack('<I', len(meta)) + meta + bytes(fluxo)
    with open(a.saida, 'wb') as f:
        f.write(bz2.compress(bruto, 9))
    print('patch: %.1f MB descomprimido, %.1f MB bz2' % (len(bruto) / 1e6, os.path.getsize(a.saida) / 1e6))


if __name__ == '__main__':
    main()
