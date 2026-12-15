"""tabelas.py - tabelas de nomes `.l` mais simples: ItemName.l e Bladename.l.

ItemName.l (US\\Item): u32 n · n registros [nome, descrição, mensagem] — cada string é
  u8 comprimento (em caracteres, contando o NUL) + UTF-16LE + NUL — seguidos de um u16 (índice
  do próximo item). O último registro não tem esse u16 final.
Bladename.l (US\\Weapon): u16 n · n strings UTF-16LE terminadas em NUL (sem prefixo).
Só biblioteca padrão. Recebe e devolve bytes; reconstrução é conferida byte a byte.
"""
import re
import struct

from .gametext import FormatError

# Nestas tabelas os códigos são %e1, %st, %d... (colados ao '%'); '50% for' NÃO é código.
PLACEHOLDER = re.compile(r'%[A-Za-z]+\d*|\n')


def placeholders(s):
    return PLACEHOLDER.findall(s)


class ItemName:
    def __init__(self, raw: bytes):
        if len(raw) < 4:
            raise FormatError('arquivo curto demais')
        self.n = struct.unpack_from('<I', raw, 0)[0]
        p = 4
        self.recs, self.tails = [], []
        try:
            for i in range(self.n):
                r = []
                for _ in range(3):
                    ln = raw[p]
                    t = raw[p + 1:p + 1 + 2 * ln].decode('utf-16le')
                    if len(t) != ln or not t.endswith('\0'):
                        raise FormatError('string malformada no registro %d' % i)
                    r.append(t[:-1])
                    p += 1 + 2 * ln
                self.recs.append(r)
                if i < self.n - 1:
                    self.tails.append(raw[p:p + 2])
                    p += 2
        except IndexError:
            raise FormatError('arquivo truncado')
        if p != len(raw) or self.build() != raw:
            raise FormatError('não reconstrói idêntico; formato diferente do esperado')

    def build(self, recs=None) -> bytes:
        recs = self.recs if recs is None else recs
        out = bytearray(struct.pack('<I', len(recs)))
        for i, r in enumerate(recs):
            for s in r:
                b = (s + '\0').encode('utf-16le')
                n = len(b) // 2
                if n > 255:
                    raise FormatError('string longa demais (%d caracteres)' % n)
                out += bytes([n]) + b
            if i < len(recs) - 1:
                out += self.tails[i]
        return bytes(out)


class BladeName:
    def __init__(self, raw: bytes):
        if len(raw) < 2:
            raise FormatError('arquivo curto demais')
        self.n = struct.unpack_from('<H', raw, 0)[0]
        p, self.strings = 2, []
        for _ in range(self.n):
            e = p
            while raw[e:e + 2] != b'\0\0':
                e += 2
                if e >= len(raw):
                    raise FormatError('string sem NUL')
            self.strings.append(raw[p:e].decode('utf-16le'))
            p = e + 2
        if p != len(raw) or self.build() != raw:
            raise FormatError('não reconstrói idêntico; formato diferente do esperado')

    def build(self, strings=None) -> bytes:
        s = self.strings if strings is None else strings
        return struct.pack('<H', len(s)) + b''.join((x + '\0').encode('utf-16le') for x in s)


def _checa(en, pt, rotulo, charset, erros):
    if placeholders(en) != placeholders(pt):
        erros.append('%s placeholders diferentes: %r -> %r' % (rotulo, placeholders(en), placeholders(pt)))
    if '\0' in pt:
        erros.append('%s contém NUL' % rotulo)
    if charset is not None:
        falta = sorted({c for c in pt if c != '\n' and ord(c) not in charset})
        if falta:
            erros.append('%s caracteres sem glifo: %s' % (rotulo, ' '.join(falta)))


def apply_itens(raw: bytes, trad: dict, charset=None):
    """trad: {índice do item: (nome, descrição, mensagem)}; campo None mantém o original."""
    t = ItemName(raw)
    erros, recs = [], [list(r) for r in t.recs]
    for i, campos in trad.items():
        if not 0 <= i < len(recs):
            erros.append('item inexistente: %r' % (i,))
            continue
        for k, pt in enumerate(campos):
            if pt is None:
                continue
            _checa(recs[i][k], pt, 'item %d campo %d' % (i, k), charset, erros)
            recs[i][k] = pt
    if erros:
        raise FormatError('; '.join(erros[:8]) + (' ...' if len(erros) > 8 else ''))
    return t.build(recs)


def apply_armas(raw: bytes, trad: dict, charset=None):
    t = BladeName(raw)
    erros, ss = [], list(t.strings)
    for i, pt in trad.items():
        if not 0 <= i < len(ss):
            erros.append('arma inexistente: %r' % (i,))
            continue
        _checa(ss[i], pt, 'arma %d' % i, charset, erros)
        ss[i] = pt
    if erros:
        raise FormatError('; '.join(erros[:8]) + (' ...' if len(erros) > 8 else ''))
    return t.build(ss)
