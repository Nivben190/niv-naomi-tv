import asyncio
from playwright.async_api import async_playwright
from common import launch, APP_DIR, ENGINE
exec(open('order.py').read().split('async def main')[0])
async def main():
  async with async_playwright() as p:
    b=await launch(p); ctx=await b.new_context(viewport={'width':1920,'height':1080}); pg=await ctx.new_page()
    await pg.add_init_script("window.tizen={tvinputdevice:{registerKey(){}},application:{getCurrentApplication(){return{exit(){}}}}};CSS.supports=()=>false;")
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if 'iptv-org.github.io' in u and u.endswith('.m3u'): await r.fulfill(body=m3u,headers={'access-control-allow-origin':'*'})
      elif 'iptv-org.github.io' in u: await r.fulfill(body='[]',headers={'access-control-allow-origin':'*'})
      elif '127.0.0.1' in u: await r.continue_()
      else: await r.abort()
    await pg.route('**/*',route)
    await pg.goto('http://127.0.0.1:8099/app/index.html'); await pg.wait_for_timeout(2500)
    await pg.keyboard.press('ArrowLeft'); await pg.keyboard.press('ArrowLeft'); await pg.wait_for_timeout(800)
    await pg.screenshot(path='tizen_browse.png')
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(2500)
    t1=await pg.evaluate("()=>document.getElementById('osd-title').textContent")
    await pg.keyboard.press('ArrowDown'); await pg.wait_for_timeout(2500)
    t2=await pg.evaluate("()=>document.getElementById('osd-title').textContent")
    playing=await pg.evaluate("()=>{const v=document.getElementById('video');return !v.paused && v.readyState>2}")
    print('zap:',t1,'->',t2,'| playing:',playing,'| tizen class:',await pg.evaluate("()=>document.documentElement.className"),'| errors:',errs)
    await b.close()
asyncio.run(main())
