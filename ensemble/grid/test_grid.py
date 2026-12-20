from pathlib import Path
from playwright.sync_api import sync_playwright
cap=Path(__file__).resolve().parents[1]/'build/grid/stage/build/capture'
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    page=b.new_page(offline=True,viewport={'width':1550,'height':920})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)[:100]))
    page.goto((cap/'Pipe-Grid.html').as_uri(),timeout=90000)
    assert page.locator('#panels button').count()==27,errors
    assert page.locator('#zones button').count()==5
    page.click('[data-t="18"]')
    page.click('#play')
    page.wait_for_function('running',timeout=30000)
    page.wait_for_timeout(650)
    def still(name):
        page.mouse.move(1,1)
        page.locator('#wall').screenshot(path=str(cap/(name+'.png')))
    still('launch')
    assert page.evaluate('tracks.every(t=>t.data.every(v=>v===0))')
    page.click('[data-t="63.5"]')
    page.wait_for_timeout(1050)
    still('performance')
    assert page.evaluate('tracks.some(t=>t.data.some(v=>Math.abs(v)>.0001))')
    assert page.evaluate('Math.abs(video.currentTime-position())<.3')
    for i in range(5):
        z=page.locator('#zones button').nth(i)
        z.click()
        assert page.evaluate('tracks.map(t=>t.solo)')==[j//2==i for j in range(10)]
        z.click()
    for i in range(27):
        page.locator('#panels button').nth(i).click()
        assert page.locator('#panels button:visible').count()==1
        if i==1:still('server')
        page.get_by_role('button',name='Return to wall').click()
    page.select_option('#chapter',index=4)
    assert 46<page.evaluate('position()')<47
    page.click('[data-t="24"]')
    page.wait_for_timeout(1700)
    assert page.evaluate('tracks.some(t=>t.data.some(v=>v!==0))')
    page.click('#play')
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors,errors
    print('PASS grid, launch silence, music, 27 zoom views, 5 treatment pairs, cue seeking, mobile')
    b.close()
