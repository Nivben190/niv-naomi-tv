# app icons: wine gradient (the app's colours), white "LIVE" and a red live dot
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
TOP, BOT = (214, 72, 112), (74, 16, 40)
def grad(w, h):
    im = Image.new('RGB', (w, h)); px = im.load()
    for y in range(h):
        for x in range(w):
            t = (x * 0.35 + y) / (w * 0.35 + h)
            px[x, y] = tuple(int(TOP[i] + (BOT[i] - TOP[i]) * t) for i in range(3))
    return im
def text_layer(size, txt, font, xy, anchor):
    lay = Image.new('RGBA', size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sh = Image.new('RGBA', size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    ds.text((xy[0], xy[1] + size[1] * 0.012), txt, font=font, fill=(30, 0, 12, 150), anchor=anchor)
    sh = sh.filter(ImageFilter.GaussianBlur(size[1] * 0.012))
    d.text(xy, txt, font=font, fill='white', anchor=anchor)
    return Image.alpha_composite(sh, lay)
def dot(d, cx, cy, r):
    d.ellipse([cx - r * 1.55, cy - r * 1.55, cx + r * 1.55, cy + r * 1.55], outline='white', width=max(2, int(r * 0.32)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 59, 72))
def icon(n):
    S = 1024; im = grad(S, S).convert('RGBA')
    f = ImageFont.truetype(B, 300)
    im = Image.alpha_composite(im, text_layer((S, S), 'LIVE', f, (S / 2, S * 0.56), 'mm'))
    d = ImageDraw.Draw(im); dot(d, S * 0.80, S * 0.22, S * 0.055)
    return im.convert('RGB').resize((n, n), Image.LANCZOS)
def banner():
    W, H = 1280, 720; im = grad(W, H).convert('RGBA')
    f = ImageFont.truetype(B, 104)
    im = Image.alpha_composite(im, text_layer((W, H), 'Niv and Naomi TV', f, (W / 2, H * 0.44), 'mm'))
    d = ImageDraw.Draw(im); f2 = ImageFont.truetype(B, 92)
    d.text((W / 2 + 40, H * 0.78), 'LIVE', font=f2, fill='white', anchor='mm')
    dot(d, W / 2 - 150, H * 0.78, 26)
    return im.convert('RGB').resize((320, 180), Image.LANCZOS)
out = {'www/icon-192.png': 192, 'www/icon-512.png': 512, 'tizen/icon.png': 512,
       'android/app/src/main/res/mipmap-xhdpi/ic_launcher.png': 96, 'android/app/src/main/res/mipmap-xxhdpi/ic_launcher.png': 144}
for p, n in out.items(): icon(n).save(p)
banner().save('android/app/src/main/res/drawable-xhdpi/banner.png')
print('ok')
