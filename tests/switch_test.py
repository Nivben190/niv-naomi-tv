# Switch TV<->radio the way a person does: remote arrows + OK on TV, real tap on phone, mouse click on desktop
import asyncio, json, sys
from playwright.async_api import async_playwright
from common import launch, APP_DIR, ENGINE
exec(open('radio_test.py').read().split('TIZEN =')[0].split('from playwright.async_api import async_playwright')[1])   # reuse mock data
async def run(p, kind):
    b=await launch(p)
    if kind in ('phone','iphone'): ctx=await b.new_context(**(p.devices['iPhone 13'] if kind=='iphone' else dict(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True)))
    else: ctx=await b.new_context(viewport={'width':1920,'height':1080})
    if kind=='tizen': await ctx.add_init_script("window.tizen={tvinputdevice:{registerKey(){}},application:{getCurrentApplication(){return{exit(){}}}}}")
    pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if 'radio-browser.info' in u: await r.fulfill(body=json.dumps(data),headers={'access-control-allow-origin':'*','content-type':'application/json'})
      elif 'iptv-org.github.io' in u and u.endswith('.m3u'): await r.fulfill(body=m3u,headers={'access-control-allow-origin':'*'})
      elif 'iptv-org.github.io' in u: await r.fulfill(body='[]',headers={'access-control-allow-origin':'*'})
      elif '127.0.0.1' in u: await r.continue_()
      else: await r.abort()
    await pg.route('**/*',route)
    await pg.goto('http://127.0.0.1:8099/app/index.html'); await pg.wait_for_timeout(1500)
    mode=lambda: pg.evaluate("document.body.classList.contains('radio')?'radio':'tv'")
    res=[]
    for want in ['radio','tv','radio']:
        if kind in ('tv','tizen'):
            for _ in range(6): await pg.keyboard.press('ArrowUp'); await pg.wait_for_timeout(80)
            # walk the top bar until the wanted button has focus
            ok=False
            for _ in range(10):
                f=await pg.evaluate("(document.querySelector('.top-btn.focus')||{}).dataset?.action||''")
                if f==want: ok=True; break
                await pg.keyboard.press('ArrowLeft'); await pg.wait_for_timeout(80)
            if not ok:
                for _ in range(10):
                    f=await pg.evaluate("(document.querySelector('.top-btn.focus')||{}).dataset?.action||''")
                    if f==want: ok=True; break
                    await pg.keyboard.press('ArrowRight'); await pg.wait_for_timeout(80)
            await pg.keyboard.press('Enter')
        elif kind in ('phone','iphone'):
            await pg.tap(f'[data-action={want}]')
        else:
            await pg.click(f'[data-action={want}]')
        await pg.wait_for_timeout(1500)
        res.append((want, await mode()))
    # green / R key from the player too
    if kind not in ('phone','iphone'):
        await pg.keyboard.press('r'); await pg.wait_for_timeout(1500); res.append(('key R', await mode()))
    print(kind, res, 'errors:', errs, 'PASS' if all(a==b for a,b in res if a!='key R') else 'FAIL')
    await b.close()
async def main():
    async with async_playwright() as p:
        for k in (sys.argv[1:] or ['tv','tizen','phone','desktop','iphone']): await run(p,k)
asyncio.run(main())
