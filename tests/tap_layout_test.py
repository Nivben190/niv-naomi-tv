# On phones of every common width: every top button must be the thing a finger actually hits (nothing on top of it)
import asyncio, json
from playwright.async_api import async_playwright
from common import launch, APP_DIR, ENGINE
exec(open('radio_test.py').read().split('TIZEN =')[0].split('from playwright.async_api import async_playwright')[1])
async def main():
  async with async_playwright() as p:
    b=await launch(p)
    fails=0
    for w,h in [(320,568),(360,780),(375,667),(390,844),(414,896),(430,932),(768,1024),(1024,1366)]:
      ctx=await b.new_context(viewport={'width':w,'height':h}, is_mobile=True, has_touch=True, device_scale_factor=3)
      pg=await ctx.new_page()
      async def route(r):
        u=r.request.url
        if 'kan.org.il' in u:
          import time as T
          now=int(T.time()); iso=lambda t: T.strftime('%Y-%m-%dT%H:%M:%SZ', T.gmtime(t))
          items=[dict(ProgramName='פסטיבל מספרי סיפורים עם יוסי אלפי ואורחים מיוחדים', StartingTime=iso(now-1800), EndingTime=iso(now+1800)),
                 dict(ProgramName='חדשות כאן ב', StartingTime=iso(now+1800), EndingTime=iso(now+3600))]
          await r.fulfill(body='<script>\nliveSchedule.push('+json.dumps({'ChannelId':'8','SchedulelItems':items},ensure_ascii=False)+');\n</script>',headers={'access-control-allow-origin':'*','content-type':'text/html; charset=utf-8'})
        elif 'radio-browser.info' in u: await r.fulfill(body=json.dumps(data),headers={'access-control-allow-origin':'*'})
        elif 'iptv-org.github.io' in u and u.endswith('.m3u'): await r.fulfill(body=m3u,headers={'access-control-allow-origin':'*'})
        elif 'iptv-org.github.io' in u: await r.fulfill(body='[]',headers={'access-control-allow-origin':'*'})
        elif '127.0.0.1' in u: await r.continue_()
        else: await r.abort()
      await pg.route('**/*',route)
      await pg.goto('http://127.0.0.1:8099/app/index.html'); await pg.wait_for_timeout(1200)
      await pg.tap('[data-action=radio]'); await pg.wait_for_timeout(1500)
      res=await pg.evaluate("""()=>{const out=[];for(const b of document.querySelectorAll('.top-btn')){if(!b.offsetParent)continue;const r=b.getBoundingClientRect();if(r.left<0||r.right>innerWidth){out.push([b.dataset.action,false,'off-screen']);continue;}const x=r.left+r.width/2,y=r.top+r.height/2;const hit=document.elementFromPoint(x,y);out.push([b.dataset.action, !!hit&&(hit===b||b.contains(hit)), hit&&(hit.id||hit.className)]);}
        const c=document.getElementById('clock').getBoundingClientRect(), a=document.querySelector('.top-actions').getBoundingClientRect();
        const cut=[...document.querySelectorAll('.e-t, .c-prog span, .g-dtitle')].filter(e=>e.offsetParent && (e.scrollWidth>e.clientWidth+2 || (getComputedStyle(e).webkitLineClamp==='none' && e.scrollHeight>e.clientHeight+2))).map(e=>e.textContent.slice(0,30));
        return {cut, btns:out, clockOverActions: !(c.bottom<=a.top||c.top>=a.bottom||c.right<=a.left||c.left>=a.right)}}""")
      bad=[x for x in res['btns'] if not x[1]]
      if bad or res['clockOverActions'] or res['cut']: fails+=1
      print(w, 'covered:', bad, '| clock overlaps buttons:', res['clockOverActions'], '| cut text:', res['cut'])
      if w==390: await pg.screenshot(path='phone_top.png', clip={'x':0,'y':0,'width':390,'height':300})
      for want in ['radio','tv']:
        await pg.tap(f'[data-action={want}]'); await pg.wait_for_timeout(900)
      await ctx.close()
    print('PASS' if not fails else 'FAIL')
    await b.close()
asyncio.run(main())
