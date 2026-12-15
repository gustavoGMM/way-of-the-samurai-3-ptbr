"""Testes do módulo da fonte com fixtures SINTÉTICAS (nada do jogo).

Rodar: python -I -m unittest discover -s tests -t .   (a partir da raiz do repositório)
"""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from wos3_fonte import fonte as F  # noqa: E402

W, H = 512, 72  # duas linhas de células: y=2 e y=38 (38+34 = 72)


def make_nif(alpha):
    """alpha: função (x,y)->0..255. Monta um NIF mínimo com o mesmo layout do jogo."""
    px = bytearray()
    for by in range(H // 4):
        for bx in range(W // 4):
            a = bytearray(8)
            for r in range(4):
                v = 0
                for c in range(4):
                    v |= min(15, (alpha(bx * 4 + c, by * 4 + r) + 8) // 17) << (4 * c)
                a[2 * r], a[2 * r + 1] = v & 255, v >> 8
            px += bytes(a) + F.WHITE_COLOR_BLOCK
    name = b'Font0.dds'
    src_tex = (b'\xff\xff\xff\xff' + b'\0\0\0\0' + b'\xff\xff\xff\xff' + b'\0' + b'\1\0\0\0' +
               struct.pack('<3I', 6, 2, 3) + b'\1\0\0\0')
    src_tex += b'\0' * (36 - len(src_tex))
    chans = struct.pack('<IIBB', 4, 4, 0, 0) + struct.pack('<IIBB', 0x13, 5, 0, 0) * 3
    pix = (struct.pack('<I', 5) + b'\0' + b'\xff\xff\xff\xff' + b'\0\0\0\0' + b'\1' + b'\0\0\0\0' +
           b'\0' + chans + b'\xff\xff\xff\xff' + struct.pack('<II', 1, 0) +
           struct.pack('<3I', W, H, 0) + struct.pack('<II', len(px), 1) + bytes(px))
    head = b'Gamebryo File Format, Version 20.3.0.9\n' + struct.pack('<I', 0x14030009) + b'\1'
    head += struct.pack('<II', 0, 2) + struct.pack('<H', 2)
    for t in (b'NiSourceTexture', b'NiPixelData'):
        head += struct.pack('<I', len(t)) + t
    head += struct.pack('<2H', 0, 1) + struct.pack('<2I', len(src_tex), len(pix))
    head += struct.pack('<II', 1, len(name)) + struct.pack('<I', len(name)) + name + b'\0\0\0\0'
    return head + src_tex + pix + b'\1\0\0\0\0\0\0\0'


def box(x0, y0, x1, y1):
    return lambda x, y: 255 if x0 <= x <= x1 and y0 <= y <= y1 else 0


# glifos sintéticos: caixas diferentes por letra para podermos reconhecer a origem
LETTERS = 'aeiouAEIOUcC'
SPECIAL = {'´': (2, 7, 4), '~': (7, 10, 8), '¨': (2, 5, 6), ',': (24, 30, 4)}


def make_font():
    recs, shapes, x = [], [], 1
    for ch in LETTERS:
        low = ch.islower()
        top, bot = (8, 26) if low else (2, 26)
        recs.append([ord(ch), x, 2, 10]); shapes.append((x, 2, x + 8, 2 + 0, top, bot)); x += 10
    for ch, (t, b, w) in SPECIAL.items():
        recs.append([ord(ch), x, 2, w + 2]); shapes.append((x, 2, x + w - 1, 2, t, b)); x += w + 2
    # um glifo na última linha (y=38), como o 'ß' do jogo; é onde os novos vão entrar
    recs.append([ord('ß'), 1, 38, 12]); shapes.append((1, 38, 10, 38, 2, 26))
    last_x = 13

    def alpha(px, py):
        for (x0, y0, x1, _z, t, b) in shapes:
            if x0 <= px <= x1 and y0 + t <= py <= y0 + b:
                return 255
        return 0
    raw = struct.pack('<HHI', len(recs), 0x120, 1) + b''.join(struct.pack('<4H', *r) for r in recs)
    return make_nif(alpha), raw, last_x


class AtlasTests(unittest.TestCase):
    def test_parse_and_identity(self):
        nif, _db, _ = make_font()
        a = F.Atlas(nif)
        self.assertEqual((a.w, a.h), (W, H))
        self.assertEqual(a.to_bytes(), nif)

    def test_set_only_touches_alpha_nibble(self):
        nif, _db, _ = make_font()
        a = F.Atlas(nif)
        a.set(100, 40, 255)
        out = a.to_bytes()
        diff = [i for i in range(len(nif)) if nif[i] != out[i]]
        self.assertEqual(len(diff), 1)
        self.assertEqual(F.Atlas(out).get(100, 40), 255)

    def test_rejects_wrong_format(self):
        nif, _db, _ = make_font()
        with self.assertRaises(F.FormatError):
            F.Atlas(b'x' + nif)
        with self.assertRaises(F.FormatError):
            F.Atlas(nif[:-5000])  # truncado


class FontDbTests(unittest.TestCase):
    def test_roundtrip_and_count(self):
        _n, raw, _ = make_font()
        db = F.FontDb(raw)
        self.assertEqual(db.to_bytes(), raw)
        with self.assertRaises(F.FormatError):
            F.FontDb(raw[:-8])  # contador não bate


class ApplyTests(unittest.TestCase):
    def setUp(self):
        self.nif, self.raw, self.last_x = make_font()
        self.new_nif, self.new_raw, self.rep = F.apply(self.nif, self.raw)

    def test_counts_and_header(self):
        db = F.FontDb(self.new_raw)
        self.assertEqual(self.rep['novos'] + self.rep['redirecionados'], len(F.GLYPHS))
        self.assertEqual(db.count, len(db.recs))
        self.assertEqual((db.h2, db.h3), (0x120, 1))
        for ch in 'áãíóõúÁÃÍÓÕÚçÇüÜâêô':
            self.assertIsNotNone(db.find(ord(ch)), ch)

    def test_existing_glyph_pixels_unchanged(self):
        old, new = F.Atlas(self.nif), F.Atlas(self.new_nif)
        db = F.FontDb(self.raw)
        for ch, x, y, w in db.recs:
            self.assertEqual(old.cell(x, y, w), new.cell(x, y, w), chr(ch))

    def test_new_cells_inside_atlas_and_in_free_area(self):
        db = F.FontDb(self.new_raw)
        for ch in F.GLYPHS:
            _c, x, y, w = db.find(ord(ch))
            self.assertGreaterEqual(x, self.last_x)
            self.assertLessEqual(x + w, W)
            self.assertEqual(y, 38)

    def test_accent_sits_above_letter_without_moving_baseline(self):
        a, db = F.Atlas(self.new_nif), F.FontDb(self.new_raw)
        _c, x, y, w = db.find(ord('á'))
        cell = a.cell(x, y, w)
        rows = [r for r in range(F.CELL_H) if any(v > 34 for v in cell[r])]
        self.assertEqual(rows[-1], 26)  # mesma base do 'a' sintético
        self.assertLess(rows[0], 8)     # acento acima da altura-x

    def test_uppercase_is_squashed_to_fit_accent(self):
        a, db = F.Atlas(self.new_nif), F.FontDb(self.new_raw)
        _c, x, y, w = db.find(ord('Á'))
        cell = a.cell(x, y, w)
        rows = [r for r in range(F.CELL_H) if any(v > 34 for v in cell[r])]
        self.assertEqual(rows[-1], 26)
        self.assertLess(rows[0], 7)

    def test_i_loses_dot_and_gets_accent(self):
        a, db = F.Atlas(self.new_nif), F.FontDb(self.new_raw)
        _c, x, y, w = db.find(ord('í'))
        cell = a.cell(x, y, w)
        self.assertTrue(any(v > 34 for v in cell[3]))   # acento
        self.assertFalse(any(v > 34 for v in cell[0]))

    def test_second_run_on_output_does_not_corrupt(self):
        # A ferramenta deve partir sempre do original (o build confere o SHA-256).
        # Se alguém rodar de novo sobre a saída, ou recusa ou segue consistente.
        try:
            _n, r2, _rep = F.apply(self.new_nif, self.new_raw)
        except F.FormatError:
            return
        db = F.FontDb(r2)
        self.assertEqual(db.count, len(db.recs))

    def test_no_space_is_an_error(self):
        nif, raw, _ = make_font()
        db = F.FontDb(raw)
        db.recs[-1][1] = W - 3  # empurra o último registro para o fim da linha
        with self.assertRaises(F.FormatError):
            F.apply(nif, db.to_bytes())

    def test_render_uses_final_files(self):
        rows = F.render_text(self.new_nif, self.new_raw, 'aá')
        self.assertEqual(len(rows), F.CELL_H)
        self.assertTrue(any(v > 34 for v in rows[3]))


if __name__ == '__main__':
    unittest.main()
