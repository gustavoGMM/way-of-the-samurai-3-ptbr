#!/usr/bin/env python3
"""wos3_bra.py - ler e reconstruir arquivos .bra (formato PDA) de Way of the Samurai 3.

Estrutura:
  0x00  'PDA\\0', versao (2), offset_da_lista, quantidade_de_arquivos
  0x10  blocos: [descomprimido u32][comprimido u32][0][6] + dados deflate (sem cabecalho zlib)
  ...   lista de arquivos no fim: por arquivo
        [0 u32][0 u32][comprimido u32][descomprimido u32][tam_nome u16][0x21 u16][offset u32][nome]
"""
import os
import struct
import zlib


class Entry:
    def __init__(self, name, cs, ds, off):
        self.name, self.cs, self.ds, self.off = name, cs, ds, off


def read_toc(f, size):
    f.seek(0)
    head = f.read(16)
    if head[:4] != b'PDA\x00':
        raise ValueError('nao e um .bra (faltou PDA)')
    end_off = struct.unpack('<I', head[8:12])[0]
    f.seek(end_off)
    toc = f.read(size - end_off)
    ents, pos = [], 0
    while pos + 24 <= len(toc):
        _a, _b, cs, ds, nl, _fl, off = struct.unpack('<IIIIHHI', toc[pos:pos + 24])
        raw = toc[pos + 24:pos + 24 + nl]
        if len(raw) < nl:
            break
        ents.append(Entry(raw.decode('cp1252', 'replace'), cs, ds, off))
        pos += 24 + nl
    return head, end_off, ents


def read_file(f, e):
    f.seek(e.off)
    ds, cs, z, six = struct.unpack('<4I', f.read(16))
    if (ds, cs) != (e.ds, e.cs) or six != 6:
        raise ValueError('cabecalho de bloco nao confere: ' + e.name)
    data = zlib.decompress(f.read(cs), -15)
    if len(data) != ds:
        raise ValueError('tamanho descomprimido diferente: ' + e.name)
    return data


def pack(src, repl, dst, log=print):
    """Copia src para dst trocando o conteudo dos arquivos em repl {nome: bytes}."""
    size = os.path.getsize(src)
    with open(src, 'rb') as f, open(dst, 'wb') as g:
        head, end_off, ents = read_toc(f, size)
        # os blocos precisam ser contiguos para eu copiar sem perder nada
        order = sorted(range(len(ents)), key=lambda i: ents[i].off)
        pos = 0x10
        for i in order:
            if ents[i].off != pos:
                raise ValueError('blocos nao contiguos perto de ' + ents[i].name)
            pos += 16 + ents[i].cs
        if pos != end_off:
            raise ValueError('sobrou espaco entre os blocos e a lista de arquivos')
        missing = [n for n in repl if n not in {e.name for e in ents}]
        if missing:
            raise ValueError('arquivo nao existe no .bra: ' + missing[0])
        g.write(head)  # corrigido no fim
        new = {}
        pos = 0x10
        for i in order:
            e = ents[i]
            if e.name in repl:
                data = repl[e.name]
                co = zlib.compressobj(9, zlib.DEFLATED, -15)
                comp = co.compress(data) + co.flush()
                g.write(struct.pack('<4I', len(data), len(comp), 0, 6))
                g.write(comp)
                new[i] = (len(comp), len(data), pos)
                pos += 16 + len(comp)
            else:
                f.seek(e.off)
                remaining = 16 + e.cs
                while remaining:
                    chunk = f.read(min(remaining, 1 << 20))
                    if not chunk:
                        raise ValueError('fim inesperado do arquivo original')
                    g.write(chunk)
                    remaining -= len(chunk)
                new[i] = (e.cs, e.ds, pos)
                pos += 16 + e.cs
        new_end = pos
        for i, e in enumerate(ents):
            cs, ds, off = new[i]
            nm = e.name.encode('cp1252')
            g.write(struct.pack('<IIIIHHI', 0, 0, cs, ds, len(nm), 0x21, off) + nm)
        g.seek(8)
        g.write(struct.pack('<I', new_end))
    log('escrito %s (%.1f MB), %d arquivos trocados' % (dst, os.path.getsize(dst) / 1e6, len(repl)))


def verify(dst, repl):
    size = os.path.getsize(dst)
    with open(dst, 'rb') as f:
        head, end_off, ents = read_toc(f, size)
        pos = 0x10
        for e in sorted(ents, key=lambda e: e.off):
            assert e.off == pos, e.name
            pos += 16 + e.cs
        assert pos == end_off
        names = {e.name: e for e in ents}
        for n, data in repl.items():
            assert read_file(f, names[n]) == data, n
    return len(ents)
