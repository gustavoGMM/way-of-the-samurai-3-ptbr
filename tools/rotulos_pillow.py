"""rotulos_pillow.py - desenha rótulos pt-BR (texto com contorno e brilho) para as texturas de menu.

Ferramenta de build (NÃO faz parte do núcleo): precisa do Pillow e de uma fonte serifada livre
(Cardo, OFL). Ver docs/decisions/ADR-003-pillow-para-rotulos.md.
"""
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

FONTES = ['/usr/share/fonts/truetype/google-fonts/ofl/cardo/Cardo-Regular.ttf']
BASELINE = 21  # distância da linha de base ao topo da faixa, medida nos rótulos originais


def _fonte():
    for p in FONTES + [os.environ.get('WOS3_FONTE', '')]:
        if p and os.path.exists(p):
            return p
    raise SystemExit('Fonte Cardo não encontrada; defina WOS3_FONTE com o caminho de um .ttf serifado.')


def render(text, w, h, fill, glow=None, align='center', max_w=None, size=24, left=3):
    """Devolve bytes RGBA (w x h). `glow` = (r,g,b) do brilho quente ou None."""
    path = _fonte()
    max_w = max_w or w - 8
    while True:
        font = ImageFont.truetype(path, size)
        l, t, r, b = font.getbbox(text, anchor='ls')
        if r - l <= max_w or size <= 10:
            break
        size -= 1
    x = (w - (r - l)) // 2 - l if align == 'center' else left - l
    mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask).text((x, BASELINE), text, font=font, fill=255, anchor='ls')
    thick = mask.filter(ImageFilter.MaxFilter(5))
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if glow:
        g = thick.filter(ImageFilter.GaussianBlur(3)).point(lambda v: min(255, int(v * 0.9)))
        out = Image.alpha_composite(out, Image.merge('RGBA', [Image.new('L', (w, h), c) for c in glow] + [g]))
    halo = thick.filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: min(255, int(v * 1.6)))
    out = Image.alpha_composite(out, Image.merge('RGBA', [Image.new('L', (w, h), 0)] * 3 + [halo]))
    out = Image.alpha_composite(out, Image.merge('RGBA', [Image.new('L', (w, h), c) for c in fill] + [mask]))
    return out.tobytes()
