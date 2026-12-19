# LG webOS: the remote sends back = 461 and CH+/CH- as PageUp/PageDown; the app must zap, leave the player and not crash
import asyncio
from playwright.async_api import async_playwright
from common import launch, APP_DIR, ENGINE
exec(open('order.py').read().split('async def main')[0])
UA='Mozilla/5.0 (Web0S; Linux/SmartTV) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36 WebAppManager'
async def main():
  async with async_playwright() as p:
    b=await launch(p); ctx=await b.new_context(viewport={'width':1920,'height':1080},user_agent=UA); pg=await ctx.new_page()
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if 'iptv-org.github.io' in u and u.endswith('.m3u'): await r.fulfill(body=m3u,headers={'access-control-allow-origin':'*'})
      elif 'iptv-org.github.io' in u: await r.fulfill(body='[]',headers={'access-control-allow-origin':'*'})
      elif '127.0.0.1' in u: await r.continue_()
      else: await r.abort()
    await pg.route('**/*',route)
    await pg.goto('http://127.0.0.1:8099/app/index.html'); await pg.wait_for_timeout(2500)
    key=lambda c: pg.evaluate("c=>{const e=new KeyboardEvent('keydown',{bubbles:true,cancelable:true});Object.defineProperty(e,'keyCode',{get:()=>c});document.dispatchEvent(e);const u=new KeyboardEvent('keyup',{bubbles:true});Object.defineProperty(u,'keyCode',{get:()=>c});document.dispatchEvent(u)}",c)
    num=lambda: pg.evaluate("+document.getElementById('osd-num').textContent")
    res={}
    res['webos class']=await pg.evaluate("document.documentElement.classList.contains('webos')")
    await key(13); await pg.wait_for_timeout(2500)
    res['in player']=await pg.evaluate("document.body.classList.contains('player')")
    n0=await num(); await key(33); await pg.wait_for_timeout(1500); n1=await num()
    await key(34); await pg.wait_for_timeout(1500); n2=await num()
    res['CH+ (PageUp) = higher number']=n1>n0; res['CH- (PageDown) = back']=n2==n0
    res['playing']=await pg.evaluate("(()=>{const v=document.getElementById('video');return !v.paused&&v.readyState>2})()")
    await key(461); await pg.wait_for_timeout(800)
    res['back (461) leaves player']=not await pg.evaluate("document.body.classList.contains('player')")
    res['errors']=errs
    for k,v in res.items(): print(k,':',v)
    print('WEBOS', 'PASS' if all(v is True for v in res.values() if isinstance(v,bool)) and not errs else 'FAIL')
    await b.close()
asyncio.run(main())
