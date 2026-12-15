"""fonte.py - acrescenta os glifos acentuados do pt-BR a fonte de Way of the Samurai 3.

Formato (decifrado em cópia, ver games/wos3/profile.md seção 8):
- FontTexture.nif: Gamebryo 20.3.0.9, NiPixelData DXT3, 1 mipmap. O glifo fica só no alfa
  explícito de 4 bits (8 bytes por bloco 4x4); os 8 bytes seguintes são a cor (branco).
- FontDatabase.l: cabeçalho de 8 bytes (u16 nº de registros, u16, u32) + registros de
  8 bytes (u16 código, x, y, largura). Células de 34 px de altura, linhas de 36 px.

Só biblioteca padrão (ADR-001). Nada aqui toca arquivos do jogo: recebe e devolve bytes.
"""
import struct

CELL_H = 34
DXT3_PIXEL_FORMAT = 5
WHITE_COLOR_BLOCK = b'\xff\xff\x00\x00\x00\x00\x00\x00'

# -- Glifos pt-BR: código -> (letra-base, acento) --------------------------------------
LOWER = {'á': ('a', 'acute'), 'à': ('a', 'grave'), 'â': ('a', 'circ'), 'ã': ('a', 'tilde'),
         'é': ('e', 'acute'), 'ê': ('e', 'circ'), 'í': ('i', 'acute'),
         'ó': ('o', 'acute'), 'ô': ('o', 'circ'), 'õ': ('o', 'tilde'),
         'ú': ('u', 'acute'), 'ü': ('u', 'diaer'), 'ç': ('c', 'cedil')}
UPPER = {k.upper(): (v[0].upper(), v[1]) for k, v in LOWER.items()}
GLYPHS = {**LOWER, **UPPER}

# circunflexo desenhado à mão (8x4, 2 px de traço), já que a fonte não tem um
CIRC = [[255 if c == '#' else 0 for c in row] for row in
        ('...##...', '..####..', '.##..##.', '##....##')]


class FormatError(ValueError):
    pass


# -- NIF / atlas ------------------------------------------------------------------------
class Atlas:
    """Acesso ao alfa do atlas DXT3. Mantém os bytes do NIF e só altera nibbles de alfa."""

    def __init__(self, nif: bytes):
        self.nif = bytearray(nif)
        self._parse()

    def _parse(self):
        d = self.nif
        if not d.startswith(b'Gamebryo File Format, Version 20.3.0.9\n'):
            raise FormatError('cabeçalho NIF inesperado')
        o = d.index(b'\n') + 1
        ver, = struct.unpack_from('<I', d, o); o += 4
        if ver != 0x14030009 or d[o] != 1:
            raise FormatError('versão/endian inesperados')
        o += 1
        _user, nblocks = struct.unpack_from('<II', d, o); o += 8
        if nblocks != 2:
            raise FormatError('esperava 2 blocos, achei %d' % nblocks)
        ntypes, = struct.unpack_from('<H', d, o); o += 2
        types = []
        for _ in range(ntypes):
            ln, = struct.unpack_from('<I', d, o); o += 4
            types.append(bytes(d[o:o + ln])); o += ln
        if types != [b'NiSourceTexture', b'NiPixelData']:
            raise FormatError('tipos de bloco inesperados: %r' % types)
        o += 2 * nblocks
        sizes = struct.unpack_from('<2I', d, o); o += 8
        nstr, _maxlen = struct.unpack_from('<II', d, o); o += 8
        for _ in range(nstr):
            ln, = struct.unpack_from('<I', d, o); o += 4 + ln
        o += 4  # grupos
        p = o + sizes[0]
        if p + sizes[1] > len(d):
            raise FormatError('bloco NiPixelData passa do fim do arquivo')
        fmt, = struct.unpack_from('<I', d, p)
        if fmt != DXT3_PIXEL_FORMAT:
            raise FormatError('formato de pixel %d (esperava DXT3)' % fmt)
        ch0 = p + 4 + 1 + 4 + 4 + 1 + 4 + 1
        if struct.unpack_from('<I', d, ch0)[0] != 4:
            raise FormatError('canal 0 não é COMPRESSED')
        q = ch0 + 40 + 4  # canais + ref de paleta
        nmips, _bpp = struct.unpack_from('<II', d, q); q += 8
        if nmips != 1:
            raise FormatError('esperava 1 mipmap')
        self.w, self.h, off = struct.unpack_from('<III', d, q); q += 12
        npx, nfaces = struct.unpack_from('<II', d, q); q += 8
        if off != 0 or nfaces != 1 or npx != self.w * self.h or self.w % 4 or self.h % 4:
            raise FormatError('dimensões/tamanho de pixel inconsistentes')
        self.data = q
        if self.data + npx > len(d):
            raise FormatError('dados de pixel passam do fim do arquivo')
        self.bw = self.w // 4

    def _blk(self, x, y):
        return self.data + ((y >> 2) * self.bw + (x >> 2)) * 16

    def get(self, x, y):
        """Alfa 0..255 do pixel."""
        o = self._blk(x, y)
        v = self.nif[o + 2 * (y & 3)] | (self.nif[o + 2 * (y & 3) + 1] << 8)
        return ((v >> (4 * (x & 3))) & 15) * 17

    def set(self, x, y, a):
        o = self._blk(x, y)
        i = o + 2 * (y & 3)
        v = self.nif[i] | (self.nif[i + 1] << 8)
        sh = 4 * (x & 3)
        v = (v & ~(15 << sh)) | (min(15, (a + 8) // 17) << sh)
        self.nif[i], self.nif[i + 1] = v & 255, v >> 8

    def whiten(self, x, y):
        o = self._blk(x, y)
        self.nif[o + 8:o + 16] = WHITE_COLOR_BLOCK

    def cell(self, x, y, w, h=CELL_H):
        return [[self.get(x + k, y + r) for k in range(w)] for r in range(h)]

    def block_is_empty(self, x, y):
        o = self._blk(x, y)
        return not any(self.nif[o:o + 8])

    def to_bytes(self):
        return bytes(self.nif)


# -- FontDatabase.l ---------------------------------------------------------------------
class FontDb:
    def __init__(self, raw: bytes):
        if len(raw) < 8 or (len(raw) - 8) % 8:
            raise FormatError('tamanho do FontDatabase.l inválido')
        self.count, self.h2, self.h3 = struct.unpack_from('<HHI', raw, 0)
        if self.count != (len(raw) - 8) // 8:
            raise FormatError('contador do cabeçalho não bate com os registros')
        self.recs = [list(struct.unpack_from('<4H', raw, 8 + 8 * i)) for i in range(self.count)]

    def find(self, code):
        return next((r for r in self.recs if r[0] == code), None)

    def to_bytes(self):
        out = bytearray(struct.pack('<HHI', len(self.recs), self.h2, self.h3))
        for r in self.recs:
            out += struct.pack('<4H', *r)
        return bytes(out)


# -- Composição -------------------------------------------------------------------------
def _bbox_rows(g):
    rs = [r for r in range(len(g)) if any(v > 34 for v in g[r])]
    return (rs[0], rs[-1]) if rs else (0, 0)


def _paste(dst, src, dy, dx):
    for r, row in enumerate(src):
        for k, v in enumerate(row):
            y, x = r + dy, k + dx
            if 0 <= y < len(dst) and 0 <= x < len(dst[0]) and v > dst[y][x]:
                dst[y][x] = v


def _squash(g, top, bot, newtop):
    """Reamostra as linhas top..bot em newtop..bot (alinhado embaixo), com média de área."""
    h, nh, w = bot - top + 1, bot - newtop + 1, len(g[0])
    out = [[0] * w for _ in range(len(g))]
    for i in range(nh):
        a, b = i * h / nh, (i + 1) * h / nh
        for k in range(w):
            s = 0.0
            for j in range(int(a), min(int(b) + 1, h)):
                lo, hi = max(a, j), min(b, j + 1)
                if hi > lo:
                    s += g[top + j][k] * (hi - lo)
            out[newtop + i][k] = int(round(s / (b - a)))
    return out


def _crop(cell, w):
    t, b = _bbox_rows(cell)
    return [r[:w] for r in cell[t:b + 1]]


def compose(get_cell):
    """get_cell(letra) -> (linhas, largura). Devolve {caractere: (linhas, largura)}."""
    ac, aw = get_cell('´')
    acute = _crop(ac, aw)
    grave = [r[::-1] for r in acute]
    tl, tw = get_cell('~')
    tilde = _crop(tl, tw)
    di, dw = get_cell('¨')
    diaer = _crop(di, dw)
    cm, cw = get_cell(',')
    comma = _crop(cm, cw)
    accents = {'acute': acute, 'grave': grave, 'tilde': tilde, 'diaer': diaer, 'circ': CIRC}
    out = {}
    for ch, (base, kind) in GLYPHS.items():
        g, w = get_cell(base)
        g = [r[:] for r in g]
        t, b = _bbox_rows(g)
        if kind == 'cedil':
            _paste(g, comma, b, max(0, (w - cw) // 2))
            out[ch] = (g, w)
            continue
        if base == 'i':  # tira o pingo para o acento ocupar o lugar dele
            for r in range(8):
                g[r] = [0] * w
            t = 8
        if base.isupper():  # comprime a maiúscula para caber o acento sem subir a linha
            g = _squash(g, t, b, t + 5)
            t += 5
        acc = [r[:] for r in accents[kind]]
        if len(acc[0]) > w + 1:  # acento mais largo que a letra: tira colunas por igual
            n = len(acc[0])
            keep = [int(i * n / (w + 1)) for i in range(w + 1)]
            acc = [[r[k] for k in keep] for r in acc]
        _paste(g, acc, max(0, t - len(acc) - 1), max(0, (w - len(acc[0])) // 2))
        out[ch] = (g, w)
    return out


def apply(nif: bytes, fontdb: bytes):
    """Acrescenta os glifos pt-BR. Devolve (nif_novo, fontdb_novo, relatório)."""
    atlas, db = Atlas(nif), FontDb(fontdb)

    def get_cell(ch):
        r = db.find(ord(ch))
        if r is None:
            raise FormatError('glifo-base ausente na fonte: %r' % ch)
        return atlas.cell(r[1], r[2], r[3]), r[3]

    glyphs = compose(get_cell)  # lê tudo ANTES de escrever
    row_y = max(r[2] for r in db.recs)
    x = max(r[1] + r[3] for r in db.recs if r[2] == row_y)
    x = (x + 3) // 4 * 4  # alinha ao bloco 4x4 para não dividir bloco com glifo existente
    if row_y + CELL_H > atlas.h:
        raise FormatError('a última linha do atlas não cabe uma célula inteira')
    total = sum(w for _g, w in glyphs.values())
    if x + total > atlas.w:
        raise FormatError('sem espaço livre no atlas')
    # bloco livre? (alfa zerado em toda a região que vamos tocar)
    y0 = row_y // 4 * 4
    for by in range(y0, row_y + CELL_H, 4):
        for bx in range(x, x + total + 3, 4):
            if bx < atlas.w and not atlas.block_is_empty(bx, by):
                raise FormatError('região não está vazia em (%d,%d)' % (bx, by))
    rep = {'novos': 0, 'redirecionados': 0, 'x_inicial': x, 'y': row_y}
    for ch, (g, w) in glyphs.items():
        for r in range(CELL_H):
            for k in range(w):
                atlas.set(x + k, row_y + r, g[r][k])
        for by in range(row_y // 4 * 4, row_y + CELL_H, 4):
            for bx in range(x // 4 * 4, x + w, 4):
                atlas.whiten(bx, by)
        existing = [r for r in db.recs if r[0] == ord(ch)]
        if existing:
            for r in existing:
                r[1], r[2], r[3] = x, row_y, w
            rep['redirecionados'] += 1
        else:
            db.recs.append([ord(ch), x, row_y, w])
            rep['novos'] += 1
        x += w
    if len(db.recs) > 0xFFFF:
        raise FormatError('registros demais')
    return atlas.to_bytes(), db.to_bytes(), rep


def render_text(nif: bytes, fontdb: bytes, text: str):
    """Renderiza texto usando só os arquivos finais. Devolve (pixels por linha, largura)."""
    atlas, db = Atlas(nif), FontDb(fontdb)
    cols = []
    for ch in text:
        r = db.find(ord(ch)) if ch != ' ' else None
        cols.append(atlas.cell(r[1], r[2], r[3]) if r else [[0] * 8 for _ in range(CELL_H)])
    rows = [[] for _ in range(CELL_H)]
    for c in cols:
        for i in range(CELL_H):
            rows[i] += c[i] + [0]
    return rows
