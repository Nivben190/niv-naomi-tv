import asyncio, json, sys
from playwright.async_api import async_playwright
from common import launch, APP_DIR, ENGINE
A='http://127.0.0.1:8099/radio/a.mp3'
def st(name, url=A, tags='', lang='he', votes=10, br=128, hls=0, fav=''):
    return dict(name=name, url=url, url_resolved=url, tags=tags, languagecodes=lang, votes=votes, clickcount=5, bitrate=br, hls=hls, lastcheckok=1, favicon=fav)
data=[st('Glglz',A+'?1',votes=3140), st('Kan Bet ',A+'?2',tags='news',votes=257), st('Radio 103FM',A+'?3',votes=4021),
 st('#joint radio Blues Rock',A+'?4',tags='blues,rock,classic rock',lang='en',votes=622), st('Galei Zahal','http://x/glz_mp3',votes=3306),
 st('KAN Gimel כאן גימל',A+'?5',votes=84), st('اذاعة الشمس - A-Shams',A+'?6',lang='ar',votes=2978),
 st('Kan Reshet Bet','https://r/kan_reshet_bet/playlist.m3u8',hls=1,votes=13), st('Galgalatz',A+'?7',votes=48),
 st('#joint radio Beat Trance',A+'?8',tags='trance,edm',lang='en'), st('גלגלצ - Glglz','http://glz/glglz_mp3',votes=1561),
 st('Radios 100FM רדיוס','https://cdn/Radios_100FM/Audio/icecast.audio'), st('ECO99FM',A+'?9',tags='pop,top 40',votes=649),
 st('גלצ',A+'?10',tags='local news'), st('88 FM',A+'?11'), st('94fm רדיו גלי ישראל',A+'?12',tags='music,news'),
 st('Radio Haifa רדיו חיפה',A+'?13'), st('Kol Rega קול רגע 91.5/96',A+'?14'), st('Radio Breslev',A+'?15',lang='ar,en,he'),
 st('תל אביב Tel Aviv 102FM','http://102.livecdn.biz/102fm_aac'), st('KAN 88','https://k/kan_88/live.livx/playlist.m3u8',hls=1),
 st('Radios Nostalgia 96.3FM (רדיוס נוסטלגי)',A+'?16'), st('נושמים מזרחית - Noshmim Mizrahit',A+'?17',tags='oriental,מזרחי'),
 st('Radios 100FM','http://gb25/radios-audio/100Workout/icecast.audio',tags='workout'), st('קול ברמה - Kol Barama',A+'?18',tags='דתי'),
 st('Radios 100FM - 100% K-pop',A+'?19',tags='kpop')]
m3u='#EXTM3U\n#EXTINF:-1 tvg-id="Kan11.il@SD" group-title="General",Kan 11 (1080p)\nhttp://127.0.0.1:8099/redir/ch1/master.m3u8\n#EXTINF:-1 tvg-id="Keshet12.il@SD" group-title="General",Keshet 12\nhttp://127.0.0.1:8099/redir/ch2/master.m3u8\n'
TIZEN = len(sys.argv)>1
async def main():
  async with async_playwright() as p:
    b=await launch(p)
    ctx=await b.new_context(viewport={'width':1920,'height':1080})
    if TIZEN: await ctx.add_init_script("window.tizen={tvinputdevice:{registerKey(){}},application:{getCurrentApplication(){return{exit(){}}}}}")
    pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if '/p-' in u:
        await r.fulfill(body='<div class="banner-info"><h1 class="title-elem">x</h1><p class="program-day">שבת</p><p class="program-hours">שבת, 12:00-14:00 שמעון פרנס</p></div>',headers={'access-control-allow-origin':'*','content-type':'text/html; charset=utf-8'})
      elif 'kan.org.il/content/kan/' in u:
        import time as T
        now=int(T.time()); slug=u.rstrip('/').split('/')[-1]
        def iso(t): return T.strftime('%Y-%m-%dT%H:%M:%SZ', T.gmtime(t))
        items=[dict(ProgramName='תוכנית קודמת '+slug, StartingTime=iso(now-7200), EndingTime=iso(now-1800), Description='', CoverImage='/media/a/x.jpg'),
               dict(ProgramName='הבוקר עם '+slug, StartingTime=iso(now-1800), EndingTime=iso(now+1800), Description='', CoverImage='/media/a/y.jpg', ItemUrl='/content/kan/'+slug+'/p-1/'),
               dict(ProgramName=None, EpisodeName=None, StartingTime=iso(now+1800), EndingTime=iso(now+1920)),
               dict(ProgramName='אחר כך '+slug, StartingTime=iso(now+1920), EndingTime=iso(now+30000))]
        html='<html><script>\n var liveSchedule = liveSchedule || [];\n liveSchedule.push('+json.dumps({'ChannelId':'8','SchedulelItems':items},ensure_ascii=False)+');\n</script></html>'
        await r.fulfill(body=html,headers={'access-control-allow-origin':'*','content-type':'text/html; charset=utf-8'})
      elif 'radio-browser.info' in u: await r.fulfill(body=json.dumps(data),headers={'access-control-allow-origin':'*','content-type':'application/json'})
      elif 'iptv-org.github.io' in u and u.endswith('.m3u'): await r.fulfill(body=m3u,headers={'access-control-allow-origin':'*'})
      elif 'iptv-org.github.io' in u: await r.fulfill(body='[]',headers={'access-control-allow-origin':'*'})
      elif '127.0.0.1' in u: await r.continue_()
      else: await r.abort()
    await pg.route('**/*',route)
    await pg.goto('http://127.0.0.1:8099/app/index.html'); await pg.wait_for_timeout(1500)
    await pg.screenshot(path='tv_browse.png')
    await pg.evaluate("document.querySelector('[data-action=radio]').click()"); await pg.wait_for_timeout(1500)
    print('button:', await pg.evaluate("document.querySelector('.seg.on').textContent"), '| hints:', await pg.evaluate("document.querySelector('.hints').innerText.replace(/\\n/g,' ')"), '| body radio:', await pg.evaluate("document.body.classList.contains('radio')"))
    print('rows:', await pg.evaluate("()=>[...document.querySelectorAll('.row-title')].map(e=>e.textContent.trim())"))
    print('all:', await pg.evaluate("()=>[...document.querySelectorAll('.all-row .card .name')].map(e=>e.textContent)"))
    print('hero:', await pg.evaluate("document.getElementById('hero-num').textContent+' | '+document.getElementById('hero-title').textContent+' | '+document.getElementById('hero-tags').textContent"))
    await pg.wait_for_timeout(2500)
    print('hours LTR:', 'PASS' if await pg.evaluate("(document.querySelector('#rnow .rn-d')||{}).textContent?.includes('\\u2066')") else 'FAIL')
    print('hero epg:', await pg.evaluate("document.getElementById('hero-epg').innerText.replace(/\\n/g,' | ')"))
    print('card prog:', await pg.evaluate("()=>[...document.querySelectorAll('.all-row .card .c-prog span')].map(e=>e.textContent)"))
    await pg.screenshot(path='radio_browse.png')
    await pg.evaluate("document.querySelector('[data-action=guide]').click()"); await pg.wait_for_timeout(1200)
    print('guide rows:', await pg.evaluate("()=>document.getElementById('guide').classList.contains('hidden')?'hidden':[...document.querySelectorAll('#g-body .g-row, #g-body [data-r]')].length"))
    await pg.screenshot(path='radio_guide.png')
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(500)
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(2500)
    print('player:', await pg.evaluate("document.body.classList.contains('player')"), '| playing:', await pg.evaluate("document.getElementById('stage').classList.contains('playing')"), '| paused:', await pg.evaluate("document.getElementById('video').paused"), '| src:', await pg.evaluate("document.getElementById('video').currentSrc"))
    await pg.keyboard.press('ArrowDown'); await pg.wait_for_timeout(2500)
    print('after zap:', await pg.evaluate("document.getElementById('osd-title').textContent"), '| playing:', await pg.evaluate("document.getElementById('stage').classList.contains('playing')"))
    await pg.screenshot(path='radio_player.png')
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(500)
    await pg.evaluate("document.querySelector('[data-action=tv]').click()"); await pg.wait_for_timeout(1500)
    await pg.reload(); await pg.wait_for_timeout(1800)
    print('after reload opens in:', await pg.evaluate("document.querySelector('.seg.on').textContent"))
    await pg.keyboard.press('r'); await pg.wait_for_timeout(1500)
    print('green/R key ->', await pg.evaluate("document.querySelector('.seg.on').textContent"), '| hint:', await pg.evaluate("document.querySelector('.k-green').innerText"))
    await pg.keyboard.press('r'); await pg.wait_for_timeout(1500)
    print('back to tv:', await pg.evaluate("document.querySelector('.seg.on').textContent"), await pg.evaluate("()=>[...document.querySelectorAll('.all-row .card .name')].map(e=>e.textContent)"))
    print('errors:', errs)
    await b.close()
asyncio.run(main())
