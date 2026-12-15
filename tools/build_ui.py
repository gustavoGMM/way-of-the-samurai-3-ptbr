#!/usr/bin/env python3
"""Aplica rótulos pt-BR em US\\LangSprites.nif (dentro do GL.bra), sem tocar no original.

Uso: python -I tools/build_ui.py --gl-bra CAMINHO/GL.bra.original --saida games/wos3/build \
        --rotulos games/wos3/corpus/langsprites_pt.json
Escreve GL.bra novo em --saida. Precisa do Pillow (ver ADR-003).
"""
import argparse
import hashlib
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'src', 'wos3_adotado'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wos3_bra as B  # noqa: E402
from wos3_ui import rgba as R  # noqa: E402

NAME = 'US\\LangSprites.nif'


def cor_do_texto(t, x, y, w, h):
    """Média dos 25% pixels opacos mais claros da região (cor de preenchimento do rótulo original)."""
    px = [t.get(i, j) for j in range(y, y + h) for i in range(x, x + w)]
    px = [p for p in px if p[3] > 240 and p[0] + p[1] + p[2] > 120]
    if not px:
        return (230, 220, 180)
    px.sort(key=lambda p: -(p[0] + p[1] + p[2]))
    top = px[:max(1, len(px) // 4)]
    return tuple(sum(p[k] for p in top) // len(top) for k in range(3))


def main():
    import rotulos_pillow as P
    ap = argparse.ArgumentParser()
    ap.add_argument('--gl-bra', required=True)
    ap.add_argument('--saida', required=True)
    ap.add_argument('--rotulos', required=True)
    a = ap.parse_args()
    spec = json.load(open(a.rotulos, encoding='utf-8'))
    with open(a.gl_bra, 'rb') as f:
        _h, _e, ents = B.read_toc(f, os.path.getsize(a.gl_bra))
        raw = B.read_file(f, {e.name: e for e in ents}[NAME])
    t = R.RgbaTexture(raw)
    log = []
    for r in spec['rotulos']:
        x, y, w, h = r['x'], r['y'], r['w'], r['h']
        fill = tuple(r['cor']) if r.get('cor') else cor_do_texto(t, x, y, w, h)
        kind = r.get('tipo', 'texto')
        # apaga a faixa: barra = preto opaco; resto = transparente
        t.fill(x, y, w, h, b'\0\0\0\xff' if kind == 'barra' else b'\0\0\0\0')
        img = P.render(r['pt'], w, h, fill, glow=tuple(r['brilho']) if r.get('brilho') else None,
                       align=r.get('alinhar', 'center'), max_w=r.get('max_w'), size=r.get('tamanho', 24))
        if kind == 'barra':  # texto sobre barra preta: compõe sobre o preto
            under = bytes(t.region(x, y, w, h))
            out = bytearray()
            for i in range(0, len(img), 4):
                al = img[i + 3]
                out += bytes((img[i + k] * al + under[i + k] * (255 - al)) // 255 for k in range(3)) + b'\xff'
            img = bytes(out)
        t.put(x, y, w, h, img)
        log.append('%s -> %s' % (r['en'], r['pt']))
    os.makedirs(a.saida, exist_ok=True)
    dst = os.path.join(a.saida, 'GL.bra')
    new = t.to_bytes()
    B.pack(a.gl_bra, {NAME: new}, dst)
    B.verify(dst, {NAME: new})
    sha = hashlib.sha256(open(dst, 'rb').read()).hexdigest()
    print('\n'.join(log)); print('GL.bra novo', sha)
    # PNG de conferência (RGBA sobre fundo azul-escuro) só para o dono ver
    from PIL import Image
    im = Image.frombytes('RGBA', (t.w, t.h), t.region(0, 0, t.w, t.h))
    bg = Image.new('RGBA', im.size, (40, 40, 60, 255)); bg.alpha_composite(im)
    bg.crop((0, 0, 1024, 340)).convert('RGB').save(os.path.join(a.saida, 'conferencia_lang.png'))


if __name__ == '__main__':
    main()
