#!/usr/bin/env python3
"""Rótulos pt-BR das placas do mapa-múndi (StatusUI_MapWorld) e do texto vertical de StatusUI_Map.

uso: build_mapa_rotulos.py --us-bra US.bra.original --saida DIR [--png DIR]
Escreve DIR/StatusUI_MapWorld.nif e DIR/StatusUI_Map.nif. Nomes iguais aos do GameText (ids 363-371).
"""
import argparse, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'src'), os.path.join(os.path.dirname(HERE), 'src', 'wos3_adotado')]
import wos3_bra as B  # noqa
import ui_texturas as U  # noqa
from wos3_ui.nifpix import Nif  # noqa

FONTE = U.FONTE
# (caixa da placa em coordenadas da textura, português, linhas)
PLACAS = [
    ((75, 25, 145, 65), ['Estrada']),
    ((230, 8, 320, 60), ['Castelo', 'Amana']),
    ((435, 68, 515, 118), ['Cidade de', 'Omiki']),
    ((5, 140, 90, 192), ['Castelo', 'Minori']),
    ((175, 175, 295, 215), ['Kuchihagahara']),
    ((370, 288, 458, 340), ['Vila', 'Takatane']),
    ((48, 322, 122, 372), ['Portão', 'da Guarda']),
    ((208, 336, 283, 386), ['Posto de', 'Revezamento']),
    ((214, 454, 290, 504), ['Deixar', 'Amana']),
]


def placa(img, box, linhas):
    sub = img.crop(box).convert('RGBA')
    px = sub.load()
    w, h = sub.size
    # cor da placa: mediana dos pixels "de miolo" (saturados, claros); texto = escuro
    cores = [px[x, y] for y in range(h) for x in range(w) if sum(px[x, y][:3]) > 330 and max(px[x, y][:3]) - min(px[x, y][:3]) > 40]
    cores.sort(key=lambda p: p[0] + p[1] + p[2])
    base = cores[len(cores) // 2]
    txt = Image.new('L', (w, h), 0)
    tp = txt.load()
    for y in range(h):
        for x in range(w):
            p = px[x, y]
            if sum(p[:3]) < 250 and 6 < x < w - 6 and 6 < y < h - 6:  # miolo da placa, sem a moldura
                tp[x, y] = 255
    bb = txt.getbbox()
    mask = txt.filter(ImageFilter.MaxFilter(3))
    sub.paste(Image.new('RGBA', (w, h), base), (0, 0), mask.point(lambda v: 255 if v > 0 else 0))
    # tamanho: cabe nas linhas dentro de bb (com folga), altura de linha da original
    x0, y0, x1, y1 = bb
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    maxw = (x1 - x0) + 14
    maxw = min(maxw, w - 14)
    n = len(linhas)
    size = 40
    while size > 6:
        f = ImageFont.truetype(FONTE, size)
        lw = max(f.getlength(t) for t in linhas)
        lh = size * 1.0
        if lw <= maxw and lh * n <= (y1 - y0) + 10:
            break
        size -= 1
    d = ImageDraw.Draw(sub)
    cor = (45, 30, 20, 255) if base[2] < 140 else (40, 12, 60, 255)
    tot = size * n
    for i, t in enumerate(linhas):
        ty = cy - tot / 2 + size * (i + 0.5)
        d.text((cx, ty), t, font=f, fill=cor, anchor='mm')
    out = img.copy()
    out.paste(sub, box[:2])
    return out


def vertical(img, box, pt):
    """Troca texto girado 90° (lê de cima p/ baixo): gira p/ horizontal, redesenha, gira de volta."""
    x0, y0, x1, y1 = box
    sub = img.crop(box).rotate(90, expand=True)
    sub = U.desenha(sub, 'x', pt, align='left', margem=2, cor=((252, 205, 105), (246, 188, 80)))
    img = img.copy()
    img.paste(Image.new('RGBA', (x1 - x0, y1 - y0), (0, 0, 0, 0)), (x0, y0))
    img.alpha_composite(sub.rotate(-90, expand=True), (x0, y0))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--us-bra', required=True)
    ap.add_argument('--saida', required=True)
    ap.add_argument('--png')
    a = ap.parse_args()
    os.makedirs(a.saida, exist_ok=True)
    with open(a.us_bra, 'rb') as f:
        _h, _e, ents = B.read_toc(f, os.path.getsize(a.us_bra))
        by = {e.name: e for e in ents}
        nif = Nif(B.read_file(f, by['US\\UI\\StatusUI_MapWorld.nif']))
    img = U.decode(nif, 0)
    for box, linhas in PLACAS:
        img = placa(img, box, linhas)
    U.encode(nif, 0, img)
    open(os.path.join(a.saida, 'StatusUI_MapWorld.nif'), 'wb').write(nif.build())
    if a.png:
        os.makedirs(a.png, exist_ok=True)
        img.save(os.path.join(a.png, 'StatusUI_MapWorld_0.png'))
    with open(a.us_bra, 'rb') as f:
        nif = Nif(B.read_file(f, by['US\\UI\\StatusUI_Map.nif']))
    img = U.decode(nif, 0)
    img = vertical(img, (216, 5, 254, 155), 'Destino')
    img = vertical(img, (216, 160, 254, 323), 'Local Atual')
    U.encode(nif, 0, img)
    open(os.path.join(a.saida, 'StatusUI_Map.nif'), 'wb').write(nif.build())
    if a.png:
        img.save(os.path.join(a.png, 'StatusUI_Map_0.png'))


if __name__ == '__main__':
    main()
