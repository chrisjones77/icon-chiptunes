"""Exercise the local mixer and decode the delivery, including the final shot."""

from pathlib import Path
import subprocess as sp, json
import numpy as np
from playwright.sync_api import sync_playwright

b = Path(__file__).resolve().parents[1] / "build/qsb"
movie = b / "QSB-5-Bit.mp4"
video, audio = json.loads(
    sp.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", movie])
)["streams"]
assert (video["width"], video["height"], int(video["nb_frames"])) == (2560, 960, 1083)
assert audio["channels"] == 2 and abs(float(audio["duration"]) - 216.6) < 0.01
ff = ["ffmpeg", "-v", "error", "-i", movie]
pcm = np.frombuffer(sp.check_output(ff + ["-vn", "-f", "f32le", "-"]), "<f4").reshape(
    -1, 2
)
print("AAC peak and RMS", np.max(abs(pcm), axis=0), pcm.std(0))
assert np.isfinite(pcm).all() and np.max(abs(pcm)) < 1 and min(pcm.std(0)) > 0.03
frames = np.frombuffer(
    sp.check_output(
        ff
        + [
            "-an",
            "-vf",
            "fps=1,scale=640:240",
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "-",
        ]
    ),
    "u1",
).reshape(-1, 4, 60, 8, 80)
coverage = (np.ptp(frames, axis=0) > 32).sum((1, 3))
print("Animated positions per screen", coverage)
assert coverage.min() > 250
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto((b / "QSB-Mixer.html").as_uri(), wait_until="domcontentloaded")
    page.wait_for_function('!document.getElementById("play").disabled', timeout=60000)
    assert (
        page.locator("section").count() == 9
        and page.locator("#jump option").count() == 57
    )
    page.click("#play")
    page.wait_for_function(
        "v.currentTime>.8 && tracks.every(p=>p.src) && ctx.state==='running'"
    )
    page.click("#low")
    assert page.evaluate("tracks.filter(p=>!p.mute).length") == 3
    page.click("#reset")
    page.click('[aria-label="solo Bass"]')
    page.wait_for_function("tracks[5].g.gain.value>.98 && tracks[2].g.gain.value<.01")
    page.click("#reset")
    page.select_option("#jump", index=42)
    page.wait_for_function("v.currentTime>160 && !v.seeking && tracks.every(p=>p.src)")
    page.click("#glass")
    assert page.locator("#glass.big").count() == 1
    page.click("#full")
    page.click("#play")
    page.wait_for_function("v.paused && tracks.every(p=>!p.src)")
    page.set_viewport_size({"width": 390, "height": 800})
    assert page.evaluate("document.body.scrollWidth<=390")
    assert not errors, errors
    browser.close()
print("Mixer playback, solo, presets, seek, zoom, pause and phone width passed")
