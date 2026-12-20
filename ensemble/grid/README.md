# The Pipe Says Who? · 8 × 4 control room

[Offline mixer](../build/grid/stage/build/capture/Pipe-Grid.html) · [Full movie](../build/grid/stage/build/capture/Pipe-Grid.mp4)

Press Play in Chrome. The 24-second silent startup condenses the LEXICON boot, the sixteen staggered network boots, QNX login, terminal configuration and the actual launch lines. Choose Login, Shell or Music to jump ahead. Click a console to enlarge it and click again to return. Each of the five bottom treatment cells solos its instrument pair. Click again to restore all parts. The treatment train reacts to the mix. The recorded guest meters show their original signals.

## What the 32 cells represent

Every cell is 320 × 240 in the 2560 × 960 recording. The two middle rows contain the ten native musician panels and six native [animation screens](../native/README.md). One LEXICON serves the same sixteen ICON2 Video workstations. Node 24 plays lead vocals and coordinates the start. No extra machines are simulated for the dashboards.

The top row includes a typeset excerpt of the LEXICON terminal, segment packet totals and per-node activity, coordinator status, playback time, R02 editorial cues, MIDI attacks and the recorded ten-channel levels. The bottom row includes a rotating launch history, the five browser-rendered [treatment units](../plant/README.md), page counts and measured DMA start offsets. The host draws these supporting displays. The levels represent musical energy, not physical readings.

The prologue uses workstation boot, login and command pixels from a second boot of the same disk, with private prompts replaced by masks. The server listing and network observations come from the performance run. The two command types are `/pipe/pipe /pipe/r24 0` for the bandleader and `/pipe/video /pipe/r26 0` for the upper-left animation, with node and part arguments varying per machine. The launch log repeats these commands for inspection during the performance. The QNX guests handle the clock exchange over emulated ARCNET.

## Reproduce locally

Build the plant edition first. Use its private disk, SDK-derived assets and environment. Keep the entire build directory private, particularly raw terminal captures. Inspect the prompt and final two command lines before exporting with a different disk or login setup. The updated recorder can collect startup and music in one pass. PIPE_PROLOGUE=1 stops after the commands for a separate boot pass if needed.

```sh
umask 077
mkdir -p build/grid/stage
cp build/plant/{live.img,chapters.json,cues.h,compare} build/grid/
cargo build --release --locked --offline --bin wall
(cd build/grid/stage && PIPE_GRID=1 PIPE_METERS=1 ../../../target/release/wall "$ROM" ../live.img)
uv run --offline --with numpy --with scipy --with pillow python grid/take.py
uv run --offline --with numpy --with scipy --with pillow python grid/plates.py
uv run --offline --with numpy --with scipy --with pillow python grid/mixer.py
"$BROWSER_PY" plant/movie.py --grid
sh grid/mux.sh
uv run --offline --with numpy python wall/verify.py --grid
"$BROWSER_PY" grid/test_grid.py
```

The compositor uses macOS Menlo and the browser scripts use Playwright with Chrome. The grid samples captured consoles at 5 Hz and renders the movie's treatment units at 20 Hz. In this take all 4,956 native animation pages matched the drawing check, all sixteen guests completed playback and their observed start spread was 210 µs on the shared emulator clock.
