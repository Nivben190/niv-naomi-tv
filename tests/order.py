import asyncio
from playwright.async_api import async_playwright
from common import launch, APP_DIR, ENGINE
ids=[("5Gold","5Gold","Sports"),("Channel13","Reshet 13","General"),("Foody","Foody","Cooking"),("Kan11","Kan 11","General;News"),("Keshet12","Keshet 12","General"),("Junior","Junior","Kids"),("Now14","Now 14","News"),("ZTest","Zeta TV","Undefined")]
m3u="#EXTM3U\n"+"".join(f'#EXTINF:-1 tvg-id="{i}.il@SD" group-title="{g}",{n} (720p)\nhttp://127.0.0.1:8099/redir/ch{k%3+1}/master.m3u8\n#EXTINF:-1 tvg-id="{i}.il@SD" group-title="{g}",{n} (1080p)\nhttp://127.0.0.1:8099/redir/ch{(k+1)%3+1}/master.m3u8\n' for k,(i,n,g) in enumerate(ids))
async def main():
  async with async_playwright() as p:
    b=await launch(p); ctx=await b.new_context(viewport={'width':1600,'height':900}); pg=await ctx.new_page()
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if 'iptv-org.github.io' in u and u.endswith('.m3u'): await r.fulfill(body=m3u,headers={'access-control-allow-origin':'*'})
      elif 'iptv-org.github.io' in u: await r.fulfill(body='[{"name":"Israel","code":"IL","flag":"🇮🇱"}]',headers={'access-control-allow-origin':'*'})
      elif '127.0.0.1' in u: await r.continue_()
      else: await r.abort()
    await pg.route('**/*',route)
    await pg.goto('http://127.0.0.1:8099/app/index.html'); await pg.wait_for_timeout(1500)
    names=lambda: pg.evaluate("()=>[...document.querySelectorAll('.all-row .card .name')].map(e=>e.textContent)")
    print('default:', await names())
    # go to top bar, find order button
    await pg.keyboard.press('ArrowUp'); await pg.wait_for_timeout(200)
    for _ in range(6):
      lab=await pg.evaluate("()=>document.querySelector('.top-btn.focus')?.dataset.action")
      if lab=='order': break
      await pg.keyboard.press('ArrowLeft'); await pg.wait_for_timeout(100)
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500)
    # pick first card (Kan 11), move 2 right-in-list (ArrowLeft in RTL), drop
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(200)
    await pg.keyboard.press('ArrowLeft'); await pg.keyboard.press('ArrowLeft'); await pg.wait_for_timeout(300)
    await pg.screenshot(path='order_edit.png')
    await pg.keyboard.press('Enter'); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
    moved=await names()
    print('after move:', moved)
    await pg.reload(); await pg.wait_for_timeout(1500)
    await pg.evaluate("document.querySelector('[data-action=order]').click()"); await pg.wait_for_timeout(600)   # opens the full list
    after=await names()
    print('after reload:', after)
    print('ORDER', 'PASS' if after and after[:2]==moved[:2] else 'FAIL')
    # quality: play first channel full screen, check chosen source is 1080p one (ch index)
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(2500)
    print('osd:', await pg.evaluate("()=>document.querySelector('.osd-meta').textContent"))
    print('errors:',errs)
    await b.close()
asyncio.run(main())
