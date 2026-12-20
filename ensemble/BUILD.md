# Rebuilding The Pipe Says Who?

The [5-Bit edition](five/README.md) combines a separate title run with a recorded [band performance](groove/README.md). Each of the 32 machines draws one cell. The recorder assembles the screens, mixes the ten channels and shortens startup. Only the diagnostic cut adds an editorial panel. The [screen map](lab/README.md) explains which machine drives each position.

## Prerequisites

Use a **fresh checkout** with `icon-chiptunes` and [Dan’s icon-emu](https://github.com/danifunker/icon-emu/tree/ad760e3745108466fcd60542456c95bbdeeffa80) side by side. Run the commands from `icon-chiptunes/ensemble` in Bash. The recorder imports the sibling emulator core directly. No emulator patch is required.

- Tested on macOS with Rust, Clang, uv, Python, FFmpeg with libx264, ffprobe, Menlo and Chrome. Set `BROWSER_PY` to an absolute path to a Python interpreter with Playwright installed. Avoid optimized Python mode because checks use assertions.
- Provide the combined Release 2.11 ROM as `ROM`, QNX 2.05b / SSW 4.10.05 with Quantum C as `DEV_SOURCE` and an unmounted bootable image without /pipe as `BASE`. Use absolute paths. Supply `QNX_USER` and `QNX_PASS` privately for the recorder. Use a disposable compiler copy and a different disk for each run.
- Set `STEM_ZIP` to the original ten WAV/MIDI pairs and `R02` to the approved production directory with timeline.json and release-receipt.json. The packer and cue compiler check the exact inputs. The final stage uses the chapter timings and MIDI attacks. It needs no original film frames.
- The source checkout excludes private media, disks, SDKs and captures. Allow several GiB for each new take. Capture and export reuse filenames. Never run them over a take you intend to keep.

## Prepare the band

Build the emulator tools and populate the offline Python cache once. Start the compiler guest using the [quartet instructions](README.md#rebuild-the-guest) through the login step only, retaining its process and socket. Use the sibling checkout above for the tools.

```sh
set -eu
umask 077
(cd ../../icon-emu && cargo build --release --locked --bin icon-cli --bin icon-ci)
cargo build --release --locked --bin wall
uv run --with numpy --with scipy --with pillow python -c 'import numpy, scipy, PIL'
uv run --with numpy --with scipy --with mido python -c 'import mido'
# After starting the compiler guest
export SOCKET="$dir/ci" BASE ROM BROWSER_PY
uv run --offline --with numpy --with scipy python ten/pack.py "$STEM_ZIP"
uv run --offline --with numpy --with scipy --with mido python ten/score.py "$STEM_ZIP"
python3 ten/build.py "$SOCKET"
python3 native/cues.py "$R02"
mkdir -p build/lab build/groove/stage
cp build/opera/{cues.h,chapters.json} build/lab/
cp build/lab/chapters.json build/groove/
python3 groove/score.py
cc -O2 -std=gnu89 -Wno-return-type -Wno-deprecated-non-prototype -Ibuild/groove -Igroove -I../icon/wrbg-pipe-release/qnx native/check.c -o build/groove/compare
python3 native/build.py "$SOCKET" --groove
python3 native/install.py "$BASE" build/groove/live.img --groove
```

The short route copies two generated cue files through the lab directory. It skips rendering earlier editions. The optional before/after measurements in the [performance notes](groove/README.md) require those earlier captures.

## Record and inspect

```sh
(cd build/groove/stage && PIPE_LAB=1 PIPE_GRID=1 PIPE_METERS=1 ../../../target/release/wall "$ROM" ../live.img)
sh groove/proof.sh
```

Inspect commands.png and lex.png under build/groove before exporting. The public command crop assumes the recorded console layout. Keep private rows, login fields and raw logs out of shared files. A successful band export checks the guest receipts, stage pixels, stereo alignment and browser transport.

```sh
sh groove/export.sh
mkdir -p build/five/stage
cp build/groove/{display.h,hw.a} build/five/
bash five/build.sh wall
kill "$server"
wait "$server" || true
(cd build/five/stage && PIPE_TITLE=1 PIPE_LAB=1 PIPE_GRID=1 PIPE_METERS=1 ../../../target/release/wall "$ROM" ../wall.img)
sh five/export.sh
uv run --offline --with numpy python five/verify.py
```

The final export writes Five-Bit.mp4, Five-Bit.html, Five-Bit-Syslog.mp4 and syslog.txt under build/five. Open the HTML in Chrome. Select **5-Bit title** to skip the silent opening. The browser changes playback levels and zoom on the recorded take. It does not rerun the network.

## Interpreting results

The title recorder samples every guest at 20 Hz. The checker selects a common sample phase and compares 60 pictures per machine against the C renderer. The film check separately decodes both videos, compares the encoded tiles, checks the mix against the earlier take and confirms identical decoded audio in both cuts. The [recorded results](five/verification.json) apply to the retained local files. Encoder versions and future guest runs can change the hashes.

The title starts with a shared Return key. The song uses QNX virtual circuits, a guest rendezvous and local DAC deadlines. Measurements describe one emulated network on a common host clock. They do not establish timing on physical ARCNET, independent oscillator drift or listening approval.

## Failure checks

The recorders check the last nonblank row in each workstation’s mode 0 display for the expected SSW 4.10.05 prompt, space and cursor. They wait up to 60 emulated seconds for every station before sending input. Unsupported fonts or prompts stop the run. Confirm the profile on a disposable guest before changing [the prompt checks](src/prompts.rs). Never fall back to a fixed delay. The following test delays one username while another workstation waits for a password. It uses a dummy username and sends no passwords.

```sh
TEST_IMG="$BASE" cargo test --release --offline --locked --bin wall delayed_station -- --ignored
```

The title build uses fresh guest source, object and executable names on each invocation. It requires assembly and link confirmations before creating the disk. To test the failure path in a disposable checkout, build once successfully, introduce a syntax error in a copy of the title source and run the build again against the same guest with a different output name. Expect a nonzero exit and no second image.
