# Samsung Smart Remote (no colour or ⏪⏩ keys): only OK, arrows, back and ⏯ — start over, rewind, live
import asyncio, json, time, re
from playwright.async_api import async_playwright
from common import launch, APP_DIR, ENGINE
m3u='#EXTM3U\n#EXTINF:-1 tvg-id="Kan11.il@SD" group-title="General",Kan 11\nhttp://127.0.0.1:8099/live/kan11/live.livx/playlist.m3u8\n#EXTINF:-1 tvg-id="Keshet12.il@SD" group-title="General",Keshet 12\nhttp://127.0.0.1:8099/redir/ch2/master.m3u8\n'
NOW=time.time()
def iso(t): return time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(t))
def progs(ids):
    out=[]
    for i in ids:
        for a,b,t in ((-160,-100,'תוכנית מוקדמת'),(-100,-40,'תוכנית שהסתיימה'),(-40,20,'תוכנית עכשיו'),(20,80,'תוכנית הבאה')):
            out.append({'title':t,'description':'','since':iso(NOW+a*60),'till':iso(NOW+b*60),'live':{'id':int(i)},'images':{}})
    return out
async def main():
  async with async_playwright() as p:
    b=await launch(p); ctx=await b.new_context(viewport={'width':1920,'height':1080}); pg=await ctx.new_page()
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if 'iptv-org.github.io' in u and u.endswith('.m3u'): await r.fulfill(body=m3u,headers={'access-control-allow-origin':'*'})
      elif 'iptv-org.github.io' in u: await r.fulfill(body='[]',headers={'access-control-allow-origin':'*'})
      elif 'web.freetv.tv' in u and '/programmes' in u:
        ids=[a or c for a,c in re.findall(r'liveId%5B%5D=(\d+)|liveId\[\]=(\d+)',u)]
        await r.fulfill(body=json.dumps(progs(ids)),headers={'access-control-allow-origin':'*','content-type':'application/json'})
      elif 'web.freetv.tv' in u: await r.fulfill(body='{"items":[]}',headers={'access-control-allow-origin':'*'})
      elif '127.0.0.1' in u: await r.continue_()
      else: await r.abort()
    await pg.route('**/*',route)
    await pg.goto('http://127.0.0.1:8099/app/index.html'); await pg.wait_for_timeout(2500)
    ok=True; res={}
    bar=lambda: pg.evaluate("document.getElementById('tsbar').innerText.replace(/\\n/g,' ')")
    playing=lambda: pg.evaluate("(()=>{const v=document.getElementById('video');return !v.paused&&v.readyState>2})()")
    def mins(t):
        m=re.search(r'לפני (\d+):(\d+) שע',t)
        if m: return int(m.group(1))*60+int(m.group(2))
        m=re.search(r'לפני (\d+) דק',t); return int(m.group(1)) if m else -1
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(3000)
    vis=lambda: pg.evaluate("document.getElementById('cubar').classList.contains('show')")
    foc=lambda: pg.evaluate("document.querySelector('#cubar .f')?.dataset.a")
    res['live plays']=await playing()
    # OK opens the bar, focus on "from the start"
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500)
    res['OK opens bar']=await vis(); res['focus on start']=(await foc())=='start'
    await pg.screenshot(path='remote_bar.png')
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(5000)
    t=await bar(); res['start over banner']=t; res['start over ~40 min back']=39<=mins(t)<=41; res['start over plays']=await playing()
    # back closes the bar but stays in the player
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
    res['back closes bar, stays in player']=(not await vis()) and await pg.evaluate("document.body.classList.contains('player')")
    # ◀ pressed 4 times quickly = 2 minutes back, applied once
    for _ in range(4): await pg.keyboard.press('ArrowLeft'); await pg.wait_for_timeout(150)
    await pg.wait_for_timeout(3000)
    t=await bar(); res['4×◀ banner']=t; res['~42 min back']=41<=mins(t)<=43
    # OK, move to "live" with ◀, OK = live
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(400)
    for _ in range(4): await pg.keyboard.press('ArrowLeft'); await pg.wait_for_timeout(120)
    res['focus moved to live']=(await foc())=='live'
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(3000)
    res['live again']=(await bar())=='' and await playing()
    # ▲ still switches channel and hides the bar
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(300); await pg.keyboard.press('ArrowUp'); await pg.wait_for_timeout(2500)
    t=await pg.evaluate("document.getElementById('osd-title').textContent"); res['after up']=t; res['up hides bar + zaps']=(not await vis()) and ('Keshet' in t or '12' in t)
    res['errors']=errs
    for k,v in res.items(): print(k,':',v)
    ok=all(v is True for k,v in res.items() if isinstance(v,bool)) and not errs
    print('REMOTE_BAR', 'PASS' if ok else 'FAIL')
    await b.close()
asyncio.run(main())
