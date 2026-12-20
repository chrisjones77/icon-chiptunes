# The Pipe Says Who? · 32 monitors

[Watch the demo](../build/lab/stage/build/capture/Pipe-Lab.mp4) or [open the offline mixer](../build/lab/stage/build/capture/Pipe-Lab.html) in Chrome. Click Play to see startup or select Music first. Click a screen to enlarge it. ARCNET Top jumps directly to the LEXICON. Choose a pair to hear its inputs and Reset mix to return to the full band. Playback faders affect the ten recorded audio tracks. The instrument and network displays show what the machines received during recording.

## Where the pictures come from

One LEXICON and 31 separately booted ICON2 Video workstations share Dan's emulated ARCNET. Each number below identifies one machine and its own active video output. The 8 × 4 wall uses no offscreen views. The LEXICON runs the original ICON graphics path at 320 × 240 in four colours. Workstations use mode 5 at 320 × 240 in 16 colours.

| | | | | | | | |
|---|---|---|---|---|---|---|---|
|37 Voice RX|38 Keys RX|42 Title|1 ARCNET Top|43 Roster|39 Pump RX|40 Drums RX|41 UV RX|
|24 Lead|17 Synth|26 Scene|27 Scene|28 Scene|19 Brass|21 Drums|23 Guitar|
|16 Backing|18 Keys|29 Scene|30 Scene|31 Scene|20 Bass|22 Percussion|25 FX|
|44 Clock|32 Intake|33 Aeration|34 Pump|35 Clarifier|36 UV|45 Pair count|46 Peaks|

Node 24 coordinates the start of the ten musicians and six animation guests. The other stations run on messages. Each musician sends 826 numbered meter values, normally five per second. A busy player can reuse its current reading to catch up. Each process node pairs two sources by sequence number and draws its own machinery. Each two pairs travel together to a history node and onward to a status node. Those nodes flip once per batch. Each receiver keeps two running checksums and records its result to the shared disk. The title and roster have live level strips. The roster itself shows assignments.

The five status nodes report every ten pairs and again at the end. The server's QNX program measures source readings per second from the change in each reported count and elapsed 50 ms clock ticks. The first report establishes the time baseline. The yellow marker advances on reports. The total counts musician readings acknowledged through all three stages. This is application telemetry. It excludes raw ARCNET frames, server disk traffic, retransmissions and QNX control messages. Rates may spike as queues drain.

## Local build

Use the [previous train setup](../train/README.md) for the existing MIDI banks, QNX 2.05b / SSW 4.10.05 disk, private guest login environment and logged-in Quantum C build guest. Use a fresh output directory and independent copy of the disk. The recorder uses a 1 MiB server and the replacement ICON2 Video ROM in icon-emu ad760e3. No emulator changes are required.

```sh
umask 077
mkdir -p build/lab/stage
cp build/train/{compare,cues.h,chapters.json} build/lab/
python3 native/build.py "$SOCKET" --lab
python3 native/install.py "$BASE" build/lab/live.img --lab
cargo build --release --offline --locked --bin wall
(cd build/lab/stage && PIPE_LAB=1 PIPE_GRID=1 PIPE_METERS=1 ../../../target/release/wall "$ROM" ../live.img)
uv run --offline --with numpy --with scipy --with pillow python train/proof.py --lab
```

Inspect build/lab/commands.png and lex.png before export. Keep raw captures and system media private. Startup is condensed to 24 seconds. The launch sequence omits private shell rows. The host samples active displays for a 5 fps presentation, holds the final graphics on exit, adds bezels and mixes the ten recorded DACs without per-track time shifts.

```sh
sh train/export.sh --lab
"$BROWSER_PY" train/test_train.py --lab
```

[Machine receipts](../build/lab/stage/build/capture/receipt.txt) · [Page flips and timing](../build/lab/stage/build/capture/links.json). Timing measures milliseconds from the scheduled block to the page flip, using the second block of each two-pair batch for the history and status displays. The four values are minimum, median, 95th percentile and maximum.

The recorder writes out disk state after eight more seconds of emulation. During that period the server may still process messages while it services the other nodes’ result files. The last visible counter and the final QNX receipt are checked separately. The movie check reads the LEXICON counter directly from the captured glyphs. It also compares all 32 cells in three decoded MP4 frames with the native buffers active at those times.

## Recorded run

All 16 performers started within 194 microseconds of one another in emulated time. Every process node displayed 826 updates. Each history and status node displayed 413 batches. The three receiver checksums for each instrument agreed with its sender. The LEXICON screen showed 8,200 at the cut. Its final disk receipt recorded 415 reports and 8,260 readings. The last five short reports account for the 60-reading difference.

| Native process display | Median | 95th percentile | Maximum |
|---|---:|---:|---:|
| Intake | 241 ms | 266 ms | 282 ms |
| Aeration | 394 ms | 949 ms | 1,634 ms |
| Pumping | 256 ms | 472 ms | 587 ms |
| Clarifier | 244 ms | 515 ms | 1,208 ms |
| UV outfall | 249 ms | 374 ms | 586 ms |

## Opening review · first pass

[Revised movie](../build/lab/stage/build/capture/review/Pipe-Lab.mp4) · [Revised mixer](../build/lab/stage/build/capture/review/Pipe-Lab.html) · [Same cell at 22 seconds](../build/lab/stage/build/capture/review/comparison.png)

The opening magnifies the captured load message and the final two public terminal rows. A staggered sequence holds each shell until its guest begins drawing. The edit represents startup in condensed time. The original capture of station 46 contains a partially drawn login logo. Its shell and graphics are complete. The original exports remain in the parent folder.

To reproduce from this exact capture, run `sh lab/revise.sh`, `python3 lab/coverage_check.py`, `"$BROWSER_PY" train/test_train.py --lab --review` and `python3 lab/coverage_record.py` in the ensemble directory. The edit assumes a keyframe at 74.2 s. Check the generated film and mixer manifests separately against the local review harness. Both are held for human review. The assistant review notes apply to the recorded hashes only.
