"""Testes de tabelas.py com dados sintéticos (nada do jogo). Rodar: python3 -I tests/test_tabelas.py"""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from wos3_texto import tabelas as T  # noqa: E402
from wos3_texto.gametext import FormatError  # noqa: E402


def s8(t):
    b = (t + '\0').encode('utf-16le')
    return bytes([len(b) // 2]) + b


def itens(recs):
    out = struct.pack('<I', len(recs))
    for i, r in enumerate(recs):
        out += b''.join(s8(x) for x in r)
        if i < len(recs) - 1:
            out += struct.pack('<H', i + 1)
    return out


def armas(ss):
    return struct.pack('<H', len(ss)) + b''.join((x + '\0').encode('utf-16le') for x in ss)


A = itens([['Test', 'd0', 'm0'], ['Rice', 'Heals.\nOk 50% for 30s', '%e1 HP!'], ['Tea', 'x', '']])


class Itens(unittest.TestCase):
    def test_roundtrip(self):
        self.assertEqual(T.ItemName(A).build(), A)

    def test_traduz_e_mantem_resto(self):
        novo = T.apply_itens(A, {1: ('Arroz', None, '%e1 de HP!')})
        t = T.ItemName(novo)
        self.assertEqual(t.recs[1], ['Arroz', 'Heals.\nOk 50% for 30s', '%e1 de HP!'])
        self.assertEqual(t.recs[0], ['Test', 'd0', 'm0'])

    def test_percent_espaco_nao_e_codigo(self):
        T.apply_itens(A, {1: (None, 'Cura.\nOk 50% (30s)', None)})

    def test_placeholder_perdido(self):
        with self.assertRaises(FormatError):
            T.apply_itens(A, {1: (None, None, 'HP!')})

    def test_charset(self):
        with self.assertRaises(FormatError):
            T.apply_itens(A, {2: ('Chá', None, None)}, charset={ord(c) for c in 'Tea'})

    def test_truncado(self):
        with self.assertRaises(FormatError):
            T.ItemName(A[:-3])


class Armas(unittest.TestCase):
    def test_roundtrip_e_troca(self):
        b = armas(['Moderate Blade', 'Wasabi'])
        self.assertEqual(T.BladeName(b).build(), b)
        novo = T.apply_armas(b, {0: 'Lâmina Moderada'})
        self.assertEqual(T.BladeName(novo).strings, ['Lâmina Moderada', 'Wasabi'])

    def test_indice_invalido(self):
        with self.assertRaises(FormatError):
            T.apply_armas(armas(['a']), {5: 'b'})


if __name__ == '__main__':
    unittest.main()
