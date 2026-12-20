# Quantize Something Blue · The porch across 32 screens

The Chiptune Instrumental Remix becomes an 8 × 4 panorama. The five bits select a **screen position**. Each of 31 ICON2 Video workstations uses 16 colours and the LEXICON draws the bottom right tile in four colours. The nine instrumentalists are all ICON2s. No ICON1 or speech hardware is involved.

The 57 cuts follow the original chiptune storyboard, rounded to the nearest 200 ms. The 26 motifs are interpreted in code. The opening porch quartet, rain, blue pickup and train lead into oversized instruments, a clock and a tape deck. The four porch models become four copies of the farmhouse. The blue thread becomes a moving line across the wall. The last shot leaves the instruments packed away under the porch lights. Every frame comes from the guest displays. No source film frames are loaded.

## Playback

Open **QSB-5-Bit.mp4** for the stereo performance. Open **QSB-Mixer.html** locally in desktop Chrome, let it decode the nine recordings, then click Play. Use the shot menu to jump, S to solo, M to mute, and Original to reset. Click a tile to enlarge it and click again to return. The film follows the original performance while the faders remix the recordings.

## Signal path

- The score compiler reads only MIDI. Its Vocals lane carries an instrumental chip melody. The score keeps the earlier QSB edition's measured 327 ms MIDI lead-in. Events carry a sample offset within each 50 ms tick. Drums have a 175 ms gate. The pitch table folds frequencies at the top of the DAC range down by octaves. Velocity scaling bounds the intermediate sum on each machine.
- Node 24 runs the chip lead and conducts nodes 16 through 23 in order of woodwinds, synth, keyboard, FX, bass, drums, percussion and guitar. The QNX name QSBBAND coordinates four round trips per peer against a silent 6,400 Hz DMA clock. Each player runs the [oscillator engine](../synth/engine.h) and [phase mixer](../synth/phase.a) locally.
- Each of the eight peers waits for two or three display clients on its own QNX name. The last client is the LEXICON. Each peer replies to its waiting clients as its DAC starts. All 31 ICON2s flip pages on their DMA clocks. The 22 display-only workstations use silent rings. The LEXICON uses local QNX ticks after release. The show has one network start and no continuous clock correction. Per-part dynamics come from the score's predicted 200 ms RMS envelopes, precomputed by the portable oscillator model. Its PCM is used only for verification.
- [The scene code](stage.h) describes the panorama with rectangles and music cues. [The list compiler](lists.py) runs that code at build time, compares each tile against the last use of the same page, and merges matching runs into six-byte drawing commands. On the ICON2, [the native blitter](blit.a) fills only the changed regions in the hidden page. The LEXICON updates its offscreen buffer with two-plane fills. There is no host rendering during playback.
- [The recorder](../src/bin/blue.rs) boots the network, enters the commands and samples the centres of the guest's 4 × 4 dots. The exporter scales those dots with nearest neighbour, draws narrow monitor dividers and repeats the last complete picture for 200 ms as the LEXICON returns to its console. All nine guest recordings share one trim point. Stereo gain and pan are fixed. The HTML embeds the silent film and nine mono FLACs.

## Rebuild

Run from `ensemble` with the private environment in [BUILD.md](../BUILD.md). Use an unmounted clean disk without /blue for BASE and a separate logged-in Quantum C compiler guest for SOCKET. Set ROM, QNX_USER and QNX_PASS privately. The default score inputs are the nine .mid files already in [the earlier project](../../icon/wrbg-qsb-suno/assets/) and [the 57-shot edit map](shots.json). No audio stems or film are needed. To use external inputs, pass a directory of named MIDI files or a Suno ZIP as the first argument to score.py and optionally the original storyboard HTML as the second. Use a fresh build/qsb directory. Disks, recordings, credentials and the source archive stay outside Git.

```sh
set -eu
umask 077
export tools="$PWD/../../icon-emu/target/release"
export SOCKET BASE QNX_USER QNX_PASS
python3 ten/build.py --synth-headers
uv run --offline --with mido --with numpy python qsb/score.py
bash qsb/build.sh
cargo build --offline --release --locked --bin blue
(cd build/qsb && ../../target/release/blue "$ROM" live.img >take.log 2>&1)
uv run --offline --with scipy --with numpy python qsb/check.py
uv run --offline --with numpy python qsb/pictures.py
uv run --offline --with numpy --with pillow python qsb/export.py
uv run --offline --with numpy --with playwright python qsb/test.py
```

FFmpeg, FFprobe and Chrome must be installed. The 220-second capture includes private shell transitions. Only share the trimmed MP4 and mixer after verification.

## Capture check

The recorder retries a missed cue at 1.8 seconds. All nine DACs must start within 3.3 seconds to leave 100 ms for waveform comparison after the concert. The picture audit requires at least 98% exact matches overall and at least 90% of each screen’s samples within one flip of the design. These are production checks for this edit.

The 2026-12-20 run returned 32 clean QNX receipts, 1,083 frames per guest and 18,122 attacks. The earliest and latest observed audio starts were 910,589 and 910,859 microseconds from the recorder cue. Across 304 active windows the lowest waveform correlation within 1 ms of the common DAC epoch was 0.9149. This is a signal check, not listening approval.

Of 34,656 raw tile samples, 34,351 matched the expected picture exactly. All differences were on tile 6 (drums, 24 samples) and tile 31 (LEXICON, 281 samples). The server ran about one frame ahead late in the piece. The movie keeps the shared capture clock, including occasional partial refreshes, and holds the previous full grid on the final frame. The portable design renderer is an audit reference only.

If you compressed the local raw capture, restore it before re-exporting. Run `gzip -dk build/qsb/wall.rgb.gz` once before repeating the picture audit or export if wall.rgb is absent.

## Behind the scenes

**QSB-Syslog.mp4** adds a 12-second silent cold-start montage before the original 216.6-second performance. The intro is a separate emulator run. It shows the loading screens, pre-authentication login prompts and isolated last rows containing the commands typed at the shells. The order and holds are editorial. The startup take stops before Return. The original concert take ran those commands and supplied the guest receipts.

The lower third is a reconstructed monitor. Packet totals are whole-LAN samples from the original take. The DAC bars use 200 ms RMS windows before stereo mixing. NOTE shows the last attack in the window, with D and the key number for percussion. The map shows scheduled rectangle counts by physical screen, including the server. Timing differences in actual page flips remain visible above it. The last panel summarizes the post-run checks. QSB-Syslog.txt contains the event list and the 32 QNX result lines.

Keep the verified QSB build, guest recordings, receipts and MP4 in place. Use the same private ROM and login environment as above. The recorder requires a fresh startup directory under build/qsb. It leaves the concert files alone.

```sh
cargo build --release --locked --offline --bin blue
(cd build/qsb && QSB_STARTUP=1 ../../target/release/blue "$ROM" live.img >startup.log 2>&1)
uv run --offline --with numpy --with pillow python qsb/syslog_cut.py
uv run --offline --with numpy --with pillow python qsb/check_syslog.py
```

Inspect the startup strips before sharing. The media test compares the AAC packet hash and timestamps, all 1,083 concert frames and representative startup frames against their sources.


## Phone editions

After exporting the concert and syslog, run `uv run --offline --with numpy --with pillow python qsb/mobile.py` on macOS with Menlo installed. **QSB-Phone.mp4** stacks the meters, tile activity and recent events beneath the panorama at 720 × 1280. **QSB-Wide.mp4** keeps the 960 × 540 landscape layout. Both include the 12-second silent startup in the audio track. The playback server and its temporary access links are separate from the production.
