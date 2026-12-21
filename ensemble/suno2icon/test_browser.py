"""Browser smoke test for the exported, offline A/B player."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(file):
    with sync_playwright() as driver:
        browser = driver.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1100, "height": 850})
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(file.resolve().as_uri(), timeout=60000)
        page.set_default_timeout(10000)
        page.click("#play")
        page.wait_for_function("running && position()>.15")
        page.keyboard.press("b")
        page.wait_for_function(
            "side===1 && position()>.15 && gains[1].gain.value>0 && gains[0].gain.value<.005"
        )
        can_loop = page.evaluate("song.duration >= 8")
        assert page.is_enabled("#loop") == can_loop
        if can_loop:
            page.click("#loop")
            page.wait_for_function("running && loop!==null && sources.every(s=>s.loop)")
        if page.locator("#chapter option").count() > 1:
            page.select_option("#chapter", index=1)
        elif can_loop:
            page.click("#loop")
        page.wait_for_function("running && loop===null")
        page.click("#play")
        for i in range(page.locator("#songs button").count()):
            page.locator("#songs button").nth(i).click()
            for j in range(page.locator("#left option").count()):
                page.select_option("#left", str(j))
                page.click("#play")
                page.wait_for_function(
                    'running && position()>.15 || state.textContent.includes("failed")'
                )
                assert page.evaluate(
                    "running && sources.every(s=>Math.abs(s.buffer.duration-song.duration)<.001)"
                )
                page.click("#play")
                print(page.locator("#left option:checked").inner_text(), flush=True)
        page.set_viewport_size({"width": 375, "height": 740})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    check(Path(sys.argv[1]))
