import asyncio, json, time, re, urllib.parse
from playwright.async_api import async_playwright
from common import launch, APP_DIR, ENGINE
exec(open('order.py').read().split('async def main')[0])
titles=['חדשות הערב','מהדורה מרכזית','הצינור','ארץ נהדרת','סרט: הקיץ של אביה','שידור חוזר: עובדה','משחק הליגה: מכבי - הפועל','האח הגדול','סדרה דוקומנטרית','טלנובלה']
def progs(ids):
    out=[]; now=time.time()
    for k,i in enumerate(ids):
        t=now-3*3600 - (now%1800); n=0
        while t<now+20*3600:
            dur=[30,45,60,90][(n+k)%4]*60
            out.append({'title':titles[(n+k)%len(titles)],'description':'תיאור קצר של התוכנית לבדיקה. '*3,'since':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(t)),'till':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(t+dur)),'live':{'id':int(i)},'images':{}})
            t+=dur; n+=1
    return out
async def main():
  async with async_playwright() as p:
    b=await launch(p)
    for name,vp,touch in (('tv',{'width':1920,'height':1080},False),('phone',{'width':390,'height':844},True)):
      ctx=await b.new_context(viewport=vp,has_touch=touch,is_mobile=touch); pg=await ctx.new_page()
      errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
      async def route(r):
        u=r.request.url
        if 'iptv-org.github.io' in u and u.endswith('.m3u'): await r.fulfill(body=m3u,headers={'access-control-allow-origin':'*'})
        elif 'iptv-org.github.io' in u: await r.fulfill(body='[]',headers={'access-control-allow-origin':'*'})
        elif 'web.freetv.tv' in u and '/programmes' in u:
            ids=re.findall(r'liveId%5B%5D=(\d+)|liveId\[\]=(\d+)',u); ids=[a or c for a,c in ids]
            await r.fulfill(body=json.dumps(progs(ids)),headers={'access-control-allow-origin':'*','content-type':'application/json'})
        elif 'web.freetv.tv' in u: await r.fulfill(body='{"items":[]}',headers={'access-control-allow-origin':'*'})
        elif '127.0.0.1' in u: await r.continue_()
        else: await r.abort()
      await pg.route('**/*',route)
      await pg.goto('http://127.0.0.1:8099/app/index.html'); await pg.wait_for_timeout(2500)
      await pg.screenshot(path=f'g_{name}_browse.png')
      if not touch:
        await pg.keyboard.press('ArrowUp')
        for _ in range(6):
          if await pg.evaluate("()=>document.querySelector('.top-btn.focus')?.dataset.action")=='guide': break
          await pg.keyboard.press('ArrowLeft')
        await pg.keyboard.press('Enter'); await pg.wait_for_timeout(600)
        await pg.keyboard.press('ArrowDown'); await pg.keyboard.press('ArrowLeft'); await pg.wait_for_timeout(400)
        await pg.screenshot(path=f'g_{name}_guide.png')
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
        await pg.keyboard.press('ArrowDown'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(1500)
        await pg.keyboard.press('Enter'); await pg.wait_for_timeout(300)
        await pg.screenshot(path=f'g_{name}_osd.png')
      else:
        await pg.locator('.top-btn[data-action=guide]').tap(); await pg.wait_for_timeout(800)
        await pg.screenshot(path=f'g_{name}_guide.png')
      print(name,'errors:',errs)
      await ctx.close()
    await b.close()
asyncio.run(main())
