#!/usr/bin/env python3
"""Builds www/kan-index.json: every programme and episode title in Kan's free library, for the app's search.

Runs on GitHub once a day (pages workflow). The app downloads the file only when the viewer searches.
Format: {"at": epoch, "v": 2, "p": [[title, href, img], ...], "e": [[programme_index, title, href after the programme href], ...]}
GitHub's servers can't reach kan.org.il (Israel only), so the index is also built from a browser in Israel and committed.
"""
import concurrent.futures as cf, html, json, re, sys, time, urllib.request
from html.parser import HTMLParser

KAN = 'https://www.kan.org.il'
LOBBIES = ['/lobby/archive_music/', '/lobby/kan-box/', '/lobby/newstv/', '/lobby/series/', '/lobby/archive_treasury/',
           '/lobby/archive/', '/lobby/archive_projects/', '/lobby/kan_sport/']
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'}


def get(path, tries=2):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(KAN + path if path.startswith('/') else path, headers=UA), timeout=30) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception:
            time.sleep(1 + i)
    return ''


class Links(HTMLParser):
    """anchors pointing into /content/, with their text, the first heading inside and the first image"""
    def __init__(self):
        super().__init__(); self.out = []; self.cur = None; self.depth = 0; self.inh = False
    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == 'a' and self.cur is None:
            h = (a.get('href') or '').replace(KAN, '')
            if '/content/' in h:
                self.cur = {'h': h, 'txt': '', 'h3': '', 'alt': '', 'img': ''}; self.depth = 0
            return
        if self.cur is None: return
        if tag == 'a': self.depth += 1
        if tag == 'img' and not self.cur['img']:
            self.cur['img'] = a.get('src') or a.get('data-src') or ''; self.cur['alt'] = a.get('alt') or ''
        if tag in ('h3', 'h4'): self.inh = True
    def handle_endtag(self, tag):
        if self.cur is None: return
        if tag in ('h3', 'h4'): self.inh = False
        if tag == 'a':
            if self.depth: self.depth -= 1; return
            self.out.append(self.cur); self.cur = None
    def handle_data(self, d):
        if self.cur is None: return
        self.cur['txt'] += d
        if self.inh: self.cur['h3'] += d


def links(page):
    p = Links()
    try: p.feed(page)
    except Exception: pass
    for l in p.out:
        for k in ('txt', 'h3', 'alt'): l[k] = re.sub(r'\s+', ' ', html.unescape(l[k])).strip()
    return p.out


def clean(s):
    s = re.sub(r'Poster Image (Small|Big)[^|]*?\d+\s*[xX]\s*\d+\s*(\(\d+\))?', '', s or '')
    s = re.sub(r'\d*\s*Cover Image\s*\d+\s*[xX]\s*\d+\s*(\(\d+\))?', '', s, flags=re.I)
    s = re.sub(r'פוסטר קטן', '', s); s = re.sub(r'\.?\s*כאן ארכיון\s*\|?', '', s)
    s = re.sub(r'^\s*\|\s*|\s*\|\s*$', '', s).strip()
    if re.match(r'^(-|לוגו|\d+|\d*\s*pic)$', s, re.I) or re.search(r'\.(jpe?g|png|webp)$', s, re.I) or len(s) < 2: return ''
    return s


def programme_list():
    progs = {}
    for lob in LOBBIES:
        for l in links(get(lob)):
            if not l['img']: continue
            h = l['h']; t = clean(l['alt']) or (l['h3'] if not l['h3'].startswith('לצפייה') else '') or l['txt'][:60]
            if not t or t.startswith('לצפייה'): continue
            img = l['img']; img = 'https:' + img if img.startswith('//') else (KAN + img if img.startswith('/') else img)
            if h not in progs: progs[h] = [t[:90], h, img]
    return list(progs.values())


def episodes(prog):
    href = prog[1]; base = href.rstrip('/')
    page = get(href); found = {}; seasons = []
    def collect(pg, prefix):
        for l in links(pg):
            h = l['h']
            if not h.startswith(prefix + '/') or h == prefix + '/': continue
            rest = h[len(prefix) + 1:].strip('/').split('/')
            if re.match(r'^\d+$', rest[-1]):
                t = l['h3'] or l['txt'] or clean(l['alt'])
                if t.startswith('לצפייה'): t = clean(l['alt'])
                if h not in found or (t and not found[h]): found[h] = t[:110]
            elif len(rest) == 1 and h not in seasons:
                seasons.append(h)
    collect(page, base)
    for s in seasons[:6]: collect(get(s), s.rstrip('/'))
    return [(t, h) for h, t in found.items() if t]


def main(out):
    t0 = time.time()
    progs = programme_list()
    print('programmes:', len(progs), file=sys.stderr)
    if len(progs) < 20: print('too few programmes - Kan unreachable? not writing', file=sys.stderr); return 1
    eps = []
    with cf.ThreadPoolExecutor(16) as ex:
        for i, res in enumerate(ex.map(episodes, progs)):
            base = progs[i][1]
            for t, h in res: eps.append([i, t, h[len(base):] if h.startswith(base) else h])
    json.dump({'at': int(time.time()), 'v': 2, 'p': progs, 'e': eps}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('episodes:', len(eps), 'in', int(time.time() - t0), 's', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'www/kan-index.json'))
