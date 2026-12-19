#!/usr/bin/env python3
"""
Israeli guide for any IPTV player, built on GitHub with every Pages deploy and once a day:
  www/il-epg.xml (+ .xml.gz)  the free epgshare01 Israel guide (XMLTV), with each channel renamed to its iptv-org tvg-id
                              (Kan11.il@SD, Keshet12.il@SD, ...), so it matches the standard Israeli M3U by itself
  www/tivimate-il.m3u         the iptv-org Israel list, with il-epg.xml set as its guide (x-tvg-url)

usage: tivimate_playlist.py <out.m3u>   (the guide is written next to it)
"""
import gzip, io, re, sys, urllib.request
import xml.etree.ElementTree as ET

M3U = 'https://iptv-org.github.io/iptv/countries/il.m3u'
EPG = 'https://epgshare01.online/epgshare01/epg_ripper_IL1.xml.gz'
# channels the public list streams from the broadcaster's own web feed, which sometimes shows a "not available online"
# slate (Reshet 13) — FreeTV carries the same channel with the programme, in 1080p (same fix as the Hila TV app, v1.1.6)
FTV = 'https://r.il.cdn-redge.media/livehls/oil/freetv/live/%s/live.livx/playlist.m3u8'
FREETV_FIRST = {'Channel13': 'reshet_13', 'Channel9': 'ch9', 'Makan33': 'makkan', 'KanEducational': 'edu23',
                'Baby': 'baby_new', 'i24NEWSHebrew': 'i24_he', '5Sport4K': 'sport_5_4k'}
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'}

# iptv-org id (without ".il@feed") -> names the guide may use for it, best first
NAMES = {
    'Kan11': ['כאן 11', 'ערוץ 11 כאן'], 'Keshet12': ['קשת', 'ערוץ 12'], 'Channel13': ['רשת', 'ערוץ 13'],
    'Now14': ['ערוץ 14'], 'Channel9': ['ערוץ 9'], 'Channel24': ['מוסיקה 24', 'מוזיקה 24', 'ערוץ 24'],
    'i24NEWSHebrew': ['עברית i24', 'i24news hebrew', 'i24 עברית'], 'i24NEWSArabic': ['i24news arabic'], 'i24NEWSFrench': ['i24news french'],
    'KnessetChannel': ['ערוץ הכנסת'], 'EconomyChannel': ['ערוץ הכלכלה'], 'Hidabroot': ['ערוץ הידברות', 'הידברות'],
    'KanEducational': ['כאן חינוכית'], 'Makan33': ['מכאן', 'מכאן 33'],
    '5Sport': ['5sport', 'ספורט 5'], '5Plus': ['5plus', 'ספורט 5 פלוס'], '5Gold': ['5gold', 'ספורט 5 גולד'],
    '5Live': ['5live', 'ספורט 5 לייב'], '5Stars': ['5stars'],
    'One': ['one', 'ערוץ one'], 'One2': ['one2'], 'OneDoco': ['one doco'], 'OneEdge': ['sport edge', 'one edge'],
    'Baby': ['בייבי', 'baby'], 'Junior': ['גוניור', 'junior'], 'Yoyo': ['יויו'], 'Yalduti': ['ילדותי'], 'YaldutiSongs': ['שירי ילדותי'],
    'ArutzHaYeladim': ['ערוץ הילדים'], 'ArutzHaKochavim': ['ערוץ הכוכבים'], 'Logi': ['לוגי'], 'FOMO': ['fomo'],
    'VivaTelenovelas': ['ויוה טלנובלות'], 'VivaIstanbul': ['ויוה איסטנבול'], 'RealityChannel': ['ערוץ הריאליטי'],
    'KaraokeChannel': ['ערוץ הקריוקי'], 'Foody': ['foody'], 'VacationChannel': ['ערוץ הנופש'], 'MusicIL': ['מוזיקה il', 'music il'],
    'ArutzHaTeva': ['ערוץ הטבע'], 'EretzNehederet': ['ארץ נהדרת'], 'DailyDramaChannel': ['ערוץ הדרמות היומיות'],
    'ComedyChannel': ['ערוץ הקומדיה'], 'Pele': ['פלא'], 'APlusKids': ['a+ kids', 'a plus'], 'Beautyz': ['beautyz'],
    'Channel16': ['ערוץ 16'], 'SavriMaranan': ['סברי מרנן'], 'Vamos': ['וואמוס', 'vamos'],
}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def norm(s):
    s = s.lower()
    s = re.sub(r'\.il$', '', s)
    s = re.sub(r"[’'׳\"`]", '', s)
    s = re.sub(r'[._\-+]', ' ', s)
    s = re.sub(r'\b(hd|4k|fhd)\b', ' ', s)
    s = re.sub(r'(בשידור חי|שידור חי)', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def main(out):
    import os
    raw = get(EPG)
    xml = gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw
    root = ET.fromstring(xml)
    by_norm = {}
    for el in root.findall('channel'):
        cid = el.get('id')
        for key in [cid] + [d.text or '' for d in el.findall('display-name')]:
            by_norm.setdefault(norm(key), cid)
    m3u = get(M3U).decode('utf-8', 'replace')
    ids = re.findall(r'tvg-id="([^"]*)"', m3u)
    to_iptv, matched, missed = {}, [], []          # guide id -> [iptv-org ids]
    for tid in dict.fromkeys(ids):
        base = tid.split('.')[0]; cid = None
        for name in NAMES.get(base, []) + [base]:
            cid = by_norm.get(norm(name))
            if cid: break
        if cid:
            lst = to_iptv.setdefault(cid, [])
            for v in (tid, tid.split('@')[0]):          # "Kan11.il@SD" and the older "Kan11.il"
                if v not in lst: lst.append(v)
            matched.append('%s <- %s' % (tid, cid))
        else: missed.append(tid)

    # the guide, renamed to the iptv-org ids and cut down to the channels in the list
    tv = ET.Element('tv', {'generator-info-name': 'hila-tv il-epg (from epgshare01)'})
    for el in root.findall('channel'):
        for tid in to_iptv.get(el.get('id'), []):
            c = ET.SubElement(tv, 'channel', {'id': tid})
            for child in el: c.append(child)
    n = 0
    for p in root.findall('programme'):
        for tid in to_iptv.get(p.get('channel'), []):
            q = ET.SubElement(tv, 'programme', dict(p.attrib, channel=tid))
            for child in p: q.append(child)
            n += 1
    d = os.path.dirname(out) or '.'
    ET.indent(tv, space='  ')                          # one element per line, like every other XMLTV guide
    body = b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE tv SYSTEM "xmltv.dtd">\n' + ET.tostring(tv, encoding='utf-8') + b'\n'
    open(os.path.join(d, 'il-epg.xml'), 'wb').write(body)
    with gzip.open(os.path.join(d, 'il-epg.xml.gz'), 'wb') as g: g.write(body)

    # FreeTV's stream instead of the broadcaster's web feed for the channels above
    lines, swapped = m3u.split('\n'), []
    for i, l in enumerate(lines):
        mo = re.search(r'tvg-id="([^".]*)', l) if l.startswith('#EXTINF') else None
        if mo and mo.group(1) in FREETV_FIRST:
            for j in range(i + 1, min(i + 4, len(lines))):
                if lines[j].strip() and not lines[j].startswith('#'):
                    lines[j] = FTV % FREETV_FIRST[mo.group(1)] + ('\r' if lines[j].endswith('\r') else ''); swapped.append(mo.group(1)); break
    m3u = '\n'.join(lines)
    print('FreeTV stream for:', ', '.join(swapped))

    page = 'https://hilajamal.github.io/live-tv/il-epg.xml'
    m3u = re.sub(r'^#EXTM3U[^\n]*', '#EXTM3U x-tvg-url="%s"' % page, m3u, count=1)
    open(out, 'w', encoding='utf-8').write(m3u)
    print('guide channels: %d | matched %d, not in the guide %d | programmes %d | il-epg.xml %d KB'
          % (len(set(by_norm.values())), len(matched), len(missed), n, len(body) // 1024))
    print('matched:', ', '.join(matched))
    print('not in the guide:', ', '.join(missed))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'www/tivimate-il.m3u')
