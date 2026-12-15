"""rgba.py - edita texturas NIF RGBA (NiPixelData formato 1, 1 mipmap) do Way of the Samurai 3.

Usada por US\\LangSprites.nif (GL.bra). Só biblioteca padrão; recebe e devolve bytes.
O layout dos campos antes dos pixels é o mesmo da fonte (ver wos3_fonte.fonte.Atlas).
"""
import struct

RGBA_PIXEL_FORMAT = 1


class FormatError(ValueError):
    pass


class RgbaTexture:
    def __init__(self, nif: bytes):
        self.nif = bytearray(nif)
        d = self.nif
        if not d.startswith(b'Gamebryo File Format, Version 20.3.0.9\n'):
            raise FormatError('cabeçalho NIF inesperado')
        o = d.index(b'\n') + 1
        ver, = struct.unpack_from('<I', d, o); o += 5
        if ver != 0x14030009:
            raise FormatError('versão inesperada')
        _u, nb = struct.unpack_from('<II', d, o); o += 8
        if nb != 2:
            raise FormatError('esperava 2 blocos')
        nt, = struct.unpack_from('<H', d, o); o += 2
        types = []
        for _ in range(nt):
            ln, = struct.unpack_from('<I', d, o); o += 4
            types.append(bytes(d[o:o + ln])); o += ln
        if types != [b'NiSourceTexture', b'NiPixelData']:
            raise FormatError('tipos de bloco inesperados')
        o += 2 * nb
        sizes = struct.unpack_from('<2I', d, o); o += 8
        ns, _m = struct.unpack_from('<II', d, o); o += 8
        for _ in range(ns):
            ln, = struct.unpack_from('<I', d, o); o += 4 + ln
        o += 4
        p = o + sizes[0]
        fmt, = struct.unpack_from('<I', d, p)
        if fmt != RGBA_PIXEL_FORMAT:
            raise FormatError('formato de pixel %d (esperava RGBA=1)' % fmt)
        q = p + 4 + 1 + 4 + 4 + 1 + 4 + 1 + 40 + 4
        nm, _bpp = struct.unpack_from('<II', d, q); q += 8
        if nm != 1:
            raise FormatError('esperava 1 mipmap')
        self.w, self.h, off = struct.unpack_from('<III', d, q); q += 12
        npx, nf = struct.unpack_from('<II', d, q); q += 8
        if off or nf != 1 or npx != self.w * self.h * 4 or q + npx > len(d):
            raise FormatError('tamanho de pixel inconsistente')
        self.data = q

    def get(self, x, y):
        k = self.data + (y * self.w + x) * 4
        return bytes(self.nif[k:k + 4])

    def region(self, x, y, w, h):
        """Pixels RGBA da região, linha a linha (bytes)."""
        out = bytearray()
        for r in range(h):
            k = self.data + ((y + r) * self.w + x) * 4
            out += self.nif[k:k + w * 4]
        return bytes(out)

    def put(self, x, y, w, h, rgba: bytes):
        if not (0 <= x and 0 <= y and x + w <= self.w and y + h <= self.h) or len(rgba) != w * h * 4:
            raise FormatError('região fora da textura ou tamanho errado')
        for r in range(h):
            k = self.data + ((y + r) * self.w + x) * 4
            self.nif[k:k + w * 4] = rgba[r * w * 4:(r + 1) * w * 4]

    def fill(self, x, y, w, h, px: bytes):
        self.put(x, y, w, h, px * (w * h))

    def to_bytes(self):
        return bytes(self.nif)
