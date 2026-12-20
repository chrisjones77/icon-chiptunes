# The Pipe Says Who? · Ten ICON2s

This local performance uses one LEXICON and ten ICON2 Video workstations under ICON Series SSW 4.10.05 and QNX 2.05b. It uses Dan's unmodified icon-emu core at ad760e3. The original four-node version lives [one directory up](../README.md).

Open [the mixer](../build/ten/take/build/capture/Pipe-Ten-Mixer.html) in Chrome. Press Play, select Rhythm, then add the synth using its S button. Reset mix restores the whole ensemble. M mutes a channel and S solos any combination. The meters under the controls follow the mix. The ten small screens in the [video](../build/ten/take/build/capture/Pipe-Ten.mp4) show the original guest output throughout, even when muted. The centre is the archived 351-frame SCADA pixel film composited during the video edit.

| Node | Source | MIDI attacks |
|---|---|---:|
| 24 | Lead vocal, bandleader | sampled vocal |
| 16 | Backing vocals | sampled vocal |
| 17 | Synth | 2,122 |
| 18 | Keyboard | 2,203 |
| 19 | Brass | 137 |
| 20 | Bass | 1,434 |
| 21 | Drums | 1,637 |
| 22 | Percussion | 81 |
| 23 | Guitar | 138 |
| 25 | FX | 213 |

## Audio and timing

The source is the ten-pair Suno export of SCADA Chiptune 49994749-b70b-4972-8c36-e62ab2c917e1. The earlier ZIP matches the SHA-256 in the [original arrangement](../../icon/wrbg-pipe-suno/README.md). Each MIDI file is also matched byte for byte to the archive. These are extracted parts, so note choices can differ from a studio score.

The score compiler reads tempo changes and paired note events. The eight instrument scores share a 200 ms offset relative to the two vocal WAVs, based on the [prior onset measurements](../../icon/wrbg-pipe-suno/build/alignment.json). This is source alignment before playback. Each note maps to a sample in its original register. For pitched parts, the compiler estimates harmonic levels and phases from the instrument stem, then synthesizes a tuned attack and repeating sustain. Drum and percussion keys use filtered one-shots. The guests schedule note offsets within each 320-sample block, apply velocities, allocate voices and mix the samples locally. Drum tails last 170 ms. The score uses 24 voice slots per instrument to accommodate notes starting and ending in the same block.

Only the singers decode continuous audio. Each 48 kHz stereo vocal is reduced to mono at 6,400 Hz and compressed in blocks of 40 samples with an adaptive scale and direct or differential three-bit codes. Playback has an audible bandwidth limit. Each guest uses its own 6,400 Hz DAC clock, 32-block mirrored DMA ring and assembly rewind. The recorder samples the emulator speaker output at 22,050 Hz.

The host boots and logs in the machines, then presses Space on 24 alone. The bandleader waits for all nine virtual circuits and serves four clock exchanges per peer. The musicians estimate their local deadline from the quickest round trip and start the primed DMA rings on their own. No per-channel time offsets or time stretching are applied by the recorder, stereo mixer or browser. All boards share one emulator clock. Results measure this local setup, with no claim about physical ARCNET token rotation or drift between independent machines.

## Rebuild locally

Keep the ROM, disks, development tools, source music, generated banks and recordings private. Use an empty working copy for a new take. The recorder reuses capture filenames. Start in the ensemble directory with the local sibling icon-emu checkout, its compiled icon-cli and icon-ci, Rust, FFmpeg, a C compiler, Python and the listed offline packages. The demo renderer uses macOS Menlo and Arial Bold. Set STEM_ZIP to the original Suno ZIP. Use the [private development setup](../README.md) to boot a disposable SDK disk and log in with icon-ci. Set SOCKET to its socket and BASE to a clean unmounted boot image with no /pipe directory.

```sh
umask 077
uv run --offline --with numpy --with scipy python ten/pack.py "$STEM_ZIP"
uv run --offline --with numpy --with scipy --with mido python ten/score.py "$STEM_ZIP"
python3 ten/build.py "$SOCKET"
python3 ten/install.py "$BASE" build/ten/live.img
cargo build --release --locked --offline --bin ten
mkdir -p build/ten/take
(cd build/ten/take && ../../../target/release/ten "$ROM" ../live.img)
uv run --offline --with numpy --with scipy --with pillow python ten/render.py
python3 ten/test_mixer.py
```

Export QNX_USER and QNX_PASS privately before the recorder step. The optional final test needs Playwright and Chrome. The installer reads back 65 files and checks filesystem consistency. Capture verification reads ten guest receipts, checks the expected attack counts and compares active five-second windows of the raw recordings to their individual compiled references. Those references never enter the playback mix. The stereo mix restores relative levels, lightly pans the parts and uses a common peak adjustment. The mixer embeds the muted display video and ten independent compressed recordings so it can work offline.

## Recorded take

All ten guests finished 3,304 blocks, with 7,965 MIDI note starts. The [guest receipts](../build/ten/take/build/capture/receipt.txt) include polling gaps over one QNX tick. These occurred on all ten machines. The DMA buffers remained ahead of the playback position and no guest reported an underrun or score fault. The [ARCNET handshake](../build/ten/take/build/capture/handshake.log) contains 108 application messages. The DAC enable spread was 234 µs with approximately 14 µs observation intervals around launch. This measures start timing only.

The [mix report](../build/ten/take/build/capture/mix.json) records gain, pan, sample sources and five-second reference matches. Run `uv run --offline --with numpy python ten/verify_audio.py` from the ensemble directory to recheck the 1080p output, decoded peak, FLAC channels and sample-for-sample stereo reconstruction.
