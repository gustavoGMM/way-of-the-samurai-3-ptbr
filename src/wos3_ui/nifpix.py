"""nifpix.py - lê/edita blocos NiPixelData de NIFs Gamebryo 20.3.0.9 (WotS3). Só biblioteca padrão.

Cabeçalho (como em rgba.py): magic | ver u32 | endian u8 | user u32 | nb u32 | nt u16 | tipos |
u16×nb (índice do tipo) | u32×nb (tamanhos) | ns u32, maxlen u32, strings | grupos u32 | blocos.
Bloco NiPixelData: fmt u32 | 3 masks/etc (layout abaixo) | nmip u32, bpp u32 | nmip×(w,h,off) | npx u32, nfaces u32 | pixels.
Formatos NiPixelFormat: 1=RGBA8, 4=DXT1, 5=DXT3, 6=DXT5.
"""
import struct

MAGIC = b'Gamebryo File Format, Version 20.3.0.9\n'


class FormatError(ValueError):
    pass


class Tex:
    """Um NiPixelData: offsets absolutos no buffer do NIF."""
    __slots__ = ('blk_off', 'blk_size', 'fmt', 'mips', 'px_off', 'px_len', 'meta_off', 'name')


class Nif:
    def __init__(self, raw):
        self.raw = bytearray(raw)
        d = self.raw
        if not d.startswith(MAGIC):
            raise FormatError('cabeçalho NIF inesperado')
        o = len(MAGIC) + 5
        _u, nb = struct.unpack_from('<II', d, o); o += 8
        nt, = struct.unpack_from('<H', d, o); o += 2
        self.types = []
        for _ in range(nt):
            ln, = struct.unpack_from('<I', d, o); o += 4
            self.types.append(bytes(d[o:o + ln])); o += ln
        tidx = struct.unpack_from('<%dH' % nb, d, o); o += 2 * nb
        self.sizes = list(struct.unpack_from('<%dI' % nb, d, o)); o += 4 * nb
        ns, _m = struct.unpack_from('<II', d, o); o += 8
        self.strings = []
        for _ in range(ns):
            ln, = struct.unpack_from('<I', d, o); o += 4
            self.strings.append(bytes(d[o:o + ln]).decode('latin1')); o += ln
        o += 4
        self.blocks = []  # (tipo, off, size)
        for t, s in zip(tidx, self.sizes):
            self.blocks.append((self.types[t], o, s)); o += s
        if not 0 <= len(d) - o <= 512:
            raise FormatError('tamanho total inconsistente (%d != %d)' % (o, len(d)))
        self.texs = []
        for t, off, s in self.blocks:
            if t == b'NiPixelData':
                self.texs.append(self._pix(off, s, None))
        nomes = [x for x in self.strings if x.startswith('Z:')]
        for t, n in zip(self.texs, nomes):
            t.name = n

    def _name(self, off, s):
        d = self.raw
        blk = bytes(d[off:off + s])
        i = blk.find(b'Z:\\')
        if i < 0:
            return None
        n, = struct.unpack_from('<I', blk, i - 4)
        return blk[i:i + n].decode('latin1')

    def _pix(self, off, s, name):
        d = self.raw
        t = Tex()
        t.blk_off, t.blk_size, t.name = off, s, name
        t.fmt, = struct.unpack_from('<I', d, off)
        q = off + 4 + 1 + 4 + 4 + 1 + 4 + 1 + 40 + 4
        nm, _bpp = struct.unpack_from('<II', d, q); q += 8
        t.meta_off = q
        t.mips = []
        for _ in range(nm):
            t.mips.append(struct.unpack_from('<III', d, q)); q += 12  # w,h,offset
        npx, nf = struct.unpack_from('<II', d, q); q += 8
        t.px_off, t.px_len = q, npx
        if nf != 1 or q + npx != off + s:
            raise FormatError('bloco de pixels inconsistente em %d' % off)
        return t

    def pixels(self, i):
        t = self.texs[i]
        return bytes(self.raw[t.px_off:t.px_off + t.px_len])

    def set_pixels(self, i, data):
        t = self.texs[i]
        if len(data) != t.px_len:
            raise FormatError('tamanho de pixels mudou')
        self.raw[t.px_off:t.px_off + t.px_len] = data

    def build(self):
        return bytes(self.raw)
