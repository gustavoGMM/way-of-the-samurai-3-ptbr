"""Testes de wos3_ai.blob com dados sintéticos. Rodar: python3 -I tests/test_blob.py"""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from wos3_ai import blob as B  # noqa: E402


def mk(strings, ptr, extra=b'\xAA' * 8):
    """blob sintético: 16 B de cabeçalho, extra, seção (flags,0,0,pool,tabela), pool."""
    sec = 16 + len(extra)
    ts = sec + 16
    pool = ts + 4 * len(ptr)
    enc = [s.encode('utf-16le') + b'\0\0' for s in strings]
    starts, p = [], 0
    for e in enc:
        starts.append(p)
        p += len(e)
    tab = [p if i is None else starts[i] for i in ptr]
    head = struct.pack('<IIII', 1, 0, 0, sec) + extra
    return head + struct.pack('<IIII', 0x1003f, 0, 0, pool) + struct.pack('<%dI' % len(tab), *tab) + b''.join(enc)


RAW = mk(['One', 'Two\nlines', 'Três'], [0, 1, 1, None, 2])


class BlobT(unittest.TestCase):
    def test_roundtrip(self):
        self.assertEqual(B.Blob(RAW).build(), RAW)

    def test_troca_muda_tamanho_e_ponteiros(self):
        b = B.Blob(RAW)
        novo = b.build(['Um', 'Dois\nlinhas longas', 'Três'])
        b2 = B.Blob(novo)
        self.assertEqual(b2.strings, ['Um', 'Dois\nlinhas longas', 'Três'])
        self.assertEqual(b2.ptr, b.ptr)                    # tabela aponta para as mesmas strings
        self.assertEqual(novo[:b.tab_start], RAW[:b.tab_start][:b.tab_start])  # cabeçalho intacto

    def test_string_sem_ponteiro_e_erro(self):
        raw = mk(['a', 'b'], [0])
        with self.assertRaises(B.FormatError):
            B.Blob(raw)

    def test_numero_de_strings_fixo(self):
        with self.assertRaises(B.FormatError):
            B.Blob(RAW).build(['x'])


class PackT(unittest.TestCase):
    def mkpack(self):
        names = [b'A\0', b'B\0', b'C\0']
        blobs = [b'11', b'2222', b'333']
        n = 3
        name_base = 0x10 + 8 * n
        no, p = [], name_base
        for x in names:
            no.append(p)
            p += len(x)
        data0 = p
        offs = [data0, data0 + 2, data0 + 2]            # B e C são apelidos do mesmo bloco
        head = struct.pack('<IIII', n, 0x10, 0, 0) + b''.join(struct.pack('<II', no[i], offs[i]) for i in range(n))
        return head + b''.join(names) + blobs[0] + blobs[1]

    def test_roundtrip_e_realocacao(self):
        raw = self.mkpack()
        pk = B.Pack(raw)
        self.assertEqual(pk.names, ['A', 'B', 'C'])
        self.assertEqual(len(pk.blocks), 2)
        novo = pk.build([b'1111111', pk.blocks[1]])
        pk2 = B.Pack(novo)
        self.assertEqual(pk2.blocks, [b'1111111', b'2222'])
        self.assertEqual(pk2.block_of, pk.block_of)


if __name__ == '__main__':
    unittest.main()
