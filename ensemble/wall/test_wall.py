"""Exercise recorded wall, tile enlargement, transport and audio isolation offline."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
folder=Path(__file__).resolve().parents[1]/('build/plant' if '--plant' in sys.argv else 'build/opera' if '--native' in sys.argv else 'build/wall')/'stage/build/capture'
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    page=b.new_page(offline=True,viewport={'width':1380,'height':900})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)[:150]))
    page.goto((folder/('Pipe-Plant.html' if '--plant' in sys.argv else 'Pipe-Wall.html')).as_uri(),timeout=90000)
    assert page.locator('#panels button').count()==(16 if '--plant' in sys.argv else 6)
    assert page.locator('article').count()==10
    if '--native' in sys.argv or '--plant' in sys.argv:
        assert page.locator('#chapter option').count()==24
        page.select_option('#chapter',index=4)
        assert 'thermos' in page.locator('#note').inner_text().lower() or 'operator' in page.locator('#note').inner_text().lower()
        assert 22<page.evaluate('video.currentTime')<23
        page.select_option('#chapter',index=0)
    page.click('[data-t="39.5"]')
    page.click('#play')
    page.wait_for_function('running',timeout=40000)
    page.wait_for_timeout(1600)
    page.mouse.move(2,2)
    page.screenshot(path=str(folder/'mixer.png'))
    if '--plant' in sys.argv:
        assert page.locator('#zones button').count()==5
        page.locator('#wall').screenshot(path=str(folder/'plant.png'))
        for i in range(5):
            zone=page.locator('#zones button').nth(i)
            zone.click()
            page.wait_for_timeout(100)
            assert page.evaluate('tracks.map(t=>t.solo)')==[j//2==i for j in range(10)]
            assert page.evaluate("Array.from(document.querySelectorAll('#zones button'),b=>+b.dataset.level)").count(0)>=4
            zone.click()
            assert not page.evaluate('tracks.some(t=>t.solo)')
        page.evaluate('tracks.forEach(t=>t.f.value=0);mix()')
        page.wait_for_timeout(200)
        assert page.evaluate("Array.from(document.querySelectorAll('#zones button'),b=>+b.dataset.level)")==[0]*5
        page.click('#reset')
    for node in range(16 if '--plant' in sys.argv else 26,32):
        page.get_by_role('button',name=f'Enlarge node {node}').click()
        assert page.locator('#node').inner_text()==f'NODE {node}'
        assert page.locator('#panels button:visible').count()==1
        assert page.evaluate('video.style.transform.includes("scale")')
        page.get_by_role('button',name='Return to wall').click()
    page.click('#lines')
    assert page.locator('#lines').get_attribute('aria-pressed')=='false'
    page.get_by_role('button',name='Solo Bass',exact=True).click()
    page.wait_for_timeout(300)
    assert page.evaluate('tracks.map(t=>Math.round(t.g.gain.value))')==[0,0,0,0,0,1,0,0,0,0]
    page.click('#reset')
    page.click('[data-t="133"]')
    page.wait_for_timeout(1400)
    assert page.evaluate('Math.abs(video.currentTime-position())<.2 && position()>133')
    page.click('#play')
    assert page.evaluate('!running && video.paused')
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors,errors
    b.close()
    print('PASS 16 displays and five paired units' if '--plant' in sys.argv else 'PASS offline playback, six tile views, bezels, solo, reset, seek, pause and mobile width')
