"""Testes do rgba com NIF sintético (nada do jogo)."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from wos3_ui import rgba as R  # noqa: E402


def make(w, h, fmt=1):
    px = bytes((i * 7) & 255 for i in range(w * h * 4))
    src = b'\xff\xff\xff\xff' + b'\0\0\0\0' + b'\xff\xff\xff\xff' + b'\0' + b'\1\0\0\0' + struct.pack('<3I', 6, 2, 3) + b'\1\0\0\0'
    src += b'\0' * (36 - len(src))
    ch = b''.join(struct.pack('<IIBB', t, t, 8, 0) for t in range(4))
    pix = (struct.pack('<I', fmt) + b'\x20' + b'\xff\xff\xff\xff' + b'\0\0\0\0' + b'\1' + b'\0\0\0\0' + b'\0' + ch +
           b'\xff\xff\xff\xff' + struct.pack('<II', 1, 4) + struct.pack('<3I', w, h, 0) +
           struct.pack('<II', len(px), 1) + px)
    head = b'Gamebryo File Format, Version 20.3.0.9\n' + struct.pack('<I', 0x14030009) + b'\1' + struct.pack('<II', 0, 2)
    head += struct.pack('<H', 2)
    for t in (b'NiSourceTexture', b'NiPixelData'):
        head += struct.pack('<I', len(t)) + t
    head += struct.pack('<2H', 0, 1) + struct.pack('<2I', len(src), len(pix))
    head += struct.pack('<II', 1, 9) + struct.pack('<I', 9) + b'Sprite.dds' [:9] + b'\0\0\0\0'
    return head + src + pix + b'\1\0\0\0\0\0\0\0'


class RgbaTests(unittest.TestCase):
    def test_parse_identity_and_pixels(self):
        nif = make(16, 8)
        t = R.RgbaTexture(nif)
        self.assertEqual((t.w, t.h), (16, 8))
        self.assertEqual(t.to_bytes(), nif)
        self.assertEqual(t.get(1, 0), bytes((4 * 7 & 255, 5 * 7 & 255, 6 * 7 & 255, 7 * 7 & 255)))

    def test_put_only_changes_region(self):
        nif = make(16, 8)
        t = R.RgbaTexture(nif)
        t.put(2, 1, 3, 2, bytes([9, 8, 7, 6]) * 6)
        out = R.RgbaTexture(t.to_bytes())
        self.assertEqual(out.get(2, 1), bytes([9, 8, 7, 6]))
        self.assertEqual(out.get(4, 2), bytes([9, 8, 7, 6]))
        self.assertEqual(out.get(5, 2), R.RgbaTexture(nif).get(5, 2))
        self.assertEqual(out.get(0, 0), R.RgbaTexture(nif).get(0, 0))

    def test_rejects(self):
        with self.assertRaises(R.FormatError):
            R.RgbaTexture(make(16, 8, fmt=5))
        with self.assertRaises(R.FormatError):
            R.RgbaTexture(make(16, 8)[:-20])
        t = R.RgbaTexture(make(16, 8))
        with self.assertRaises(R.FormatError):
            t.put(15, 0, 3, 1, bytes(12))


if __name__ == '__main__':
    unittest.main()
