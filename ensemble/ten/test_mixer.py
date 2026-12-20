"""Offline Chrome playback and control smoke test."""
from pathlib import Path
from playwright.sync_api import sync_playwright
folder=Path(__file__).resolve().parents[1]/'build/ten/take/build/capture'
with sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome')
    page=browser.new_page(offline=True,viewport={'width':1380,'height':860})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)[:130]))
    page.goto((folder/'Pipe-Ten-Mixer.html').as_uri(),timeout=90000)
    assert page.locator('article').count()==10
    page.click('[data-t="39.5"]')
    page.click('#play')
    page.wait_for_function('running',timeout=40000)
    page.wait_for_timeout(1500)
    page.screenshot(path=str(folder/'mixer.png'))
    def levels(want):
        page.wait_for_timeout(250)
        v=page.evaluate('tracks.map(t=>Math.round(t.g.gain.value*100))')
        print(v,flush=True)
        assert v==want
    levels([100]*10)
    page.get_by_role('button',name='Solo Bass',exact=True).click()
    levels([0]*5+[100]+[0]*4)
    page.get_by_role('button',name='Solo Drums',exact=True).click()
    levels([0]*5+[100,100]+[0]*3)
    page.get_by_role('button',name='Mute Drums',exact=True).click()
    levels([0]*5+[100]+[0]*4)
    page.get_by_role('slider',name='Volume Bass',exact=True).fill('59')
    levels([0]*5+[59]+[0]*4)
    page.click('#reset')
    page.get_by_role('button',name='Instrumental',exact=True).click()
    levels([0,0]+[100]*8)
    page.click('#reset')
    page.click('[data-t="133"]')
    page.wait_for_timeout(1500)
    print(page.evaluate('[position(),video.currentTime,ctx.state,tracks.map(t=>t.buf.duration)]'))
    assert page.evaluate('video.readyState>=2 && Math.abs(position()-video.currentTime)<.2 && position()>133')
    page.click('#play')
    assert page.evaluate('!running && video.paused')
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.click('#play')
    page.wait_for_function('running')
    page.locator('#seek').fill('168.5')
    page.wait_for_function('!running && offset===0',timeout=4000)
    assert not errors,errors
    browser.close()
    print('PASS offline')
