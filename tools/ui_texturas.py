"""ui_texturas.py - biblioteca de build: decodifica/recodifica texturas NiPixelData (DXT1/DXT5/RGBA),
regenera mipmaps e desenha rótulos pt-BR imitando o estilo do original.

Ferramenta de build (NÃO faz parte do núcleo): Pillow + etcpak + texture2ddecoder (ADR-005).
"""
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import etcpak  # noqa: E402
import texture2ddecoder as T2D  # noqa: E402

FONTE = os.environ.get('WOS3_FONTE', '/usr/share/fonts/truetype/google-fonts/ofl/cardo/Cardo-Regular.ttf')


def decode(nif, i):
    t = nif.texs[i]
    w, h, _ = t.mips[0]
    px = nif.pixels(i)
    if t.fmt == 6:
        return Image.frombytes('RGBA', (w, h), T2D.decode_bc3(px, w, h), 'raw', 'BGRA')
    if t.fmt == 4:
        return Image.frombytes('RGBA', (w, h), T2D.decode_bc1(px, w, h), 'raw', 'BGRA')
    if t.fmt == 1:
        return Image.frombytes('RGBA', (w, h), px[:w * h * 4])
    raise ValueError('formato %d' % t.fmt)


def encode(nif, i, img):
    """Substitui a textura i pela imagem img (RGBA, mesmo tamanho) regenerando todas as mipmaps."""
    t = nif.texs[i]
    if t.fmt not in (4, 6):
        raise ValueError('só DXT1/DXT5')
    out = bytearray(nif.pixels(i))
    for (w, h, off) in t.mips:
        m = img if img.size == (w, h) else img.resize((w, h), Image.BOX)
        w4, h4 = max(w, 4), max(h, 4)
        if (w4, h4) != (w, h):  # mips menores que um bloco 4x4 ficam em 4x4 no DXT
            m2 = Image.new('RGBA', (w4, h4), (0, 0, 0, 0)); m2.paste(m, (0, 0)); m = m2
        data = etcpak.compress_bc3(m.tobytes(), w4, h4) if t.fmt == 6 else etcpak.compress_bc1(m.tobytes(), w4, h4)
        n = len(data)
        out[off:off + n] = data
    nif.set_pixels(i, bytes(out))


def _bbox(img, thr=40):
    a = img.getchannel('A').point(lambda v: 255 if v > thr else 0)
    return a.getbbox()


def estilo(img, box):
    """Amostra do original: gradiente vertical do miolo (cor por linha), cor do contorno."""
    x0, y0, x1, y1 = box
    px = img.load()
    rows = []
    for y in range(y0, y1):
        rs = [px[x, y] for x in range(x0, x1) if px[x, y][3] > 235]
        if rs:
            lum = sorted(rs, key=lambda p: p[0] + p[1] + p[2])
            core = lum[len(lum) // 3:]  # tira os mais escuros (contorno/sombra)
            rows.append(tuple(sum(c[k] for c in core) // len(core) for k in range(3)))
        else:
            rows.append(None)
    last = None
    for k in range(len(rows)):
        if rows[k] is None:
            rows[k] = last
        else:
            last = rows[k]
    first = next((r for r in rows if r), (230, 220, 190))
    rows = [r or first for r in rows]
    dark = []
    for y in range(y0, y1):
        for x in range(x0, x1):
            p = px[x, y]
            if p[3] > 235:
                dark.append(p)
    dark.sort(key=lambda p: p[0] + p[1] + p[2])
    d = dark[:max(1, len(dark) // 15)]
    outline = tuple(sum(c[k] for c in d) // len(d) for k in range(3)) if d else (20, 15, 10)
    return rows, outline


def _brilho(sub):
    """Cor média dos pixels semitransparentes (brilho colorido em volta do texto) ou None."""
    px = sub.load()
    rs = []
    for y in range(sub.size[1]):
        for x in range(sub.size[0]):
            p = px[x, y]
            if 25 < p[3] < 140:
                rs.append(p)
    if len(rs) < 20:
        return None
    c = tuple(sum(p[k] for p in rs) // len(rs) for k in range(3))
    return c if max(c) - min(c) > 40 else None  # só se for colorido (não sombra preta/cinza)


def desenha(img, en, pt, align=None, margem=2, tam_extra=0, box=None, fundo=None, limiar_claro=None,
            cor=None, maxw=None, vertical=False):
    """Troca o texto `en` por `pt` imitando estilo/posição. Devolve nova imagem.
    box     : região (x0,y0,x1,y1) onde está o texto (default: imagem toda)
    fundo   : None = apaga (transparente); 'escuro' = pinta por cima com a cor escura do pincel de fundo
    limiar_claro : soma RGB mínima para considerar pixel como "letra" (modo fundo='escuro')
    cor     : ((r,g,b),(r,g,b)) gradiente de preenchimento forçado (topo, base)
    """
    sub = img if box is None else img.crop(box)
    ox, oy = (0, 0) if box is None else box[:2]
    sw, sh_ = sub.size
    px = sub.load()
    if fundo == 'escuro':
        lim = limiar_claro or 300
        bright = Image.new('L', sub.size, 0)
        bp = bright.load()
        escuros = []
        for y in range(sh_):
            for x in range(sw):
                p = px[x, y]
                if p[3] > 200 and p[0] + p[1] + p[2] > lim:
                    bp[x, y] = 255
                elif p[3] > 150 and p[0] + p[1] + p[2] < 150:
                    escuros.append(p)
        bb = bright.getbbox()
        bgcol = (sorted(escuros)[len(escuros) // 2] if escuros else (20, 18, 24, 230))
    else:
        bb = _bbox(sub)
        bgcol = None
    if not bb:
        raise ValueError('sem texto em %r' % en)
    x0, y0, x1, y1 = bb
    rows, outline = estilo(sub, bb) if fundo != 'escuro' else _estilo_claro(sub, bb, lim)
    glow = _brilho(sub) if fundo != 'escuro' else None
    if cor:
        n = max(2, y1 - y0)
        rows = [tuple(int(cor[0][k] + (cor[1][k] - cor[0][k]) * j / (n - 1)) for k in range(3)) for j in range(n)]
    th = y1 - y0
    lo, hi = 6, 400
    while lo < hi:
        mid = (lo + hi + 1) // 2
        f = ImageFont.truetype(FONTE, mid)
        l, t, r, b = f.getbbox(en, anchor='ls')
        if b - t <= th:
            lo = mid
        else:
            hi = mid - 1
    size = lo + tam_extra
    f = ImageFont.truetype(FONTE, size)
    l, t, r, b = f.getbbox(en, anchor='ls')
    base_orig = y1 - b
    larg_orig = x1 - x0
    limite = maxw or ((sw - 2 * margem) if fundo != 'escuro' else min(sw - 2 * margem, int(larg_orig * 1.15) + 4))
    while True:
        l2, t2, r2, b2 = f.getbbox(pt, anchor='ls')
        if (r2 - l2) <= limite or size <= 6:
            break
        size -= 1
        f = ImageFont.truetype(FONTE, size)
    l2, t2, r2, b2 = f.getbbox(pt, anchor='ls')
    ny = min(base_orig, sh_ - 1 - b2)  # sobe a linha de base se houver descendente que estouraria
    while size > 6 and ny + t2 < 1:
        size -= 1
        f = ImageFont.truetype(FONTE, size)
        l2, t2, r2, b2 = f.getbbox(pt, anchor='ls')
        ny = min(base_orig, sh_ - 1 - b2)
    esq = align == 'left' or (align is None and x0 < sw * 0.12)
    nx = (x0 - l2) if esq else (x0 + larg_orig // 2 - (l2 + r2) // 2)
    nx = max(margem - l2, min(nx, sw - margem - r2))
    mask = Image.new('L', sub.size, 0)
    ImageDraw.Draw(mask).text((nx, ny), pt, font=f, fill=255, anchor='ls')
    bm = mask.point(lambda v: 255 if v > 20 else 0).getbbox() or (0, 0, 1, 1)
    gh = max(1, bm[3] - bm[1])
    grad = Image.new('RGB', (1, gh))
    for k in range(gh):
        grad.putpixel((0, k), rows[min(len(rows) - 1, int(k * len(rows) / gh))])
    fill = Image.new('RGB', sub.size, rows[0])
    fill.paste(grad.resize((sw, gh)), (0, bm[1]))
    fill.paste(Image.new('RGB', (sw, max(0, sh_ - bm[3])), rows[-1]), (0, bm[3]))
    k = max(1, size // 28)
    thick = mask.filter(ImageFilter.MaxFilter(2 * k + 1))
    novo = Image.new('RGBA', sub.size, (0, 0, 0, 0))
    if glow:
        g = thick.filter(ImageFilter.GaussianBlur(max(2, size // 6))).point(lambda v: min(255, int(v * 0.9)))
        novo = Image.alpha_composite(novo, Image.merge('RGBA', [Image.new('L', sub.size, c) for c in glow] + [g]))
    else:
        d = max(1, size // 24)
        shd = ImageChops.offset(thick, d, d).filter(ImageFilter.GaussianBlur(max(1, size // 20))).point(lambda v: int(v * 0.75))
        novo = Image.alpha_composite(novo, Image.merge('RGBA', [Image.new('L', sub.size, 0)] * 3 + [shd]))
    novo = Image.alpha_composite(novo, Image.merge('RGBA', [Image.new('L', sub.size, c) for c in outline] + [thick]))
    novo = Image.alpha_composite(novo, Image.merge('RGBA', list(fill.split()) + [mask]))
    res = img.copy()
    if fundo == 'escuro':
        # pinta por cima das letras antigas com a cor do pincel, com bordas suaves
        m = bright.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(1.2))
        base = sub.copy()
        base = Image.composite(Image.new('RGBA', sub.size, bgcol), base, m.point(lambda v: 255 if v > 90 else v * 2))
        base.alpha_composite(novo)
        res.paste(base, (ox, oy))
    else:
        res.paste(Image.new('RGBA', sub.size, (0, 0, 0, 0)), (ox, oy))
        res.alpha_composite(novo, (ox, oy))
    return res


def _estilo_claro(sub, bb, lim):
    x0, y0, x1, y1 = bb
    px = sub.load()
    rows = []
    for y in range(y0, y1):
        rs = [px[x, y] for x in range(x0, x1) if px[x, y][3] > 200 and sum(px[x, y][:3]) > lim]
        rows.append(tuple(sum(c[k] for c in rs) // len(rs) for k in range(3)) if rs else None)
    last = next((r for r in rows if r), (200, 200, 200))
    for k in range(len(rows)):
        if rows[k] is None:
            rows[k] = last
        else:
            last = rows[k]
    return rows, (12, 8, 8)
