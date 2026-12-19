#!/usr/bin/env python3
"""
Builds www/tivimate-il.m3u: the Israeli channel list (iptv-org) with each channel's tvg-id replaced by the id used in the
free epgshare01 Israel guide, and that guide set as the list's EPG. A player such as TiviMate then shows the guide by
itself: no server, no manual matching.  Runs on GitHub with every Pages deploy and once a day.

usage: tivimate_playlist.py <out.m3u>
"""
import gzip, io, re, sys, urllib.request
import xml.etree.ElementTree as ET

M3U = 'https://iptv-org.github.io/iptv/countries/il.m3u'
EPG = 'https://epgshare01.online/epgshare01/epg_ripper_IL1.xml.gz'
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
    raw = get(EPG)
    xml = gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw
    by_norm = {}
    for _, el in ET.iterparse(io.BytesIO(xml), events=('end',)):
        if el.tag == 'channel':
            cid = el.get('id')
            for key in [cid] + [d.text or '' for d in el.findall('display-name')]:
                by_norm.setdefault(norm(key), cid)
        elif el.tag == 'programme':
            break                                         # channels come first in XMLTV
    m3u = get(M3U).decode('utf-8', 'replace')
    matched, missed = [], []

    def swap(mo):
        tid = mo.group(1); base = tid.split('.')[0]
        for name in NAMES.get(base, []) + [base]:
            cid = by_norm.get(norm(name))
            if cid:
                matched.append('%s -> %s' % (tid, cid)); return 'tvg-id="%s"' % cid
        missed.append(tid); return mo.group(0)

    m3u = re.sub(r'tvg-id="([^"]*)"', swap, m3u)
    m3u = re.sub(r'^#EXTM3U[^\n]*', '#EXTM3U x-tvg-url="%s"' % EPG, m3u, count=1)
    open(out, 'w', encoding='utf-8').write(m3u)
    print('guide channels: %d | matched %d, not in the guide %d' % (len(set(by_norm.values())), len(matched), len(missed)))
    print('matched:', ', '.join(matched))
    print('not in the guide:', ', '.join(missed))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'www/tivimate-il.m3u')
