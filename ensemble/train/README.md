# The Pipe Says Who? · ARCNET process units

[Watch the movie](../build/train/stage/build/capture/Pipe-Train.mp4) or [open the offline mixer](../build/train/stage/build/capture/Pipe-Train.html) in Chrome. Choose Music and press Play to skip the 24-second boot sequence. Select any cell to zoom. Use Solo pair to hear the instruments feeding a process unit. The faders change the playback audio. The recorded displays preserve the original network performance.

## One LEXICON and 21 ICON2 Video workstations

The ten [native instrument panels](../plant/README.md) and the six [SCADA animation guests](../native/README.md) retain their roles. Node 24 coordinates their start. Five more ICON2 guests run a separate Quantum C program named unit. Each receives readings from two musicians and draws one active video page plus two auxiliary pages in its RAM. The host captures the auxiliary buffers alongside the active display. They are extra views, not extra hardware nodes.

| Unit | ICON2 | ARCNET inputs | Auxiliary pages |
| --- | ---: | --- | --- |
| Intake | 32 | 24 lead, 16 backing | Vocal history and title |
| Aeration | 33 | 17 synth, 18 keys | Keys history and node assignments |
| Pumping | 34 | 19 brass, 20 bass | Pump history and score time |
| Clarifier | 35 | 21 drums, 22 percussion | Rhythm history and received pairs |
| UV outfall | 36 | 23 guitar, 25 FX | Outfall history and peaks |

In the 8 × 4 wall the top row is the five histories, title, LEXICON directory and bandleader roster. The middle rows are the 16 performers. The bottom contains the clock, five process units, clarifier pair counter and UV peaks. The roster shows assignments, not heartbeats. All process indications are musical illustrations.

## Data and timing

Each receiver attaches a distinct QNX name on its own node. The musicians locate their receiver before joining the band. Once per four score ticks, a musician samples its current DMA block, updates its native meter and sends an eight-byte message containing the protocol tag, role, sequence number and meter value. A QNX reply acknowledges each reading before drawing starts. Each sender’s sequence must advance by one. A 16-slot queue per sender holds early readings until the other instrument catches up. The rounded mean of the two levels drives water height, bubble count, rotor speed, suspended solids or UV lamp activity. A matching pair advances the process animation and swaps the video header. There is no host clock or audio envelope driving the units.

When a player misses a meter deadline it sends its current level for any skipped sequences. If the DMA reaches the end before the final meter update, the player samples the last block and sends outstanding readings before freeing the buffer. Counts measure delivered readings, including these catch-up values.

[Per-update readings](../build/train/stage/build/capture/readings.csv) come from the two numbers drawn on each guest history page. The exporter checks the rolling checksum for each sequence against both QNX endpoints and replays those values into a separate build of the drawing code. Every pixel must match all three recorded pages. The timing table reports minimum, median, 95th percentile and maximum from scheduled musical block to completed page flip. That includes sampling, queueing and drawing time.

The implementation assumes a healthy private emulator network. Send and receive are synchronous. A missing peer can stall the pair and exhaust the player's audio buffer. The recorder is bounded and the checks reject incomplete runs. These tests do not measure physical ARCNET token rotation.

The 24-second silent introduction condenses startup, uses unmodified login screen pixels and displays only the last two rows of the shell for the launch lines. The host arranges the guest buffers, scales console pixels, adds thin dividers, records the ten DACs and exports the movie and offline mixer. Raw terminal buffers are private.

## Local emulator take

The ten players and six animation guests began within 311 µs. Each of the five receivers processed 826 pairs. All 8,260 readings passed the sender and receiver checksum checks, and all 12,390 captured process pages matched the replay. The table measures the native page flip. The 5 fps movie samples the visible pages every 200 ms and can skip intermediate flips during catch-up.

| Unit | Median delay | 95th percentile | Maximum |
| --- | ---: | ---: | ---: |
| Intake | 261 ms | 290 ms | 306 ms |
| Aeration | 454 ms | 1251 ms | 2194 ms |
| Pumping | 292 ms | 529 ms | 642 ms |
| Clarifier | 285 ms | 580 ms | 1296 ms |
| UV outfall | 284 ms | 372 ms | 621 ms |

## Reproduce in the ensemble directory

Prepare the [plant](../plant/README.md) build inputs and a private logged-in development guest first. The animated six-screen program shares its existing cues and checker. Use a fresh destination image, stage directory, private login environment and the original ROM. BROWSER_PY should have Playwright and Chrome.

```sh
umask 077
mkdir -p build/train/stage
cp build/plant/{compare,cues.h,chapters.json} build/train/
python3 native/build.py "$SOCKET" --train
python3 native/install.py "$BASE" build/train/live.img --train
sh train/check.sh
cargo build --release --offline --locked --bin wall
(cd build/train/stage && PIPE_GRID=1 PIPE_METERS=1 PIPE_TRAIN=1 ../../../target/release/wall "$ROM" ../live.img)
uv run --offline --with numpy --with scipy --with pillow python train/proof.py
```

Inspect build/train/commands.png and lex.png before exporting to ensure the directory and command rows contain no private fields. The prologue assumes this system's login layout. Run `sh train/export.sh`, then `"$BROWSER_PY" train/test_train.py`. The independent drawing check uses macOS Clang. The exporter requires FFmpeg, NumPy, Pillow and SciPy. The numerical checks, received guest messages and browser checks are separate. See [receipts](../build/train/stage/build/capture/receipt.txt) and [link timing](../build/train/stage/build/capture/links.json).
