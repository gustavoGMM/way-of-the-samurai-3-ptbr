"""Testes do gametext com fixture SINTÉTICA (nada do jogo)."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from wos3_texto import gametext as G  # noqa: E402


def make(strings, ptrs):
    n = len(ptrs)
    pos, starts = 8 + 4 * n, []
    for s in strings:
        starts.append(pos)
        pos += len(s.encode('utf-16le')) + 2
    out = struct.pack('<II', n, 8) + b''.join(struct.pack('<I', starts[p] - 8) for p in ptrs)
    return out + b''.join(s.encode('utf-16le') + b'\0\0' for s in strings)


STR = ['', 'Yes', 'No', 'Buy for %d Yen.\nSure?', '[Samurai Rank]', 'Save']
PTRS = [1, 2, 0, 0, 3, 5, 4, 1, 0]  # não monotônica e com repetição


class GameTextTests(unittest.TestCase):
    def setUp(self):
        self.raw = make(STR, PTRS)

    def test_roundtrip(self):
        gt = G.GameText(self.raw)
        self.assertEqual(gt.strings, STR)
        self.assertEqual(gt.build(), self.raw)

    def test_replace_changes_length_and_keeps_pointers(self):
        gt = G.GameText(self.raw)
        new = list(STR)
        new[1] = 'Sim, claro!'
        out = G.GameText(gt.build(new))
        self.assertEqual(out.strings, new)
        self.assertEqual(out.ptr, gt.ptr)

    def test_bad_inputs(self):
        with self.assertRaises(G.FormatError):
            G.GameText(self.raw[:-2])
        with self.assertRaises(G.FormatError):
            G.GameText(b'abc')

    def test_validate_placeholders(self):
        e, _ = G.validate(STR, {3: 'Comprar por %d ienes.\nCerteza?'})
        self.assertEqual(e, [])
        e, _ = G.validate(STR, {3: 'Comprar por %s ienes.'})
        self.assertTrue(e)
        e, _ = G.validate(STR, {4: '[Posto Samurai]'})
        self.assertEqual(e, [])
        e, _ = G.validate(STR, {4: 'Posto Samurai'})  # perdeu os colchetes
        self.assertTrue(e)
        e, _ = G.validate(STR, {99: 'x'})
        self.assertTrue(e)

    def test_charset_and_length_warning(self):
        e, _ = G.validate(STR, {1: 'Sím'}, charset={ord(c) for c in 'Sm'})
        self.assertTrue(e)
        _e, w = G.validate(STR, {3: 'x' * 80})
        self.assertTrue(w)

    def test_apply_refuses_bad_and_writes_nothing(self):
        with self.assertRaises(G.FormatError):
            G.apply(self.raw, {3: 'sem placeholder'})
        out, _ = G.apply(self.raw, {1: 'Sim'})
        self.assertEqual(G.GameText(out).strings[1], 'Sim')


if __name__ == '__main__':
    unittest.main()
