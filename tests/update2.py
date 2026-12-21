import asyncio
from playwright.async_api import async_playwright
from common import launch, APP_DIR, ENGINE
m3u='#EXTM3U\n#EXTINF:-1 tvg-id="Kan11.il@SD" group-title="General",Kan 11 (1080p)\nhttp://127.0.0.1:8099/redir/ch1/master.m3u8\n#EXTINF:-1 tvg-id="5Gold.il@SD" group-title="Undefined",5Gold (1080p)\nhttp://127.0.0.1:8099/redir/ch2/master.m3u8\n#EXTINF:-1 tvg-id="One.il@SD" group-title="Undefined",One (1080p)\nhttp://127.0.0.1:8099/redir/ch3/master.m3u8\n#EXTINF:-1 tvg-id="Foody.il@SD" group-title="Cooking",Foody\nhttp://127.0.0.1:8099/redir/ch1/master.m3u8\n#EXTINF:-1 tvg-id="Keshet12.il@SD" group-title="General",Keshet 12\nhttp://127.0.0.1:8099/redir/ch2/master.m3u8\n#EXTINF:-1 tvg-id="FreeTVMoviesAction.il@SD" group-title="Movies",FreeTV Movies Action\nhttp://127.0.0.1:8099/redir/ch3/master.m3u8\n#EXTINF:-1 tvg-id="5Sport.il@SD" group-title="Sports",5Sport\nhttp://127.0.0.1:8099/redir/ch1/master.m3u8\n#EXTINF:-1 tvg-id="Junior.il@SD" group-title="Kids",Junior\nhttp://127.0.0.1:8099/redir/ch2/master.m3u8\n'
newb=open(APP_DIR+'/bundle.html',encoding='utf-8').read().replace('<title>Niv and Naomi TV</title>','<title>UPDATED-2000</title>').replace('window.APP_V = 1000','window.APP_V = 2000')
async def main():
  async with async_playwright() as p:
    b=await launch(p); pg=await (await b.new_context(viewport={'width':1600,'height':900})).new_page()
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pub={'v':1000}
    async def route(r):
      u=r.request.url
      if 'iptv-org.github.io' in u and u.endswith('.m3u'): await r.fulfill(body=m3u,headers={'access-control-allow-origin':'*'})
      elif 'iptv-org.github.io' in u: await r.fulfill(body='[]',headers={'access-control-allow-origin':'*'})
      elif 'niv-naomi-tv.vercel.app/version.json' in u: await r.fulfill(body='{"v":%d}'%pub['v'],headers={'access-control-allow-origin':'*'})
      elif 'niv-naomi-tv.vercel.app/bundle.html' in u: await r.fulfill(body=newb,headers={'access-control-allow-origin':'*','content-type':'text/html'})
      elif '127.0.0.1' in u: await r.continue_()
      else: await r.abort()
    await pg.route('**/*',route)
    await pg.goto('http://127.0.0.1:8099/app/index.html'); await pg.wait_for_timeout(1500)
    print('boot 1:', await pg.title(), await pg.evaluate('window.APP_V'))
    print('order:', await pg.evaluate("()=>[...document.querySelectorAll('.all-row .card .name')].map(e=>e.textContent)"))
    print('rows:', await pg.evaluate("()=>[...document.querySelectorAll('.row-title')].map(e=>e.firstChild.textContent.trim())"))
    pub['v']=2000                     # a new version is published while the app is open
    await pg.wait_for_timeout(3000)   # automatic check after 3s
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(1200)
    print('player:', await pg.evaluate("document.body.classList.contains('player')"))
    await pg.evaluate('window.tvResume()'); await pg.wait_for_timeout(2500)   # app comes back to the screen
    print('boot 2:', await pg.title(), await pg.evaluate('window.APP_V'), '| player resumed:', await pg.evaluate("document.body.classList.contains('player')"), '| update moment:', await pg.evaluate("document.getElementById('upcover').className!=='uc-hidden' ? document.querySelector('#upcover .uc-ver').textContent : 'none'"))
    # starting the app when a new version is already online: it opens straight in the new version (one entry is enough)
    ctx2=await b.new_context(viewport={'width':1600,'height':900}); pg2=await ctx2.new_page(); await pg2.route('**/*',route)
    t0=asyncio.get_event_loop().time()
    await pg2.goto('http://127.0.0.1:8099/app/index.html'); await pg2.wait_for_selector('.card',timeout=15000)
    print('opens at once in: %s %.1fs' % (await pg2.evaluate('window.APP_V'), asyncio.get_event_loop().time()-t0))
    await pg2.wait_for_timeout(3000)
    print('fresh start with an update online:', await pg2.title(), await pg2.evaluate('window.APP_V'))
    # and offline (no answer from GitHub): starts as usual, quickly
    pub['v']=0
    async def dead(r):
      if 'niv-naomi-tv.vercel.app' in r.request.url: await asyncio.sleep(5); await r.abort()
      else: await route(r)
    ctx3=await b.new_context(viewport={'width':1600,'height':900}); pg3=await ctx3.new_page(); await pg3.route('**/*',dead)
    t0=asyncio.get_event_loop().time()
    await pg3.goto('http://127.0.0.1:8099/app/index.html'); await pg3.wait_for_selector('.card',timeout=15000)
    print('offline start: %s in %.1fs' % (await pg3.title(), asyncio.get_event_loop().time()-t0))
    print('errors:', errs)
    await b.close()
asyncio.run(main())
