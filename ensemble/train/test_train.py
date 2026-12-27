from pathlib import Path
from playwright.sync_api import sync_playwright
import sys
lab='--lab' in sys.argv
cap=Path(__file__).resolve().parents[1]/('build/groove' if '--groove' in sys.argv else 'build/lab' if lab else 'build/train')/'stage/build/capture'
five='--five' in sys.argv
if five:cap=cap.parents[3]/('synth' if '--synth' in sys.argv else 'five')
if lab and '--review' in sys.argv:cap=cap/'review'
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    page=b.new_page(offline=True,viewport={'width':1550,'height':920})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)[:100]))
    page.goto((cap/('Five-Bit.html' if five else 'Pipe-Lab.html' if lab else 'Pipe-Train.html')).as_uri(),timeout=90000)
    assert page.locator('#panels button').count()==32,errors
    assert page.locator('#units button').count()==5
    page.click('[data-t="10"]' if five else '[data-t="18"]')
    page.click('#play')
    page.wait_for_function('running',timeout=30000)
    page.wait_for_timeout(650)
    def still(name):
        page.mouse.move(1,1)
        page.locator('#wall').screenshot(path=str(cap/(name+'.png')))
    still('launch')
    assert page.evaluate('tracks.every(t=>t.data.every(v=>v===0))')
    if five:
        page.click('[data-t="12"]')
        page.wait_for_timeout(4700)
        still('marquee')
        assert page.evaluate('tracks.slice(2).some(t=>t.data.some(v=>Math.abs(v)>.0001))')
        assert page.evaluate('tracks.slice(0,2).every(t=>t.data.every(v=>v===0))')
        assert page.evaluate('Math.abs(video.currentTime-position())<.3')
    page.click('[data-t="63.5"]')
    page.wait_for_timeout(1050)
    still('performance')
    assert page.evaluate('tracks.some(t=>t.data.some(v=>Math.abs(v)>.0001))')
    assert page.evaluate('Math.abs(video.currentTime-position())<.3')
    if '--groove' in sys.argv:
        page.click('#stage')
        assert page.locator('#node').inner_text()=='BAND STAGE'
        assert page.evaluate('video.style.transform.includes("scale(2)")')
        still('band')
        for name,roles in [('Trio',[1]),('Lead',[0]),('Voices',[0,1])]:
            page.get_by_role('button',name=name,exact=True).click()
            assert page.evaluate('tracks.map(t=>t.solo)')==[i in roles for i in range(10)]
        page.click('#reset')
        page.get_by_role('button',name='Return to wall').click()
    for i in range(5):
        z=page.locator('#units button').nth(i)
        z.click()
        assert page.evaluate('tracks.map(t=>t.solo)')==[j//2==i for j in range(10)]
        page.click('#reset')
    assert page.locator('canvas').count()==0
    if lab:
        assert sorted(page.evaluate('rects.map(r=>r[4])'))==[1]+list(range(16,47))
        page.click('#top')
        assert page.locator('#node').inner_text()=='NODE 1'
        page.click('#wide')
    for i in range(32):
        page.locator('#panels button').nth(i).click()
        assert page.locator('#panels button:visible').count()==1
        if i==3:still('server')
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
    print('PASS grid, launch silence, music, 32 zoom views, 5 treatment pairs, cue seeking, mobile')
    b.close()
