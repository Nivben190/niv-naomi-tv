# Computer: floating window (picture-in-picture) by button and P, keeps channel + sound, playing on in a hidden tab, no reload while it is open
import asyncio
from playwright.async_api import async_playwright
from common import APP_DIR
exec(open('order.py').read().split('async def main')[0])
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(channel='chromium',args=['--autoplay-policy=no-user-gesture-required']); ctx=await b.new_context(viewport={'width':1600,'height':900}); pg=await ctx.new_page()
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if 'iptv-org.github.io' in u and u.endswith('.m3u'): await r.fulfill(body=m3u,headers={'access-control-allow-origin':'*'})
      elif 'iptv-org.github.io' in u: await r.fulfill(body='[]',headers={'access-control-allow-origin':'*'})
      elif '127.0.0.1' in u: await r.continue_()
      else: await r.abort()
    await pg.route('**/*',route)
    await pg.goto('http://127.0.0.1:8099/app/index.html'); await pg.wait_for_timeout(4000)
    st=lambda: pg.evaluate("(()=>{const v=document.getElementById('video');return {pip:!!document.pictureInPictureElement,paused:v.paused,muted:v.muted,t:v.currentTime,player:document.body.classList.contains('player')}})()")
    hide=lambda h: pg.evaluate("h=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>h});document.dispatchEvent(new Event('visibilitychange'))}",h)
    res={}
    # silent preview: pauses when leaving, as before
    await hide(True); await pg.wait_for_timeout(300); res['silent preview pauses in the background']=(await st())['paused']
    await hide(False); await pg.wait_for_timeout(500)
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(2500)
    await hide(True); a=await st(); await pg.wait_for_timeout(1500); c=await st()
    res['plays on in another tab']=not c['paused'] and c['t']>a['t']; await hide(False)
    await pg.mouse.move(500,400); await pg.mouse.move(520,410); await pg.wait_for_timeout(400)
    await pg.screenshot(path='pip_desktop.png')
    await pg.click('#pipbtn'); await pg.wait_for_timeout(800); s=await st()
    res['button opens the window']=s['pip'] and not s['muted'] and s['player']
    await pg.keyboard.press('PageUp'); await pg.wait_for_timeout(2500); s=await st(); res['window stays on channel switch']=s['pip'] and not s['paused']
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(1500); await pg.keyboard.press('ArrowLeft'); await pg.wait_for_timeout(2000); s=await st()
    res['back on the list: same window, sound on']=s['pip'] and not s['muted'] and not s['paused'] and not s['player']
    await pg.keyboard.press('p'); await pg.wait_for_timeout(600); s=await st(); res['P closes, preview silent']=not s['pip'] and s['muted']
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(2000); await pg.keyboard.press('p'); await pg.wait_for_timeout(800); res['P opens']=(await st())['pip']
    for k,v in res.items(): print(k,':',v)
    print('errors:',errs); print('PIP_DESKTOP','PASS' if all(res.values()) and not errs else 'FAIL')
    await b.close()
asyncio.run(main())
