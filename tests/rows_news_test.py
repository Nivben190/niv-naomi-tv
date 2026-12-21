# Hila's rows: no foreign news; the few news channels at the end of "main"; channel 16 counted as news; no separate news row
import asyncio
from playwright.async_api import async_playwright
from common import launch
E=lambda tid,g,n:f'#EXTINF:-1 tvg-id="{tid}" group-title="{g}",{n}\nhttp://127.0.0.1:8099/redir/ch1/master.m3u8\n'
m3u='#EXTM3U\n'+E('Kan11.il@SD','General','Kan 11')+E('Keshet12.il@SD','General','Keshet 12')+E('Channel13.il@SD','General','Channel 13')+E('i24NEWSHebrew.il@SD','News','i24NEWS Hebrew')+E('KnessetChannel.il@SD','Legislative','Knesset Channel')+E('5Sport.il@SD','Sports','5Sport')+E('Junior.il@SD','Kids','Junior')+E('Ch16.il@SD','Undefined','ערוץ 16')+E('Channel9.il@SD','General','Channel 9')
async def main():
  async with async_playwright() as p:
    b=await launch(p); pg=await (await b.new_context(viewport={'width':1600,'height':900})).new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if 'iptv-org.github.io' in u and u.endswith('.m3u'): await r.fulfill(body=m3u,headers={'access-control-allow-origin':'*'})
      elif 'iptv-org.github.io' in u: await r.fulfill(body='[]',headers={'access-control-allow-origin':'*'})
      elif '127.0.0.1' in u: await r.continue_()
      else: await r.abort()
    await pg.route('**/*',route); await pg.goto('http://127.0.0.1:8099/app/index.html'); await pg.wait_for_timeout(2500)
    rows=await pg.evaluate("()=>{const out=[];document.querySelectorAll('.row').forEach((s,i)=>out.push(s.querySelector('.row-title').textContent))return out}".replace('))return','));return'))
    print('rows:', rows)
    main=await pg.evaluate("()=>[...document.querySelectorAll('.row')][0].querySelector('.track')?[...document.querySelectorAll('.row')][0].querySelectorAll('.card .name'):[]")
    names=await pg.evaluate("()=>[...[...document.querySelectorAll('.row')][0].querySelectorAll('.card .name')].map(e=>e.textContent)")
    print('main row:', names)
    ok = not any('חדשות' in r for r in rows) and not any('אנגלית' in r for r in rows) and rows[0]=='ערוצים מרכזיים' and rows[1]=='ספורט' and len(names)>=6 and any('16' in n for n in names[-3:]) and errs==[]
    nine=await pg.evaluate("()=>[...document.querySelectorAll('.card .name')].some(e=>/^(ערוץ 9|Channel 9)$/.test(e.textContent.trim()))"); print('channel 9 gone:', not nine); ok = ok and not nine
    print('errors:',errs); print('ROWS_NEWS','PASS' if ok else 'FAIL')
    await b.close()
asyncio.run(main())
