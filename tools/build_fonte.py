#!/usr/bin/env python3
"""Gera um US.bra com a fonte pt-BR, SEM tocar no original (lê o US.bra, escreve em --saida).

Uso:  python -I tools/build_fonte.py --us-bra CAMINHO/US.bra --saida games/wos3/build
Escreve: US.bra (novo), manifesto.json (SHA-256 do original e do novo), conferencia.png.
Recusa entrada cujo SHA-256 não seja o do US.bra original conhecido (game.yaml), a menos
que se passe --aceitar-hash-desconhecido.
"""
import argparse
import csv
import hashlib
import json
import os
import struct
import sys
import zlib

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'src', 'wos3_adotado'))
import wos3_bra as B  # noqa: E402
import wos3_sx as S  # noqa: E402
from wos3_fonte import fonte as F  # noqa: E402
from wos3_texto import gametext as G  # noqa: E402
from wos3_texto import tabelas2 as T2
S.FUNCOES_TEXTO = S.FUNCOES_TEXTO | {'SetSelif', 'InfoPlate'}  # falas de parceiros e avisos de fase
from wos3_texto import tabelas as T  # noqa: E402
from wos3_ai import blob as AI  # noqa: E402

ORIGINAL_SHA256 = '834dfccf819dbf5cba771987c391e80fdbb1cd4911f72531fcdca32163d5f300'
NIF = 'US\\Font\\FontTexture.nif'
DB = 'US\\Font\\FontDatabase.l'
GT = 'US\\GameText\\GameText.l'
ITENS = 'US\\Item\\ItemName.l'
ARMAS = 'US\\Weapon\\Bladename.l'
TRANS = 'US\\Transition\\'
PACK = TRANS + 'AsPackFile.l'
TRANS_FORA = {TRANS + 'DefinitionToseiString.l'}  # outro formato
TESTE = 'Não é você, João! Ação à luz. Ânimo, Épico, Íris, Órfão, Útil, Cão, Çà, ê ô ü Õ Ã'


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def ler_csv(caminho):
    """Mesmo formato do traducao_falas.csv (colunas original,traducao). Só para o teste in-game."""
    m = {}
    with open(caminho, newline='', encoding='utf-8-sig') as g:
        for r in csv.DictReader(g):
            t = (r.get('traducao') or '').replace('\r\n', '~n').replace('\n', '~n').strip('\r')
            if t.strip():
                m[r['original']] = t
    return m


def trocas_de_script(f, ents, trad):
    repl, usadas = {}, set()
    for e in ents:
        if not e.name.lower().endswith('.sx'):
            continue
        b = B.read_file(f, e)
        try:
            toks = S.parse(b)
        except ValueError:  # opcodes 0x33/0x53 ainda não decifrados: o script fica intacto
            continue
        cn = S.call_names(toks)
        subs = {i: trad[t.text] for i, t in enumerate(toks)
                if t.op == 0x22 and cn.get(i) in S.FUNCOES_TEXTO and t.text in trad}
        if subs:
            usadas |= {toks[i].text for i in subs}
            repl[e.name] = S.build(b, toks, S.make_new_tokens(toks, subs))
    return repl, [k for k in trad if k not in usadas]


def ler_tsv(caminho):
    """id<TAB>texto, uma por linha; '\\n' vira quebra de linha real. Linhas vazias/# ignoradas."""
    m = {}
    with open(caminho, encoding='utf-8') as f:
        for n, linha in enumerate(f, 1):
            linha = linha.rstrip('\n').rstrip('\r')
            if not linha.strip() or linha.startswith('#'):
                continue
            i, _, t = linha.partition('\t')
            if not i.isdigit() or not _:
                sys.exit('%s:%d linha inválida' % (caminho, n))
            if int(i) in m:
                sys.exit('%s:%d ID %s repetido' % (caminho, n, i))
            m[int(i)] = t.replace('\\n', '\n')
    return m


def ler_itens(caminho):
    """idx<TAB>nome<TAB>descrição<TAB>mensagem (campo vazio = mantém o original); '\\n' vira quebra de linha."""
    m = {}
    with open(caminho, encoding='utf-8') as f:
        for n, linha in enumerate(f, 1):
            linha = linha.rstrip('\n').rstrip('\r')
            if not linha.strip() or linha.startswith('#'):
                continue
            p = linha.split('\t')
            p += [''] * (4 - len(p))  # campos finais vazios podem ter perdido o TAB
            if len(p) != 4 or not p[0].isdigit():
                sys.exit('%s:%d linha inválida (esperado 4 campos)' % (caminho, n))
            if int(p[0]) in m:
                sys.exit('%s:%d item %s repetido' % (caminho, n, p[0]))
            m[int(p[0])] = tuple(c.replace('\\n', '\n') if c != '' else None for c in p[1:])
    return m


def ler_memoria(caminho):
    """en<TAB>pt por linha (\\n = quebra real, \\t = tab); tradução por texto exato."""
    m = {}
    un = lambda s: s.replace('\\n', '\n').replace('\\t', '\t')  # noqa: E731
    with open(caminho, encoding='utf-8') as f:
        for n, linha in enumerate(f, 1):
            linha = linha.rstrip('\n').rstrip('\r')
            if not linha.strip() or linha.startswith('#'):
                continue
            p = linha.split('\t')
            if len(p) != 2:
                sys.exit('%s:%d linha inválida (esperado en<TAB>pt)' % (caminho, n))
            if un(p[0]) in m:
                sys.exit('%s:%d texto repetido' % (caminho, n))
            m[un(p[0])] = un(p[1])
    return m


def traduz_blob(raw, mem, charset, rotulo, avisos):
    """Devolve (novos bytes, nº de strings trocadas); raw sem strings da memória -> (raw, 0)."""
    b = AI.Blob(raw)
    novo, n = list(b.strings), 0
    for i, s in enumerate(b.strings):
        pt = mem.get(s)
        if pt is None:
            continue
        sem_nl = lambda x: [c for c in T.placeholders(x) if c != '\n']  # quebras podem mudar (requebra); %s etc. não
        if sem_nl(s) != sem_nl(pt):
            sys.exit('%s: "%s" -> códigos diferentes: %r' % (rotulo, s[:40], pt[:40]))
        falta = sorted({c for c in pt if c != '\n' and ord(c) not in charset})
        if falta:
            sys.exit('%s: "%s" caracteres sem glifo: %s' % (rotulo, pt[:40], ' '.join(falta)))
        if len(s) >= 12 and len(pt) > 1.5 * len(s):
            avisos.append('%s: muito mais longo (%d > %d): %r' % (rotulo, len(pt), len(s), pt[:40]))
        novo[i] = pt
        n += 1
    return (b.build(novo), n) if n else (raw, 0)


def write_png(path, rows, scale=4):
    h, w = len(rows), len(rows[0])
    raw = b''.join(b'\0' + bytes(v for v in r for _ in range(scale)) for r in rows for _ in range(scale))
    def chunk(t, d):
        c = struct.pack('>I', len(d)) + t + d
        return c + struct.pack('>I', zlib.crc32(t + d))
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w * scale, h * scale, 8, 0, 0, 0, 0)) +
                chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--espaco', type=int, default=10, help='largura do espaço no atlas (original 18; 0 = não altera)')
    ap.add_argument('--us-bra', required=True)
    ap.add_argument('--saida', required=True)
    ap.add_argument('--csv', help='opcional: aplica também estas falas (teste in-game)')
    ap.add_argument('--gametext', help='opcional: TSV id<TAB>texto com a tradução do GameText.l')
    ap.add_argument('--itens', help='opcional: TSV idx<TAB>nome<TAB>descrição<TAB>mensagem (ItemName.l)')
    ap.add_argument('--nifs', help='opcional: pasta com NIFs de UI já editados (X.nif -> US\\UI\\X.nif)')
    ap.add_argument('--acessorios', help='opcional: TSV en<TAB>pt (AccessroyText.l)')
    ap.add_argument('--trabalhos', help='opcional: TSV en<TAB>pt (DefinitionToseiString.l)')
    ap.add_argument('--npcnomes', help='opcional: TSV en<TAB>pt (NPCNameData.l)')
    ap.add_argument('--armas', help='opcional: TSV idx<TAB>nome (Bladename.l)')
    ap.add_argument('--falas', help='opcional: TSV en<TAB>pt (tradução por texto das falas de Transition\\\\*.l)')
    ap.add_argument('--aceitar-hash-desconhecido', action='store_true')
    a = ap.parse_args()
    src = a.us_bra
    h0 = sha(src)
    if h0 != ORIGINAL_SHA256 and not a.aceitar_hash_desconhecido:
        sys.exit('SHA-256 do US.bra (%s) não é o do original conhecido; não vou gerar.' % h0)
    os.makedirs(a.saida, exist_ok=True)
    with open(src, 'rb') as f:
        _h, _e, ents = B.read_toc(f, os.path.getsize(src))
        by = {e.name: e for e in ents}
        nif0, db0 = B.read_file(f, by[NIF]), B.read_file(f, by[DB])
    nif1, db1, rep = F.apply(nif0, db0)
    # Espaço entre palavras mais estreito (18 -> ESPACO px do atlas): a fonte é condensada e o
    # espaço original deixava as falas pt-BR com buracos largos entre as palavras.
    _db = F.FontDb(db1)
    _sp = _db.find(0x20)
    if _sp is not None and a.espaco:
        _sp[3] = a.espaco
        db1 = _db.to_bytes()
    extra = {}
    if a.csv:
        with open(src, 'rb') as f:
            _h, _e, ents2 = B.read_toc(f, os.path.getsize(src))
            extra, nao = trocas_de_script(f, ents2, ler_csv(a.csv))
        rep['scripts_alterados'] = len(extra)
        rep['falas_nao_encontradas'] = len(nao)
    if a.gametext:
        with open(src, 'rb') as f:
            _h, _e, ents3 = B.read_toc(f, os.path.getsize(src))
            gt0 = B.read_file(f, {e.name: e for e in ents3}[GT])
        charset = {r[0] for r in F.FontDb(db1).recs}
        trad = ler_tsv(a.gametext)
        gt1, avisos = G.apply(gt0, trad, charset)
        extra[GT] = gt1
        rep['gametext_traduzidos'] = len(trad)
        rep['gametext_avisos'] = avisos
    if a.itens or a.armas:
        charset = {r[0] for r in F.FontDb(db1).recs}
        with open(src, 'rb') as f:
            _h, _e, ents4 = B.read_toc(f, os.path.getsize(src))
            by4 = {e.name: e for e in ents4}
            if a.itens:
                trad = ler_itens(a.itens)
                extra[ITENS] = T.apply_itens(B.read_file(f, by4[ITENS]), trad, charset)
                rep['itens_traduzidos'] = len(trad)
            if a.armas:
                trad = ler_tsv(a.armas)
                extra[ARMAS] = T.apply_armas(B.read_file(f, by4[ARMAS]), trad, charset)
                rep['armas_traduzidas'] = len(trad)
    for opc, caminho, cls in ((a.acessorios, 'US\\Accessory\\AccessroyText.l', 'Accessory'),
                              (a.npcnomes, 'US\\NPCName\\NPCNameData.l', 'NpcNames'),
                              (a.trabalhos, 'US\\Transition\\DefinitionToseiString.l', 'Trabalhos')):
        if not opc:
            continue
        charset = {r[0] for r in F.FontDb(db1).recs}
        mem = {}
        for linha in open(opc, encoding='utf-8'):
            linha = linha.rstrip('\n')
            if '\t' in linha:
                k, v = linha.split('\t', 1)
                mem[k] = v.replace('\\n', '\n')
        with open(src, 'rb') as f:
            _h, _e, ents6 = B.read_toc(f, os.path.getsize(src))
            raw6 = B.read_file(f, {e.name: e for e in ents6}[caminho])
        tb = getattr(T2, cls)(raw6)
        subs = {}
        for i, t in enumerate(tb.strings()):
            if t in mem and mem[t] != t:
                novo = mem[t]
                faltam = {c for c in novo if c != '\n' and ord(c) not in charset}
                if faltam:
                    raise SystemExit('%s: caracteres sem glifo %r em %r' % (caminho, faltam, novo))
                if novo.count('\n') != t.count('\n'):
                    raise SystemExit('%s: quebras de linha diferentes em %r' % (caminho, t))
                subs[i] = novo
        extra[caminho] = tb.build(subs)
        rep[cls + '_traduzidos'] = len(subs)
    if a.nifs:
        with open(src, 'rb') as f:
            _h, _e, entsN = B.read_toc(f, os.path.getsize(src))
        nomes = {e.name for e in entsN}
        for fn in sorted(os.listdir(a.nifs)):
            alvo = 'US\\UI\\' + fn
            if fn.endswith('.nif') and alvo in nomes:
                extra[alvo] = open(os.path.join(a.nifs, fn), 'rb').read()
                rep.setdefault('nifs_ui', []).append(fn)
            else:
                raise SystemExit('NIF desconhecido: ' + fn)
    if a.falas:
        charset = {r[0] for r in F.FontDb(db1).recs}
        mem = ler_memoria(a.falas)
        avisos, tot, arqs = [], 0, 0
        with open(src, 'rb') as f:
            _h, _e, ents5 = B.read_toc(f, os.path.getsize(src))
            for e in ents5:
                if not e.name.startswith(TRANS) or e.name in TRANS_FORA:
                    continue
                raw = B.read_file(f, e)
                if e.name == PACK:
                    pk = AI.Pack(raw)
                    blocos = []
                    for k, bl in enumerate(pk.blocks):
                        nb, n = traduz_blob(bl, mem, charset, '%s[%d]' % (e.name, k), avisos)
                        blocos.append(nb)
                        tot += n
                    novo = pk.build(blocos)
                    if novo != raw:
                        extra[e.name] = novo
                        arqs += 1
                    continue
                novo, n = traduz_blob(raw, mem, charset, e.name, avisos)
                if n:
                    extra[e.name] = novo
                    tot += n
                    arqs += 1
        rep['falas_memoria'] = len(mem)
        rep['falas_strings_trocadas'] = tot
        rep['falas_arquivos'] = arqs
        rep['falas_avisos'] = avisos[:50]
    dst = os.path.join(a.saida, 'US.bra')
    trocas = {NIF: nif1, DB: db1, **extra}
    B.pack(src, trocas, dst)
    n = B.verify(dst, trocas)
    # conferência: os demais arquivos têm de continuar idênticos
    with open(src, 'rb') as f, open(dst, 'rb') as g:
        _h, _e, e0 = B.read_toc(f, os.path.getsize(src))
        _h, _e, e1 = B.read_toc(g, os.path.getsize(dst))
        assert [e.name for e in e0] == [e.name for e in e1]
        d1 = {e.name: e for e in e1}
        for e in e0:
            if e.name in trocas:
                continue
            assert B.read_file(f, e) == B.read_file(g, d1[e.name]), e.name
    rows = F.render_text(nif1, db1, TESTE)
    write_png(os.path.join(a.saida, 'conferencia.png'), rows)
    man = {'original_sha256': h0, 'novo_sha256': sha(dst), 'arquivos_no_bra': n,
           'trocados': sorted(trocas), 'relatorio': rep, 'tamanho_novo': os.path.getsize(dst)}
    with open(os.path.join(a.saida, 'manifesto.json'), 'w') as f:
        json.dump(man, f, indent=2)
    print(json.dumps(man, indent=2))


if __name__ == '__main__':
    main()
