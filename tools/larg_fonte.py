"""Largura em pixels (unidades do atlas) de textos na fonte do jogo, para checar se cabem nas caixas."""
import struct


def carrega(caminho='/tmp/fontdb.l'):
    raw = open(caminho, 'rb').read()
    n = struct.unpack_from('<H', raw, 0)[0]
    return {struct.unpack_from('<4H', raw, 8 + 8 * i)[0]: struct.unpack_from('<4H', raw, 8 + 8 * i)[3] for i in range(n)}


def largura(w, s):
    return sum(w.get(ord(c), 12) for c in s)
