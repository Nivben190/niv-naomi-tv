"""Self-hosted, evened-out channel logos: www/logos/<id>.png + www/logos.json ({original url: logos/<id>.png}).
Each logo is cut down to what is actually drawn (transparent or flat background around it is removed), so the
app can show every logo at the same visual size. Runs in the Pages workflow (GitHub has open internet).
Sources: tools/logos-src.json plus the logos in the iptv-org Israel playlist."""
import hashlib, io, json, os, re, sys, urllib.request
from PIL import Image, ImageChops

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'www')
out_dir = os.path.join(root, 'logos'); os.makedirs(out_dir, exist_ok=True)
urls = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logos-src.json')))
def get(u, t=20):
    r = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (live-tv logo tool)'})
    return urllib.request.urlopen(r, timeout=t).read()
try:
    m3u = get('https://iptv-org.github.io/iptv/countries/il.m3u').decode('utf-8', 'replace')
    urls += re.findall(r'tvg-logo="([^"]+)"', m3u)
except Exception as e: print('playlist:', e)
seen, mp = set(), {}
for u in urls:
    if not u or u in seen: continue
    seen.add(u)
    try:
        im = Image.open(io.BytesIO(get(u))); im.load(); im = im.convert('RGBA')
        a = im.getchannel('A')
        if a.getextrema()[0] < 250: box = a.point(lambda v: 255 if v > 24 else 0).getbbox()     # transparent around it
        else:                                                                                     # flat colour around it
            bg = Image.new('RGBA', im.size, im.getpixel((0, 0)))
            box = ImageChops.difference(im, bg).convert('L').point(lambda v: 255 if v > 28 else 0).getbbox()
        if box: im = im.crop(box)
        # a dark one-colour logo (black lettering) would vanish on the dark screen: draw it white
        px = [p for p in im.getdata() if p[3] > 128]
        if px:
            lum = sum(0.3 * p[0] + 0.59 * p[1] + 0.11 * p[2] for p in px) / len(px)
            sat = sum(max(p[:3]) - min(p[:3]) for p in px) / len(px)
            if lum < 70 and sat < 30:
                im = Image.merge('RGBA', (Image.new('L', im.size, 240),) * 3 + (im.getchannel('A'),))
        im.thumbnail((480, 240), Image.LANCZOS)
        p = 4; c = Image.new('RGBA', (im.width + 2 * p, im.height + 2 * p), (0, 0, 0, 0)); c.paste(im, (p, p))
        name = hashlib.sha1(u.encode()).hexdigest()[:12] + '.png'
        c.save(os.path.join(out_dir, name))
        mp[u] = 'logos/' + name
    except Exception as e: print('skip', u[:80], e)
json.dump(mp, open(os.path.join(root, 'logos.json'), 'w'), separators=(',', ':'))
print('logos:', len(mp), 'of', len(seen))
