# The Pipe Says Who? · Control room

[Open the offline mixer](../build/plant/stage/build/capture/Pipe-Plant.html) in Chrome or [watch the full mix](../build/plant/stage/build/capture/Pipe-Plant.mp4). Press Play and try the chorus. Click a screen to enlarge it and click again to return. In the illustrated train, click a unit to isolate its two inputs. Click again for the full band. Reset mix restores the original fader positions.

The upper centre is the [six-screen QNX stage](../native/README.md). All ten side displays are recorded directly from the other ICON2 workstations. Their native QNX panels use the current DMA block for the number, peak ladder and rolling history. They keep showing their own local signal when you change the playback mix. The units and readings are fictional.

The separate modern graphic below the stage runs locally in the browser. Each of its five units takes the corresponding row of instruments. The renderer measures 100 ms RMS windows from the recorded guest DACs, normalizes each part to its own active range, and applies a short decay. Each fader, mute and solo scales the corresponding envelope. The resulting pair level drives the liquid, activity and level indicators. The movie uses the same renderer at full mix. These are musical cues, with no process simulation or real telemetry.

| Stage | Left | Right |
| --- | --- | --- |
| Intake | 24 · lead vocals | 16 · backing vocals |
| Aeration | 17 · synth | 18 · keys |
| Pumping | 19 · brass | 20 · bass |
| Clarifier | 21 · drums | 22 · percussion |
| UV outfall | 23 · guitar | 25 · effects |

## Local rebuild

Follow the native stage instructions through cue generation and building the comparison program. Use the same private SDK socket, ROM, login environment and empty base. Run from ensemble with a fresh output directory. BROWSER_PY must have Playwright, with Chrome installed. Keep disks, keys, logs and generated media local.

```sh
umask 077
mkdir -p build/plant/stage
cp build/opera/{cues.h,chapters.json,compare} build/plant/
python3 native/build.py "$SOCKET" --plant
python3 native/install.py "$BASE" build/plant/live.img --plant
cargo build --release --locked --offline --bin wall
(cd build/plant/stage && PIPE_METERS=1 ../../../target/release/wall "$ROM" ../live.img)
uv run --offline --with numpy --with scipy --with pillow python plant/render.py
"$BROWSER_PY" plant/movie.py
sh plant/mux.sh
uv run --offline --with numpy python wall/verify.py --plant
"$BROWSER_PY" wall/test_wall.py --plant
```

Use the render command with --console for HTML-only changes. The mixer embeds the recordings and has no server dependency.
