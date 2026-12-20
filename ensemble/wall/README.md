# The Pipe Says Who? · Six-screen ICON2 wall

Open the [local mixer](../build/wall/stage/build/capture/Pipe-Wall.html) in Chrome and press Play. Click any tile to enlarge it and click again to see the band’s whole picture. Bezels toggles the monitor borders. M mutes a part and S solos one or more. Reset restores the mix. The [wall movie](../build/wall/stage/build/capture/Pipe-Wall.mp4) and [seamless movie](../build/wall/stage/build/capture/Pipe-Continuous.mp4) use the same performance.

One LEXICON at node 1 boots sixteen ICON2 Video workstations over a local emulated ARCNET. Nodes 16–25 play the [ten-part arrangement](../ten/README.md), including eight MIDI instruments and two sampled vocal parts. The other six run video.c under QNX 2.05b. Each row reads left to right.

| Left | Centre | Right |
| --- | --- | --- |
| 26 | 27 | 28 |
| 29 | 30 | 31 |

## Timing and graphics

The recorder starts the leader first so it can finish loading its vocal banks. Once every display is in mode 5, keyboard input opens the rendezvous on 24 and admits the followers a quarter second apart. That spacing controls discovery traffic only. The leader waits for all fifteen QNX virtual circuits before starting its silent DMA clock. Each peer measures three round trips and uses the fastest to estimate the leader's clock. All sixteen guests use their own DMA deadlines for playback. They share Dan's icon-emu simulation clock. These measurements describe this emulated LAN only.

The build prepares the original SCADA animation offline at four updates per second. The earlier ten-player recording supplies a visual amplitude envelope only. Each guest loads its own 320 × 240, 16-colour tile banks, decompresses LZ4 keyframes or changes against the same page two frames ago, then switches the video header between two local pages. The six screens form a 960 × 480 pixel canvas. Scene drawing is precomputed. Decompression, patching, timing and display run on the ICONs.

The recorder saves the palette and packed pixels at each page switch. Export compares every capture with the source, samples each screen at its observed time at 20 Hz and scales the result to 1080p. It holds the first and last pictures over the count-in and tail. The stereo track comes from this run's ten DACs with no per-channel timing offsets. The offline mixer uses ten FLAC channels and a muted video.

## Reproduce from the ensemble directory

First complete the [ten-node build and capture](../ten/README.md). Keep its generated headers, assembly, banks, score, references and mix. Use the same private SDK guest, unused base image with no /pipe directory, ROM and login environment. Keep the original release assets and build/reference-frames.npz under icon/wrbg-pipe-release. Install liblz4, FFmpeg and Playwright with Chrome. Use a fresh stage directory and image filename for each run. Keep all disks and logs private.

```sh
umask 077
mkdir -p build/wall
uv run --offline --with numpy --with scipy --with pillow python wall/pack.py 5
uv run --offline --with numpy python wall/check_banks.py
python3 wall/build.py "$SOCKET"
python3 wall/install.py "$BASE" build/wall/rig.img
cargo build --offline --release --locked --bin wall
mkdir build/wall/stage
(cd build/wall/stage && ../../../target/release/wall "$ROM" ../rig.img)
uv run --offline --with numpy --with scipy --with pillow python wall/export.py
uv run --offline --with numpy python wall/verify.py
python3 wall/test_wall.py
```

Inspect receipt.txt for the guest counts, video-check.json for screen timing and mix.json for audio checks in build/wall/stage/build/capture. The audio late counter measures longer polling gaps. The video counter records page changes after their scheduled 50 ms slot.

## Recorded run

Using icon-emu ad760e3, all sixteen guests started within 331 µs. Each of the ten musicians completed 3,304 blocks. The instrument guests triggered 7,965 notes in total. All six video guests displayed 661 frames without missing a scheduled slot. All 3,966 packed pages and palettes matched. The median observed spread across each set of six flips was 500 µs and the maximum was 524 µs. The recorder checks roughly every 0.5 ms during most of the song, so these values include sampling uncertainty. Audio polling gaps occurred on all players, with no reported underruns.
