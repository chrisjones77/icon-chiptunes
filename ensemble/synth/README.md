# The Pipe Says Who? · Oscillator edition

This is a separate 5-Bit ICON Video Wall performance. All ten musicians synthesize audio on the emulated ICON2s from MIDI events. The lead and backing parts are wordless pitched instruments. Neither MIDI track supplies phonemes. The backing trio still shares one part. Use **Voices**, **Lead**, **Trio** and **Rhythm** in the offline mixer to hear the arrangements separately.

## Sound path

1. [score.py](score.py) reads the ten archived MIDI files and preserves note starts, repeats, velocities and octaves using the tempo map. A common 200 ms lead-in keeps the chapter timing. Drum gates use a fixed 175 ms. The shortest pitched notes use 100 samples. An event is an eight-byte tuple of 50 ms tick, sample offset, length, MIDI key and velocity.
2. Each workstation loads one padded 24 KiB event stream. [engine.h](engine.h) builds one-cycle oscillator tables from integer parabolic arcs and role-specific harmonic weights. Upper registers omit high partials. A fixed-seed shift register supplies the percussion texture. Notes maintain phase, velocity, decay and release independently. Pitch falls on drum attacks and the two voice parts have gentle vibrato.
3. [phase.a](phase.a) advances a wrapping 16-bit phase accumulator and mixes each voice into a 320-sample block at 6,400 Hz using signed multiplication. The existing QNX player primes 28 blocks, then generates successive blocks as the DAC advances. The ten stations publish meter readings to the plant over ARCNET. The [original synchronization design](../lab/README.md) is unchanged.
4. [ref.c](ref.c) runs the envelope code with a portable oscillator loop to bound intermediate sums, derive animation cues and check the capture. Its generated PCM never goes on the guest disk or into the soundtrack. The mixer and movies use only the ten newly captured DAC outputs. Their title music reprises an instrumental passage from this take. Browser playback replays those captures. Live synthesis runs in QNX.

## Rebuild

Use the sibling emulator checkout, private guest environment, compiler socket, ROM and fresh disk described in the [build guide](../BUILD.md). Skip the stem archive, original ten-player music banks, film timeline and earlier band capture. All score inputs are the repository MIDI files and [chapter metadata](chapters.json). The optional movie export reuses the separately recorded native title images and timing under build/five. Keep a fresh output directory and do not enable Python optimization.

Run from ensemble with a logged-in Quantum C guest. Install NumPy, Mido, SciPy and Pillow in the uv cache first. The offline mixer test needs Chrome and Playwright.

```sh
set -eu
umask 077
cargo build --release --locked --offline --bin wall
mkdir -p build/synth/stage
python3 ten/build.py --synth-headers
uv run --offline --with numpy --with mido python synth/score.py
cc -O2 -std=gnu89 -Wno-return-type -Wno-deprecated-non-prototype -Ibuild/synth -Igroove -I../icon/wrbg-pipe-release/qnx native/check.c -o build/synth/compare
python3 native/build.py "$SOCKET" --synth
python3 native/install.py "$BASE" build/synth/live.img --synth
(cd build/synth/stage && PIPE_LAB=1 PIPE_GRID=1 PIPE_METERS=1 ../../../target/release/wall "$ROM" ../live.img)
uv run --offline --with numpy --with scipy --with pillow python train/proof.py --lab --groove --synth
```

Review commands.png and lex.png in build/synth before exporting. For audio only, run the first verification command in synth/export.sh with the indicated flags. For the complete show run `sh synth/export.sh`. The two editions have separate capture and mix directories. The native score and oscillator arithmetic are deterministic. Measured start times and recorded output may vary between emulator runs.

## Recorded run

All 9,464 attacks completed on ten guests. Each completed 3,304 blocks with zero reported errors. Polling sometimes spanned multiple QNX ticks, but the player never caught up to the end of its rendered buffer. All 16 timed guests enabled playback within 321 microseconds of each other on the shared emulator clock. The ten captures were compared with the reference renderer over 213 active five-second windows. The weakest normalized correlation was 0.865. This is a technical check of the emulator run, separate from listening approval and physical-hardware timing.

For the song without the wall opening, run `sh synth/listen.sh` after the band export. The [24-second excerpt](../build/synth/Chorus.mp3), [complete audio](../build/synth/Pipe-Synth.m4a), [movie](../build/synth/Five-Bit.mp4), [mixer](../build/synth/Five-Bit.html), [diagnostic cut](../build/synth/Five-Bit-Syslog.mp4) and [per-channel results](../build/synth/synthesis.json) are private build products.
