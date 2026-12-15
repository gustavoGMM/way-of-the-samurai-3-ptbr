"""blob.py - strings de falas nos scripts de IA `US\\Transition\\As*.l` e no `AsPackFile.l`.

Formato (ver .claude/specs/falas-transition-wos3.md): u32[3] do blob = `sec`; em `sec`:
u32 flags, 0, 0, `pool`, depois uma tabela de u32 (offsets relativos ao pool) até `pool`.
O pool vai até o fim do arquivo: strings UTF-16LE com NUL. Valor == tamanho do pool = sem string.
Só biblioteca padrão; recebe e devolve bytes.
"""
import struct


class FormatError(ValueError):
    pass


class Blob:
    def __init__(self, raw: bytes):
        if len(raw) < 16:
            raise FormatError('arquivo curto demais')
        self.raw = raw
        self.sec = struct.unpack_from('<I', raw, 12)[0]
        if not 16 <= self.sec <= len(raw) - 16:
            raise FormatError('seção de strings fora do arquivo')
        self.pool = struct.unpack_from('<I', raw, self.sec + 12)[0]
        self.tab_start = self.sec + 16
        if not self.tab_start <= self.pool <= len(raw) or (self.pool - self.tab_start) % 4:
            raise FormatError('pool/tabela inconsistentes')
        n = (self.pool - self.tab_start) // 4
        self.table = list(struct.unpack_from('<%dI' % n, raw, self.tab_start))
        self.pool_len = len(raw) - self.pool
        self.strings, self._starts = [], []
        o = self.pool
        while o < len(raw):
            e = o
            while raw[e:e + 2] != b'\0\0':
                e += 2
                if e >= len(raw):
                    raise FormatError('string sem NUL')
            self._starts.append(o - self.pool)
            self.strings.append(raw[o:e].decode('utf-16le'))
            o = e + 2
        index = {s: i for i, s in enumerate(self._starts)}
        try:
            # índice na lista de strings, ou None para "sem string"
            self.ptr = [None if t == self.pool_len else index[t] for t in self.table]
        except KeyError as ex:
            raise FormatError('ponteiro fora do pool: %s' % ex)
        if set(i for i in self.ptr if i is not None) != set(range(len(self.strings))):
            raise FormatError('há strings no pool sem ponteiro')
        if self.build() != raw:
            raise FormatError('não reconstrói idêntico')

    def build(self, strings=None) -> bytes:
        strs = self.strings if strings is None else strings
        if len(strs) != len(self.strings):
            raise FormatError('número de strings mudou')
        enc = [s.encode('utf-16le') + b'\0\0' for s in strs]
        starts, pos = [], 0
        for e in enc:
            starts.append(pos)
            pos += len(e)
        table = [pos if i is None else starts[i] for i in self.ptr]
        head = bytearray(self.raw[:self.tab_start])
        return bytes(head) + struct.pack('<%dI' % len(table), *table) + b''.join(enc)


class Pack:
    """AsPackFile.l: u32 n · u32 0x10 · 0 · 0 · n×(off_nome, off_dados) · nomes · blocos contíguos."""

    def __init__(self, raw: bytes):
        self.n, hs = struct.unpack_from('<II', raw, 0)
        if hs != 0x10:
            raise FormatError('cabeçalho do pack inesperado')
        ents = [struct.unpack_from('<II', raw, 0x10 + 8 * i) for i in range(self.n)]
        self.names = []
        for no, _ in ents:
            self.names.append(raw[no:raw.index(b'\0', no)].decode('ascii'))
        self.name_off = [no for no, _ in ents]
        starts = sorted(set(do for _, do in ents))
        self.data_start = starts[0]
        bounds = starts + [len(raw)]
        self.block_of = [starts.index(do) for _, do in ents]   # nome -> índice do bloco
        self.blocks = [raw[bounds[i]:bounds[i + 1]] for i in range(len(starts))]
        self.head = raw[:self.data_start]
        if self.build() != raw:
            raise FormatError('pack não reconstrói idêntico')

    def build(self, blocks=None) -> bytes:
        blocks = self.blocks if blocks is None else blocks
        if len(blocks) != len(self.blocks):
            raise FormatError('número de blocos mudou')
        offs, pos = [], self.data_start
        for b in blocks:
            offs.append(pos)
            pos += len(b)
        head = bytearray(self.head)
        for i, bi in enumerate(self.block_of):
            struct.pack_into('<I', head, 0x10 + 8 * i + 4, offs[bi])
        return bytes(head) + b''.join(blocks)
