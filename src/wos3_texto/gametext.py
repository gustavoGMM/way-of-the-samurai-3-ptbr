"""gametext.py - ler e regravar tabelas de texto `.l` do tipo ponteiros + pool UTF-16 (GameText.l).

Formato (decifrado em cópia, ver .claude/specs/gametext-menus-wos3.md):
  u32 n · u32 base · n x u32 offsets (relativos a `base`) · pool de strings UTF-16LE com NUL.
A tabela não é monotônica e muitos ponteiros repetem. Uma "string" aqui é uma entrada do pool.
Só biblioteca padrão. Recebe e devolve bytes; não toca em arquivos do jogo.
"""
import re
import struct


class FormatError(ValueError):
    pass


class GameText:
    def __init__(self, raw: bytes):
        if len(raw) < 8:
            raise FormatError('arquivo curto demais')
        self.n, self.base = struct.unpack_from('<II', raw, 0)
        pool_start = 8 + 4 * self.n
        if self.base != 8 or pool_start > len(raw):
            raise FormatError('cabeçalho inesperado')
        self.offs = list(struct.unpack_from('<%dI' % self.n, raw, 8))
        self.strings, starts, o = [], [], pool_start
        while o < len(raw):
            e = o
            while raw[e:e + 2] != b'\0\0':
                e += 2
                if e >= len(raw):
                    raise FormatError('string sem NUL no fim do arquivo')
            starts.append(o)
            self.strings.append(raw[o:e].decode('utf-16le'))
            o = e + 2
        index = {s: i for i, s in enumerate(starts)}
        try:
            self.ptr = [index[self.base + x] for x in self.offs]  # id do ponteiro -> índice da string
        except KeyError as ex:
            raise FormatError('ponteiro fora do pool: %s' % ex)
        if self.build() != raw:
            raise FormatError('não reconstrói idêntico; formato diferente do esperado')

    def build(self, strings=None) -> bytes:
        strs = self.strings if strings is None else strings
        if len(strs) != len(self.strings):
            raise FormatError('número de strings mudou')
        enc = [s.encode('utf-16le') for s in strs]
        pos, starts = 8 + 4 * self.n, []
        for e in enc:
            starts.append(pos)
            pos += len(e) + 2
        out = bytearray(struct.pack('<II', self.n, self.base))
        for i in self.ptr:
            out += struct.pack('<I', starts[i] - self.base)
        for e in enc:
            out += e + b'\0\0'
        return bytes(out)


# Controles que NÃO podem mudar: formatos printf (%d, %s, %02d...) e quebra de linha real.
# Textos entre [colchetes] ou <ângulos> são nomes exibidos e podem ser traduzidos; só conferimos
# que o número de colchetes/ângulos se mantém.
# '%' colado num dígito ("50% for 30 secs") é porcentagem em prosa, não formato printf.
PLACEHOLDER = re.compile(r'(?<!\d)%[-+ 0#]*\d*(?:\.\d+)?[a-zA-Z]|\n')


def placeholders(s: str):
    return PLACEHOLDER.findall(s)


def validate(strings, trad: dict, charset=None, max_ratio=1.35):
    """trad: {índice da string: texto pt}. Devolve (erros, avisos); erros impedem gravar."""
    erros, avisos = [], []
    for i, pt in trad.items():
        if not isinstance(i, int) or not 0 <= i < len(strings):
            erros.append('ID inexistente: %r' % (i,))
            continue
        en = strings[i]
        if placeholders(en) != placeholders(pt):
            erros.append('#%d placeholders diferentes: %r -> %r' % (i, placeholders(en), placeholders(pt)))
        if any(en.count(c) != pt.count(c) for c in '[]<>'):
            erros.append('#%d colchetes/ângulos diferentes: %r' % (i, pt[:40]))
        if '\0' in pt:
            erros.append('#%d contém NUL' % i)
        if charset is not None:
            falta = sorted({c for c in pt if c != '\n' and ord(c) not in charset})
            if falta:
                erros.append('#%d caracteres sem glifo: %s' % (i, ' '.join(falta)))
        if len(en) >= 6 and len(pt) > max_ratio * len(en):
            avisos.append('#%d mais longo (%d > %d): %r' % (i, len(pt), len(en), pt[:40]))
    return erros, avisos


def apply(raw: bytes, trad: dict, charset=None):
    gt = GameText(raw)
    erros, avisos = validate(gt.strings, trad, charset)
    if erros:
        raise FormatError('; '.join(erros[:8]) + (' ...' if len(erros) > 8 else ''))
    new = list(gt.strings)
    for i, pt in trad.items():
        new[i] = pt
    return gt.build(new), avisos
