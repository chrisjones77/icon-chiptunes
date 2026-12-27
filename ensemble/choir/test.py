"""Exercise the exported, self-contained mixer over file:// with the network disabled."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

take = Path(__file__).resolve().parents[1] / "build/choir"
opening = "--opening" in sys.argv
offset = 26 if opening else 0
out = take.parent / "encore" if opening else take

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(offline=True, viewport={"width": 1280, "height": 1024})
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto((out / "Pipe-Choir.html").as_uri())
    page.wait_for_function("!document.querySelector('#play').disabled")
    assert page.locator(".strip").count() == 12
    assert page.evaluate(
        "(n)=>channels.every(c=>Math.abs(c.buf.duration-n)<.02)", 169 + offset
    )
    # Exercise the 40 ms scheduling lead-in in one browser task.
    page.evaluate("""() => {
        move(0);
        play.click();
        play.click();
        if (at < 0 || at > total) throw Error('invalid paused position: ' + at);
        play.click();
        if (!playing || sources.length !== channels.length) throw Error('restart failed');
        play.click();
        move(0);
    }""")
    if opening:
        page.locator("#title").click()
        page.locator("#play").click()
        page.wait_for_function(
            "v.currentTime>12.4 && !v.paused && Math.abs(pos()-v.currentTime)<.25"
        )
        page.locator("#jump").select_option(label="5-Bit title")
        page.wait_for_function(
            "v.currentTime>17 && !v.paused && Math.abs(pos()-v.currentTime)<.25"
        )
        page.locator("#play").click()
        page.screenshot(path=out / "title.png")
        page.locator("#jump").select_option(label="Concert")
        page.wait_for_function("Math.abs(v.currentTime-26)<.1")
    page.locator("#jump").select_option(label="First chorus")
    page.locator("#play").click()
    page.wait_for_function(
        f"v.currentTime>{40 + offset} && !v.paused && Math.abs(pos()-v.currentTime)<.25"
    )
    assert "Buffer overflow" in page.locator("#lyric").inner_text()
    page.locator("#play").click()
    page.get_by_role("button", name="Trio", exact=True).click()
    assert page.locator(".strip:not(.off)").count() == 3
    page.get_by_role("button", name="Mute Alto").click()
    assert page.locator(".strip:not(.off)").count() == 2
    page.get_by_role("button", name="Reset mix").click()
    assert page.locator(".strip:not(.off)").count() == 12
    page.get_by_role("button", name="Solo Lead").click()
    assert page.locator(".strip:not(.off)").count() == 1
    page.get_by_label("Lead volume").press("ArrowLeft")
    assert page.locator("output").first.inner_text() == "99%"
    page.get_by_role("button", name="Reset mix").click()
    page.screenshot(path=out / "board.png")
    page.locator("#stage").click()
    assert page.locator("#glass.stage").count() == 1
    page.locator("#top").click()
    assert page.locator("#focus").input_value() == "3"
    for i in range(32):
        page.locator("#focus").select_option(str(i))
        assert page.locator("#glass.zoom").count() == 1
    page.locator("#focus").select_option("-1")
    page.locator("#zoom").click()
    assert page.locator("#glass.zoom").count() == 1
    page.locator("#glass").click()
    page.locator("#jump").select_option(label="Outro")
    page.locator("#play").click()
    page.wait_for_function(
        f"v.currentTime>{149.3 + offset} && !v.paused && Math.abs(pos()-v.currentTime)<.25"
    )
    page.locator("#play").click()
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth<=390")
    assert not errors, errors
    print(
        "Offline decode, synchronized playback, seeks, zoom, solo, mute, gain and presets passed."
    )
    browser.close()
