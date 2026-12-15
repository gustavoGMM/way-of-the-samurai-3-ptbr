import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src', 'wos3_adotado'))
import wos3_sx as S


def script(body):
    n = len(body)
    return b'TH00' + struct.pack('<IIII', 0, n, n, 0) + body


def test_ops2_roundtrip():
    texto = 'Oi'.encode('utf-16le')
    body = bytes([0x32, 0x33, 0, 0]) + bytes([0x23]) + struct.pack('<i', 0) + bytes([0x53, 3, 0, 0, 0x22]) + struct.pack('<H', 2) + texto
    b = script(body)
    toks = S.parse(b)
    assert [t.op for t in toks] == [0x32, 0x33, 0x23, 0x53, 0x00, 0x22]
    assert S.build(b, toks, toks) == b


if __name__ == '__main__':
    test_ops2_roundtrip()
    print('ok')
