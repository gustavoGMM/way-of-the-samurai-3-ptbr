"""Tabelas de texto menores do WotS3 (AccessroyText.l, NPCNameData.l).

AccessroyText.l : u32 n | sequência de strings (u16 len inclui NUL + UTF-16LE + NUL) intercaladas
                  com u16 numéricos (ids). Reconstrução byte a byte.
NPCNameData.l   : u16 n | n × [u32 id, u16 flag, u16 len (SEM NUL), UTF-16LE].
Ambas sem tabela de ponteiros: mudar o tamanho de uma string só muda o próprio prefixo.
"""
import struct


class FormatError(ValueError):
    pass


def _str_ok(d, i):
    if i + 2 > len(d):
        return None
    n = struct.unpack_from('<H', d, i)[0]
    e = i + 2 + 2 * n
    if 1 <= n < 2000 and e <= len(d) and d[e - 2:e] == b'\0\0':
        return e
    return None


class Accessory:
    def __init__(self, raw):
        self.n = struct.unpack_from('<I', raw, 0)[0]
        self.tokens = []  # ('S', texto) | ('N', bytes2)
        i = 4
        while i < len(raw):
            e = _str_ok(raw, i)
            if e:
                self.tokens.append(('S', raw[i + 2:e - 2].decode('utf-16le')))
                i = e
            elif i + 2 <= len(raw) and (i + 2 == len(raw) or _str_ok(raw, i + 2)):
                self.tokens.append(('N', raw[i:i + 2]))
                i += 2
            else:
                raise FormatError('AccessroyText: sincronia perdida em %d' % i)
        if self.build() != raw:
            raise FormatError('AccessroyText: reconstrução difere')

    def strings(self):
        return [t for k, t in self.tokens if k == 'S']

    def build(self, subs=None):
        out = [struct.pack('<I', self.n)]
        k = 0
        for kind, v in self.tokens:
            if kind == 'S':
                t = (subs or {}).get(k, v)
                if len(t) + 1 > 0xFFFF:
                    raise FormatError('string longa demais')
                out.append(struct.pack('<H', len(t) + 1) + t.encode('utf-16le') + b'\0\0')
                k += 1
            else:
                out.append(v)
        return b''.join(out)


class NpcNames:
    def __init__(self, raw):
        self.n = struct.unpack_from('<H', raw, 0)[0]
        self.recs = []
        i = 2
        for _ in range(self.n):
            ident, flag, ln = struct.unpack_from('<IHH', raw, i)
            i += 8
            self.recs.append((ident, flag, raw[i:i + 2 * ln].decode('utf-16le')))
            i += 2 * ln
        self.tail = raw[i:]
        if len(self.tail) > 64 or self.build() != raw:
            raise FormatError('NPCNameData: formato inesperado (%d != %d)' % (i, len(raw)))

    def strings(self):
        return [r[2] for r in self.recs]

    def build(self, subs=None):
        out = [struct.pack('<H', self.n)]
        for k, (ident, flag, t) in enumerate(self.recs):
            t = (subs or {}).get(k, t)
            out.append(struct.pack('<IHH', ident, flag, len(t)) + t.encode('utf-16le'))
        out.append(self.tail)
        return b''.join(out)


class Trabalhos:
    """DefinitionToseiString.l (textos de trabalhos).

    Cabeçalho de 4 u32 (flags, 0, 0, início do pool) + tabela de u32 até o pool + pool UTF-16LE NUL
    até o fim. Registros de 6 palavras [id, 5 ponteiros] a partir do índice 10; qualquer palavra da
    tabela (fora do cabeçalho e dos ids) que seja o início de uma string do pool é ponteiro;
    o valor == tamanho do pool significa "sem string".
    """

    def __init__(self, raw):
        self.raw = raw
        self.pool_off = struct.unpack_from('<I', raw, 12)[0]
        self.nw = self.pool_off // 4
        self.w = list(struct.unpack_from('<%dI' % self.nw, raw, 0))
        pool = raw[self.pool_off:]
        self.pool_len = len(pool)
        self.starts, self.texts = [], []
        i = 0
        while i < len(pool):
            j = i
            while pool[j:j + 2] != b'\0\0':
                j += 2
                if j >= len(pool):
                    raise FormatError('Trabalhos: string sem NUL')
            self.starts.append(i)
            self.texts.append(pool[i:j].decode('utf-16le'))
            i = j + 2
        if self.starts[0] != 0:
            raise FormatError('Trabalhos: pool inesperado')
        self.sset = set(self.starts)
        self.slot = [k for k in range(self.nw) if k >= 4 and not (k >= 10 and (k - 10) % 6 == 0)]
        if self.build() != raw:
            raise FormatError('Trabalhos: reconstrução difere')

    def strings(self):
        return list(self.texts)

    def build(self, subs=None):
        textos = [(subs or {}).get(k, t) for k, t in enumerate(self.texts)]
        novos, pos = [], 0
        for t in textos:
            novos.append(pos)
            pos += 2 * len(t) + 2
        mp = dict(zip(self.starts, novos))
        w = list(self.w)
        for k in self.slot:
            if w[k] == self.pool_len:
                w[k] = pos
            elif w[k] in mp:
                w[k] = mp[w[k]]
        return struct.pack('<%dI' % self.nw, *w) + b''.join(t.encode('utf-16le') + b'\0\0' for t in textos)
