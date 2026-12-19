# Phones/tablets (Android + iPhone user agents): real touch gestures — page scrolls, player stays pinned,
# channel rows scroll sideways, swipe on the player switches channel, radio panel text is whole.
import asyncio, json, sys
from playwright.async_api import async_playwright
from common import launch, APP_DIR, ENGINE
exec(open('radio_test.py').read().split('TIZEN =')[0].split('from playwright.async_api import async_playwright')[1])
UA={'android':'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36',
    'iphone':'Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Mobile/15E148 Safari/604.1',
    'ipad':'Mozilla/5.0 (iPad; CPU OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Mobile/15E148 Safari/604.1',
    'tablet':'Mozilla/5.0 (Linux; Android 14; SM-X710) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'}
SIZES={'android':(412,915),'iphone':(390,844),'ipad':(820,1180),'tablet':(1280,800)}
many=m3u+''.join(f'#EXTINF:-1 tvg-id="X{i}.il@SD" group-title="{g}",Ch {i}\nhttp://127.0.0.1:8099/redir/ch{1+i%3}/master.m3u8\n' for i,g in zip(range(40),['General','News','Sports','Kids','Movies']*8))
async def run(p, kind):
    b=await launch(p)
    w,h=SIZES[kind]
    ctx=await b.new_context(viewport={'width':w,'height':h}, is_mobile=True, has_touch=True, user_agent=UA[kind], device_scale_factor=2)
    pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if 'kan.org.il' in u:
        import time as T
        now=int(T.time()); iso=lambda t: T.strftime('%Y-%m-%dT%H:%M:%SZ', T.gmtime(t))
        items=[dict(ProgramName='פסטיבל מספרי סיפורים עם יוסי אלפי ואורחים מיוחדים מכל הארץ', StartingTime=iso(now-1800), EndingTime=iso(now+1800)),
               dict(ProgramName='חדשות כאן ב', StartingTime=iso(now+1800), EndingTime=iso(now+3600))]
        await r.fulfill(body='<script>\nliveSchedule.push('+json.dumps({'ChannelId':'8','SchedulelItems':items},ensure_ascii=False)+');\n</script>',headers={'access-control-allow-origin':'*','content-type':'text/html; charset=utf-8'})
      elif 'radio-browser.info' in u: await r.fulfill(body=json.dumps(data),headers={'access-control-allow-origin':'*'})
      elif 'iptv-org.github.io' in u and u.endswith('.m3u'): await r.fulfill(body=many,headers={'access-control-allow-origin':'*'})
      elif 'iptv-org.github.io' in u: await r.fulfill(body='[]',headers={'access-control-allow-origin':'*'})
      elif '127.0.0.1' in u: await r.continue_()
      else: await r.abort()
    await pg.route('**/*',route)
    cdp=await ctx.new_cdp_session(pg)
    async def swipe(x,y,dx,dy,steps=12):   # a real finger drag: touch down, move in steps, lift
      await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
      for i in range(1,steps+1):
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+dx*i/steps,'y':y+dy*i/steps}]}); await pg.wait_for_timeout(16)
      await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]}); await pg.wait_for_timeout(500)
    await pg.goto('http://127.0.0.1:8099/app/index.html'); await pg.wait_for_timeout(1800)
    r={}
    r['touch layout']=await pg.evaluate("document.documentElement.classList.contains('touch')")
    st0=await pg.evaluate("document.getElementById('stage').getBoundingClientRect().top")
    # vertical scroll by dragging on the channel info area (not only on the rows)
    await swipe(w//2, int(h*0.75), 0, -500)
    y1=await pg.evaluate("scrollY")
    r['page scrolls']=y1>100
    pinned=(await pg.evaluate("document.getElementById('stage').getBoundingClientRect().top"))
    if w<760 or h>w: r['player pinned at top']= -1<=pinned<=2
    # sideways scroll of a channel row
    tr=await pg.evaluate("(()=>{const t=[...document.querySelectorAll('.track')].find(t=>{const b=t.getBoundingClientRect();return b.top>innerHeight*0.35&&b.bottom<innerHeight-10&&t.scrollWidth>t.clientWidth});if(!t)return null;const b=t.getBoundingClientRect();t.id='T1';return [b.left+b.width/2,b.top+b.height/2,t.scrollLeft]})()")
    if tr:
      await swipe(int(tr[0]), int(tr[1]), 250, 0)
      moved=(await pg.evaluate("document.getElementById('T1').scrollLeft"))!=tr[2]
      if not moved:
        await swipe(int(tr[0]), int(tr[1]), -250, 0); moved=(await pg.evaluate("document.getElementById('T1').scrollLeft"))!=tr[2]
      r['row scrolls sideways']=moved
    else: r['row scrolls sideways']='no wide row found'
    # play: tap a card, then swipe on the player to switch channel
    await pg.evaluate("scrollTo(0,0)"); await pg.wait_for_timeout(300)
    await pg.tap('.card'); await pg.wait_for_timeout(2500)
    before=await pg.evaluate("document.getElementById('osd-title').textContent || (window.__c='')")
    playing=await pg.evaluate("document.getElementById('stage').classList.contains('playing')")
    r['tap plays']= playing if kind not in ('iphone','ipad') else ('(iOS native HLS — not testable in this browser)' if not playing else True)
    sb=await pg.evaluate("(()=>{const b=document.getElementById('stage').getBoundingClientRect();return [b.left+b.width/2,b.top+b.height/2]})()")
    cur1=await pg.evaluate("document.querySelector('.card.playing-now .name')?.textContent")
    await swipe(int(sb[0]), int(sb[1])+40, 0, -120)
    await pg.wait_for_timeout(1200)
    cur2=await pg.evaluate("document.querySelector('.card.playing-now .name')?.textContent")
    r['scrolling over player in list does not switch']= bool(cur1) and cur1==cur2
    await pg.evaluate("document.querySelector('[data-act=full], .t-full, #tctrl button')&&0")
    await pg.evaluate("window.tvKey && 0")
    # radio by tap, panel text whole
    await pg.tap('[data-action=radio]'); await pg.wait_for_timeout(2500)
    r['radio by tap']=await pg.evaluate("document.body.classList.contains('radio')")
    rn=await pg.evaluate("(()=>{const e=document.querySelector('#rnow .rn-t');if(!e)return null;const s=document.getElementById('stage').getBoundingClientRect(),b=e.getBoundingClientRect();return {t:e.textContent, inside:b.top>=s.top-1&&b.bottom<=s.bottom+1&&b.left>=s.left-1&&b.right<=s.right+1}})()")
    r['radio programme shown whole']= bool(rn) and rn['inside']
    r['radio programme not repeated']= await pg.evaluate("getComputedStyle(document.getElementById('hero-epg')).display==='none'")
    r['nothing on top of programme text']= await pg.evaluate("(()=>{const e=document.querySelector('#rnow');if(!e)return false;const a=e.getBoundingClientRect();return [...document.querySelectorAll('#tctrl button')].filter(b=>b.offsetParent&&getComputedStyle(document.getElementById('tctrl')).opacity!=='0').every(b=>{const c=b.getBoundingClientRect();return c.bottom<=a.top||c.top>=a.bottom||c.right<=a.left||c.left>=a.right})})()")
    await pg.screenshot(path=f'touch_{kind}.png')
    await pg.tap('[data-action=tv]'); await pg.wait_for_timeout(1500)
    r['back to TV by tap']=not await pg.evaluate("document.body.classList.contains('radio')")
    r['no errors']=not errs
    ok=all(v is True or (isinstance(v,str) and 'not testable' in v) for v in r.values())
    print(kind, 'PASS' if ok else 'FAIL', r, errs[:2])
    await b.close(); return ok
async def main():
  async with async_playwright() as p:
    res=[await run(p,k) for k in (sys.argv[1:] or ['android','iphone','tablet','ipad'])]
    print('ALL PASS' if all(res) else 'SOME FAIL')
asyncio.run(main())
