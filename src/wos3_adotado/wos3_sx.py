#!/usr/bin/env python3
"""wos3_sx.py - extrai e reinsere as falas dos scripts .sx de Way of the Samurai 3.

  python wos3_sx.py extrair <pasta_com_sx> <falas.csv>
  python wos3_sx.py aplicar <pasta_com_sx> <falas.csv> <pasta_saida>

Formato do .sx (descoberto por engenharia reversa, conferido em varios arquivos):
  cabecalho de 20 bytes ('TH00', 0, tamanho_do_codigo, tamanho_do_codigo, 0)
  depois uma sequencia de "instrucoes":
    00 20 30 31 32 34 35 36 37 51 52 54  -> 1 byte
    21 23 24 25                          -> 1 byte + 4 bytes (int/float)
    22                                   -> texto: u16 n + n caracteres UTF-16LE
    38 39 50                             -> u16 n com sinal: n>=0 nome ASCII de n bytes;
                                            n<0 referencia para tras (n bytes) a um nome anterior
  O operando de 0x23 e um salto relativo (a partir do fim da instrucao).
Ao trocar um texto por outro de tamanho diferente, os saltos e as referencias que
atravessam o texto sao recalculados.
"""
import csv
import os
import struct
import sys

HDR = 0x14
OPS0 = {0x00, 0x20, 0x30, 0x31, 0x32, 0x34, 0x35, 0x36, 0x37, 0x51, 0x52, 0x54}
OPS4 = {0x21, 0x23, 0x24, 0x25}
OPSNAME = {0x38, 0x39, 0x50}
OPS2 = {0x33, 0x53}  # EXTENSÃO (2026-12-15): opcode + u16 (decifrado em 32 scripts); ver README
# funcoes cujo texto aparece na tela
FUNCOES_TEXTO = {'SetTelopTable', 'SetTalkSelect'}


class Tok:
    __slots__ = ('op', 'raw', 'text', 'name', 'ref')

    def __init__(self, op, raw=None, text=None, name=None, ref=None):
        self.op, self.raw, self.text, self.name, self.ref = op, raw, text, name, ref


def parse(b):
    if b[:4] != b'TH00':
        raise ValueError('nao e um script TH00')
    toks, pos = [], HDR
    while pos < len(b):
        op = b[pos]
        if op in OPS0:
            toks.append(Tok(op)); pos += 1
        elif op in OPS4:
            toks.append(Tok(op, raw=b[pos + 1:pos + 5])); pos += 5
        elif op in OPS2:
            toks.append(Tok(op, raw=b[pos + 1:pos + 3])); pos += 3
        elif op == 0x22:
            n = struct.unpack('<H', b[pos + 1:pos + 3])[0]
            toks.append(Tok(op, text=b[pos + 3:pos + 3 + 2 * n].decode('utf-16le'))); pos += 3 + 2 * n
        elif op in OPSNAME:
            n = struct.unpack('<h', b[pos + 1:pos + 3])[0]
            if n >= 0:
                toks.append(Tok(op, name=b[pos + 3:pos + 3 + n])); pos += 3 + n
            else:
                toks.append(Tok(op, ref=n)); pos += 3
        else:
            raise ValueError('instrucao desconhecida 0x%02x no offset %d' % (op, pos))
    return toks


def size_of(t):
    if t.op in OPS0:
        return 1
    if t.op in OPS4:
        return 5
    if t.op in OPS2:
        return 3
    if t.op == 0x22:
        return 3 + 2 * len(t.text)
    return 3 + (len(t.name) if t.name is not None else 0)


def positions(toks):
    pos, out = HDR, []
    for t in toks:
        out.append(pos)
        pos += size_of(t)
    out.append(pos)
    return out


def call_names(toks):
    """para cada token de texto, o nome da funcao que o recebe"""
    pos = positions(toks)
    idx = {p: i for i, p in enumerate(pos)}

    def name_of(i):
        t = toks[i]
        if t.name is not None:
            return t.name.decode('latin1')
        return toks[idx[pos[i] + t.ref]].name.decode('latin1')
    res = {}
    for i, t in enumerate(toks):
        if t.op == 0x22:
            j = i + 1
            while j < len(toks) and toks[j].op != 0x50:
                j += 1
            res[i] = name_of(j) if j < len(toks) else ''
    return res


def build(b, toks_old, toks_new):
    """serializa toks_new, recalculando saltos e referencias (que apontam para tokens de toks_old)"""
    n = len(toks_new)
    old_pos = positions(toks_old)
    old_idx = {p: i for i, p in enumerate(old_pos)}
    # alvo (indice de token) de cada salto/referencia, conforme o arquivo original
    target = {}
    for i, t in enumerate(toks_old):
        if t.op == 0x23:
            L = struct.unpack('<i', t.raw)[0]
            target[i] = old_idx[old_pos[i] + 5 + L]
        elif t.op in OPSNAME and t.ref is not None:
            target[i] = old_idx[old_pos[i] + t.ref]
    toks = list(toks_new)
    for _ in range(50):  # repete se alguma referencia precisar virar nome inline
        pos = positions(toks)
        changed = False
        for i, t in enumerate(toks):
            if t.op in OPSNAME and t.ref is not None:
                d = pos[target[i]] - pos[i]
                if d < -32768:
                    src = toks[target[i]]
                    toks[i] = Tok(t.op, name=src.name)
                    changed = True
        if not changed:
            break
    else:
        raise RuntimeError('nao consegui estabilizar as referencias')
    pos = positions(toks)
    out = bytearray(b[:HDR])
    for i, t in enumerate(toks):
        if t.op in OPS0:
            out.append(t.op)
        elif t.op == 0x23:
            L = pos[target[i]] - (pos[i] + 5)
            out += bytes([0x23]) + struct.pack('<i', L)
        elif t.op in OPS4:
            out += bytes([t.op]) + t.raw
        elif t.op in OPS2:
            out += bytes([t.op]) + t.raw
        elif t.op == 0x22:
            out += bytes([0x22]) + struct.pack('<H', len(t.text)) + t.text.encode('utf-16le')
        elif t.ref is not None:
            out += bytes([t.op]) + struct.pack('<h', pos[target[i]] - pos[i])
        else:
            out += bytes([t.op]) + struct.pack('<h', len(t.name)) + t.name
    code = len(out) - HDR
    old_code = len(b) - HDR
    # CORREÇÃO (2026-12-15): o campo em 8 é o tamanho do código SEM o preenchimento final (0..3 bytes menor
    # que o de 12). Antes só era atualizado se igual a old_code; nos outros 3/4 dos scripts ficava velho e,
    # quando o script encolhia, o interpretador lia além do fim (crash ao pular a intro).
    folga = old_code - struct.unpack('<I', b[8:12])[0]
    out[8:12] = struct.pack('<I', code - folga)
    out[12:16] = struct.pack('<I', code)
    return bytes(out)


def make_new_tokens(toks, subs):
    """subs: {indice_do_token: novo_texto}"""
    res = []
    for i, t in enumerate(toks):
        if i in subs and t.op == 0x22:
            res.append(Tok(0x22, text=subs[i]))
        else:
            res.append(t)
    return res


# ------------------------------------------------------------------ linha de comando
def listar(pasta):
    for raiz, _, nomes in os.walk(pasta):
        for n in sorted(nomes):
            if n.lower().endswith('.sx'):
                yield os.path.join(raiz, n)


def cmd_extrair(pasta, saida):
    linhas, erros = [], 0
    hist = {}
    for p in sorted(listar(pasta)):
        rel = os.path.relpath(p, pasta).replace('\\', '/')
        b = open(p, 'rb').read()
        try:
            toks = parse(b)
        except ValueError as e:
            print('!!', rel, e)
            erros += 1
            continue
        cn = call_names(toks)
        for i, t in enumerate(toks):
            if t.op == 0x22:
                h = hist.setdefault(cn.get(i, ''), [0, []])
                h[0] += 1
                if len(h[1]) < 2:
                    h[1].append(t.text[:40])
                if cn.get(i) in FUNCOES_TEXTO:
                    linhas.append([rel, i, cn[i], t.text, ''])
    with open(saida, 'w', newline='', encoding='utf-8-sig') as g:
        w = csv.writer(g)
        w.writerow(['arquivo', 'indice', 'funcao', 'original', 'traducao'])
        w.writerows(linhas)
    print('falas extraidas:', len(linhas), '| scripts com erro:', erros, '->', saida)
    print()
    print('Textos por funcao (copie e cole esta lista no chat):')
    for k, (n, ex) in sorted(hist.items(), key=lambda kv: -kv[1][0]):
        print('  %-28s %6d  %s' % (k, n, ex))


def cmd_aplicar(pasta, csvp, saida):
    por_arq = {}
    with open(csvp, newline='', encoding='utf-8-sig') as g:
        for r in csv.DictReader(g):
            if r['traducao'].strip():
                por_arq.setdefault(r['arquivo'], {})[int(r['indice'])] = r['traducao']
    n = 0
    for rel, subs in por_arq.items():
        src = os.path.join(pasta, *rel.split('/'))
        b = open(src, 'rb').read()
        toks = parse(b)
        novo = build(b, toks, make_new_tokens(toks, subs))
        dst = os.path.join(saida, *rel.split('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(novo)
        n += len(subs)
    print('scripts reescritos:', len(por_arq), '| falas aplicadas:', n, '->', saida)


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == 'extrair':
        cmd_extrair(a[1], a[2])
    elif len(a) == 4 and a[0] == 'aplicar':
        cmd_aplicar(a[1], a[2], a[3])
    else:
        print(__doc__)
