# several versions came out while the TV was off: it must switch once, straight to the newest
import asyncio, re
from playwright.async_api import async_playwright
from common import launch, APP_DIR
src=open('update2.py',encoding='utf-8').read(); m3u=eval(re.search(r"^m3u=(.*)$",src,re.M).group(1))
base=open(APP_DIR+'/bundle.html',encoding='utf-8').read()
def ver(v): return base.replace('window.APP_V = 1000','window.APP_V = %d'%v).replace('<title>Niv and Naomi TV</title>','<title>V-%d</title>'%v)
async def main():
  async with async_playwright() as p:
    b=await launch(p); calls={'n':0}
    async def route(r):
      u=r.request.url
      if 'iptv-org.github.io' in u and u.endswith('.m3u'): await r.fulfill(body=m3u,headers={'access-control-allow-origin':'*'})
      elif 'iptv-org.github.io' in u: await r.fulfill(body='[]',headers={'access-control-allow-origin':'*'})
      elif 'niv-naomi-tv.vercel.app/version.json' in u:
        calls['n']+=1                                   # 1st look says 2000, every later look says 3000 (published meanwhile)
        await r.fulfill(body='{"v":%d}'%(2000 if calls['n']==1 else 3000),headers={'access-control-allow-origin':'*'})
      elif 'niv-naomi-tv.vercel.app/bundle.html' in u:
        v=int(re.search(r'v=(\d+)',u).group(1)); await r.fulfill(body=ver(v),headers={'access-control-allow-origin':'*','content-type':'text/html'})
      elif '127.0.0.1' in u: await r.continue_()
      else: await r.abort()
    pg=await (await b.new_context(viewport={'width':1600,'height':900})).new_page(); await pg.route('**/*',route)
    loads=[]; pg.on('load', lambda: loads.append(1))
    await pg.goto('http://127.0.0.1:8099/app/index.html'); await pg.wait_for_timeout(12000)
    print('UPDATE4 final=%s reloads=%d' % (await pg.title(), len(loads)-1))
    await b.close()
asyncio.run(main())
