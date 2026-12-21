# the app is open while a new version is published: nothing interrupts the channel being watched; the switch happens
# on the way back to the list (same spot), or after a few idle seconds on the list
import asyncio, re
from playwright.async_api import async_playwright
from common import launch, APP_DIR
src=open('update2.py',encoding='utf-8').read(); m3u=eval(re.search(r"^m3u=(.*)$",src,re.M).group(1))
newb=open(APP_DIR+'/bundle.html',encoding='utf-8').read().replace('<title>Niv and Naomi TV</title>','<title>UPDATED-2000</title>').replace('window.APP_V = 1000','window.APP_V = 2000')
async def main():
  async with async_playwright() as p:
    b=await launch(p); pub={'v':1000}; errs=[]
    async def route(r):
      u=r.request.url
      if 'iptv-org.github.io' in u and u.endswith('.m3u'): await r.fulfill(body=m3u,headers={'access-control-allow-origin':'*'})
      elif 'iptv-org.github.io' in u: await r.fulfill(body='[]',headers={'access-control-allow-origin':'*'})
      elif 'niv-naomi-tv.vercel.app/version.json' in u: await r.fulfill(body='{"v":%d}'%pub['v'],headers={'access-control-allow-origin':'*'})
      elif 'niv-naomi-tv.vercel.app/bundle.html' in u: await r.fulfill(body=newb,headers={'access-control-allow-origin':'*','content-type':'text/html'})
      elif '127.0.0.1' in u: await r.continue_()
      else: await r.abort()
    async def fresh():
      pg=await (await b.new_context(viewport={'width':1600,'height':900})).new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*',route); pub['v']=1000
      await pg.goto('http://127.0.0.1:8099/app/index.html'); await pg.wait_for_timeout(1800); return pg
    focused="()=>{const e=document.querySelector('.card.focus .name');return e&&e.textContent}"
    # 1) watching
    pg=await fresh()
    await pg.keyboard.press('ArrowLeft'); await pg.keyboard.press('ArrowLeft'); await pg.wait_for_timeout(300)
    ch=await pg.evaluate(focused)
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(2000)
    pub['v']=2000; await pg.evaluate('window.tvCheckUpdate()'); await pg.wait_for_timeout(15000)
    t=await pg.evaluate("document.querySelector('video').currentTime")
    print('watching 15s after update: version %s, player %s, video moving %s' % (await pg.evaluate('window.APP_V'), await pg.evaluate("document.body.classList.contains('player')"), t>3))
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(2500)
    print('back to list: version %s, same channel focused %s' % (await pg.evaluate('window.APP_V'), await pg.evaluate(focused)==ch))
    # 2) idle on the list
    pg=await fresh()
    await pg.keyboard.press('ArrowDown'); await pg.keyboard.press('ArrowLeft'); await pg.wait_for_timeout(300)
    ch=await pg.evaluate(focused)
    pub['v']=2000; await pg.evaluate('window.tvCheckUpdate()'); await pg.wait_for_timeout(5000)
    v1=await pg.evaluate('window.APP_V'); await pg.wait_for_timeout(9000)
    print('list: after 5s %s, after 14s %s, same channel focused %s' % (v1, await pg.evaluate('window.APP_V'), await pg.evaluate(focused)==ch))
    print('errors:', errs)
    await b.close()
asyncio.run(main())
