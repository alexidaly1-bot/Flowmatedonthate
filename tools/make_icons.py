"""Make the Android launcher icons from assets/icon/flowmate-icon-source.png.

Usage: python3 tools/make_icons.py
The source is a blue rounded square on a white page. This script:
- makes the white outside the rounded square transparent (legacy square icon),
- makes a round icon (legacy round launchers),
- makes the adaptive-icon foreground (Android 8+) with the artwork inside the
  66dp safe zone, on a solid background colour sampled from the icon's blue.
"""
import os, statistics
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'assets/icon/flowmate-icon-source.png')
RES = os.path.join(ROOT, 'android/app/src/main/res')
LEGACY = {'mdpi': 48, 'hdpi': 72, 'xhdpi': 96, 'xxhdpi': 144, 'xxxhdpi': 192}
ADAPTIVE = {'mdpi': 108, 'hdpi': 162, 'xhdpi': 216, 'xxhdpi': 324, 'xxxhdpi': 432}

def square(im):
    w, h = im.size; s = max(w, h)
    out = Image.new('RGBA', (s, s), (255, 255, 255, 255))
    out.paste(im, ((s - w) // 2, (s - h) // 2))
    return out

def cut_white_outside(im):
    """Transparent where the white page touches the edges (flood fill from corners)."""
    im = im.copy(); w, h = im.size
    for xy in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        ImageDraw.floodfill(im, xy, (0, 0, 0, 0), thresh=60)
    return im

def blue_bbox(im):
    a = im.getchannel('A'); return a.getbbox()

def main():
    src = square(Image.open(SRC).convert('RGBA'))
    cut = cut_white_outside(src)
    cut = cut.crop(blue_bbox(cut))
    cut = square_transparent(cut)
    # Background colour: median of opaque pixels just inside the left edge.
    w, h = cut.size
    px = [cut.getpixel((int(w * 0.04), y)) for y in range(int(h * 0.3), int(h * 0.7))]
    px = [p for p in px if p[3] == 255]
    bg = tuple(int(statistics.median(p[i] for p in px)) for i in range(3))
    # Artwork + blue square filled in fully (no transparent corners) for the adaptive layer.
    full = Image.new('RGBA', cut.size, bg + (255,)); full.alpha_composite(cut)
    # Trim the soft edge of the rounded square so it doesn't show as a faint outline.
    m = int(w * 0.05); full = full.crop((m, m, w - m, w - m))

    for dens, size in LEGACY.items():
        d = os.path.join(RES, 'mipmap-' + dens); os.makedirs(d, exist_ok=True)
        cut.resize((size, size), Image.LANCZOS).save(os.path.join(d, 'ic_launcher.png'))
        rnd = Image.new('RGBA', (size, size), bg + (255,))
        k = int(size * 0.74); rnd.alpha_composite(full.resize((k, k), Image.LANCZOS), ((size - k) // 2, (size - k) // 2))
        mask = Image.new('L', (size * 4, size * 4), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
        rnd.putalpha(mask.resize((size, size), Image.LANCZOS))
        rnd.save(os.path.join(d, 'ic_launcher_round.png'))
    for dens, size in ADAPTIVE.items():
        d = os.path.join(RES, 'mipmap-' + dens)
        fg = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        inner = int(size * 0.54)   # keeps the artwork inside the 66dp safe zone, even in a circle
        off = (size - inner) // 2
        fg.alpha_composite(full.resize((inner, inner), Image.LANCZOS), (off, off))
        fg.save(os.path.join(d, 'ic_launcher_foreground.png'))
    # Launch screen: the icon centred on the same blue, replacing Capacitor's default.
    for dirpath, _, files in os.walk(RES):
        for fn in files:
            if fn == 'splash.png':
                path = os.path.join(dirpath, fn)
                W, H = Image.open(path).size
                sp = Image.new('RGBA', (W, H), bg + (255,))
                k = int(min(W, H) * 0.32)
                sp.alpha_composite(full.resize((k, k), Image.LANCZOS), ((W - k) // 2, (H - k) // 2))
                sp.convert('RGB').save(path)
    hexbg = '#%02X%02X%02X' % bg
    vals = os.path.join(RES, 'values/ic_launcher_background.xml')
    with open(vals, 'w') as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
                f'    <color name="ic_launcher_background">{hexbg}</color>\n</resources>\n')
    print('icons written; background', hexbg)

def square_transparent(im):
    w, h = im.size; s = max(w, h)
    out = Image.new('RGBA', (s, s), (0, 0, 0, 0)); out.paste(im, ((s - w) // 2, (s - h) // 2))
    return out

if __name__ == '__main__':
    main()
