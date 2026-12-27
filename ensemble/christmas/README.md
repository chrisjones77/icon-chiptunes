# Leave the Light On · Christmas Wall

Twelve ICON2 workstations take turns playing one Christmas party recording. The song lasts 150 seconds. Every 12.5 seconds the next workstation takes over the sound while all twelve keep drawing. The thirteenth machine, a LEXICON, supplies QNX 2 network boot and files. It has no tile or audio part.

The reference is the corrected **2:40 syslog cut**. A separate, accelerated 10-second startup capture shows network boot, login prompts, authenticated shells and launch commands. Credential entry is omitted. The next 150 seconds come from one continuous emulator run. The edit alternates between the party cabinet, the unobstructed grid and a diagnostic view at each handoff.

| Screen row, left to right | ARCNET nodes | What to watch |
| --- | --- | --- |
| 1–4 | 24, 16, 17, 18 | Four parts of a marquee, with some lyrics shortened to fit |
| 5–8 | 19, 20, 21, 22 | Plant stories, band portraits and animated breaks |
| 9–12 | 23, 25, 26, 27 | Players, level strips and scopes |

Screen numbers start at one. The player argument and bank suffix start at zero. Node 24 runs `/suno/play /suno/r0 0` and node 27 runs `/suno/play /suno/r11 11`. Audio passes in screen order. The scope artwork retains instrument labels from the party film. Those labels do not identify the DAC currently playing.

## Where the work happens

* [design.py](design.py) assigns art and cues. The corrected middle row uses different illustrations in place of overlapping crops of Ray, the trio and the band. [bank.py](bank.py) packs each station's own audio, levels, cues and 16-colour pages. This production uses sampled audio throughout.
* [play.c](play.c) and [hw.a](hw.a) run inside each guest. The player decompresses LZ4 pages, expands 160 × 120 logical pixels to 320 × 240 and flips mode 5 display headers. Art cues advance at up to 5 Hz. The lower meter follows precomputed levels. Pages carry their own 12-bit palettes.
* [sync.h](sync.h) registers SUNOBAND on node 24. The host presses space once. Each follower measures four QNX request/reply round trips over ARCNET and uses the fastest to estimate its clock offset. The leader issues a future start. Each machine follows its own 6,400 Hz sample counter, even while silent. No music streams over ARCNET during the handoffs.
* Each bank carries 80,640 signed 16-bit samples in three chunks. The nominal part is 80,000 samples with 320 extra on each side. Adjacent linear ramps overlap for 640 samples (100 ms). The guest feeds a DMA ring in 320-sample blocks. [test_bank.py](test_bank.py) verifies that the eleven overlaps sum to unity within integer rounding.
* The [recorder](../src/bin/christmas.rs) uses Dan's existing icon-emu core. It samples all twelve framebuffers at 10 Hz and captures twelve audio streams at 22,050 Hz. [audio.py](audio.py) sums them at one gain with a common count-in trim. The source recording is used for comparison only at this stage. There is no per-machine timing correction.
* [fixture.py](fixture.py) adds the cabinet surround. [film.py](film.py) draws the explanatory graphics on the host. The probe animation illustrates the protocol. The start graph uses measured DAC enable times and the waveforms use the captured channels. The 10-second opening takes alternate frames of the original 20-second montage. The song retains all 1,500 capture frames.

## Run privately

Use a sibling [icon-emu checkout](https://github.com/danifunker/icon-emu/tree/ad760e3745108466fcd60542456c95bbdeeffa80) and the [ensemble build guide](../BUILD.md). The tested environment was macOS with Python 3.14, NumPy 2.5.5, Pillow 13, SciPy 1.18.1, opencv-python-headless 5.1.0.95, FFmpeg, LZ4 and the system Menlo and DIN fonts. Set LZ4_LIB for a library outside the Apple Silicon Homebrew location. Keep Python assertions enabled.

From the repository root, these checks need no guest media. The Rust build requires the sibling emulator source.

```sh
cd ensemble
cargo build --release --locked --bin christmas
python3 christmas/test_bank.py
umask 077
mkdir -p build
work=$(mktemp -d "$PWD/build/christmas.XXXXXX")
cd "$work"
src=../../christmas
```

Keep every input and output in private storage. This repository excludes the recording, lyric cues, private production modules and art, compiled banks, fonts from the host OS, ROM, SDK, QNX media, logins and movies. A source checkout alone cannot recreate the performance.

1. Supply the twelve preserved banks p0 through p11 in the work directory, or regenerate them with `python3 "$src/design.py"`. Regeneration needs the trusted party modules and art under WALL_PARTY (performance-v2, encore and regalia), WALL_STORY pointing to the Living Wall directory containing story.py, the private titles.txt (seconds, space, four pipe-separated fields) and tiles.rgb (1,800 × 12 × 120 × 160 × 3 unsigned RGB bytes). Set WALL_AUDIO to the Christmas Wall v2 recording before packing or running the audio checks. Use absolute paths and export all variables.
2. Supply an existing private show.img corresponding to these banks or compile a fresh one. For compilation, start a disposable [compiler guest](../README.md#rebuild-the-guest) through login, export SOCKET for that guest and BASE for a clean boot image, then run `python3 "$src/stage.py"`. It uses the existing suno2icon deployer to compile with Quantum C, verify all thirteen files and set execute permissions. Use a dedicated compiler guest because staging replaces its scratch floppy.
3. Export ROM as an absolute path and supply QNX_USER and QNX_PASS privately. Use a fresh work directory per capture. Allow several GiB for raw frames. For syslog rendering, WALL_PARTY must provide regalia/display.png and encore/hall.png, even when using preserved banks.

```sh
set -eu
bash "$src/capture.sh"
python3 "$src/prove.py" take . > proof.log
python3 "$src/audio.py" take > audio.log
python3 "$src/export.py" take
python3 "$src/scenes.py"
python3 "$src/film.py"
python3 "$src/check.py"
```

The two performance-only files in render/ are Leave-the-Light-On-ICON2-Grid.mp4 and Leave-the-Light-On-ICON2-Cabinet.mp4. Christmas-Wall-Syslog.mp4 includes the silent opening. Inspect sheet.jpg, scenes.jpg, handoffs.jpg and the full-size launch and relay frames. Keep boot/, take/, show.img, the bank set, startup.log and the source assets together for re-edits. The startup recorder and performance recorder boot independently.

## Reading the evidence

To verify the compiled program and station banks, extract /suno/play from show.img to a private file named play alongside p0 through p11. Run `shasum -a 256 -c "$src/REFERENCE.sha256"` there. All thirteen files matched the preserved performance inputs in the verification build.

The corrected reference movie has SHA-256 `105803f41290ad29a5ab7075b7bc0f7a01859bf32d23e040bebe2ac3f336376a`. Its measured start spread was 332 µs. The new verification run measured 223 µs. The fileserver image, guest timing and encoder can affect results. Use each run's own take/audit.json and render/check.json.

* **Guest receipts** require 3,000 ticks, 44 leader probes, four per follower, zero misses and zero errors. The verifier checks disk readback and a start spread below 2 ms.
* **Pictures** are independently decoded from the banks. Compare the top 118 logical rows at four bits per channel, excluding the live meter. Both runs matched 1,499 of 1,499 comparable samples per screen at a one-frame lag. This is a measurement only. No shift is applied. The scene check compares six pairs of middle screens across all 1,500 frames. Similar crops still need visual inspection.
* **Audio** is checked in five-second windows against the resampled source. The fresh run's lowest normalized correlation was 0.9482. The encoded song correlated at 0.99984 with the guest mix. check.py also compares all 1,500 encoded wall regions with their expected views, including the meter. These are emulator and signal checks. Listening and physical hardware remain separate assessments.
