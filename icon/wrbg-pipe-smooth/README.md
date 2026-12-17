# The Pipe Says Who? · Smoother choruses · ICON/QNX

A standalone Wasi River Bluegrass chiptune player for the original 1 MiB
ICON, running QNX 2.05b and SSW 4.10.05. The panel follows the complete
2:45 recording timeline with a beaver on banjo, Postbot at the alarm panel,
animated valve and packets, a queue meter and timed lyric excerpts. The
SCADA panel is a fictional performance display.

## Play

Use `dist/WRBG-The-Pipe-Says-Who-Smooth-ICON-QNX.img` as the fileserver disk in
ICON Emulator with the ICON1 Rel 2.11 ROM. Start an original ICON
workstation with 1 MiB RAM and log in as `root` / `superuser` on this
disk. From a normal text console, run:

```sh
sh /pipe/run
```

Playback starts automatically. Move the trackball horizontally to select a
transport button and press ACTION. The keyboard also works.

| Key | Action |
| --- | --- |
| Space or P | Pause, resume or replay after the end |
| R | Start over |
| B | Toggle mute |
| Left bracket / right bracket | Previous or next lyric cue |
| Q | Quit and restore the text console |

Mute advances the timestamp. Pausing, muting or seeking during the spoken
alarm cancels the current utterance. Restart or seek back before the alarm
to hear it again. The duration counter follows the arrangement's source time.

## Music and speech sources

This edition starts from the chorus bass arrangement. It ties short gaps
between repeated lead pitches, sustains some phrase tails, and folds a few
isolated octave jumps toward the local melody. Three of the deepest bass
fills rise an octave while retaining their pitch class and timing. The
first title hook, agreed vocal pitches already matched by the bass edition,
and the score outside the choruses are preserved. See the generated
smoothing report for the exact edits and original values.

The renderer and music run in separate QNX processes. A third process sends
LPC to Speech Administrator so its blocking transfers cannot stall the score
clock. The renderer uses the console's reserved video page and saves its
prior contents to an owned segment. The score uses the original ICON's
one-bit monophonic speaker. The spoken alarm uses native TMS5220 LPC frames
generated from the bundled icon-elks/Flite speech assets. Their licenses
and attribution are under `vendor/icon-elks/`.

## Build

Run from this folder, with Python, `mido` 1.3.3 and a host C compiler.

```sh
python3 -m pip install -r requirements.txt
python3 smooth_score.py
python3 voice.py
python3 build_native.py --icon-ci /path/to/icon-ci --socket /tmp/wrbg-pipe-smooth.sock
python3 make_disk.py --icon-cli /path/to/icon-cli \
  --base '/path/to/Solo ICON working.bin' \
  --output dist/WRBG-The-Pipe-Says-Who-Smooth-ICON-QNX.img
```

`build_native.py` expects a logged-in fileserver on an **isolated development
copy** with the Quantum C toolchain installed. The sibling River Keepers
`qnx-demo/README.md` documents [recovery and setup of the toolchain](https://archive.org/details/qnx_2.21_86box).
The script replaces that server's scratch floppy and builds inside QNX in
`/tmp`. It copies `/tmp/pipe` back to the host for packaging. The
playback image is prepared independently from the base OS disk. The original
disk, ROM, compiler and source recording are separate prerequisites.

## Verification and capture

`verify_controls.py` drives the trackball and keyboard on a separately
booted, logged-in workstation. It checks the guest's control and cleanup
receipts. The existing icon-emu `qnx_record` tool uses `qnx/demo.json`
to record a fresh workstation boot, complete playback, and clean exit.
Video and audio are captured from the actual emulator display, speaker and
speech chip. There is no host soundtrack. See `build/verification.json`
for measured peaks, guest telemetry and delivery hashes. The comparison
directory pairs the chorus-bass and smoother recordings from the actual
emulator. Independent listening acceptance and physical ICON testing remain open.

To reproduce the comparison, run compare_captures.py with the sibling
chorus-bass and first release workspaces present. It uses the prior source
vocal measurements and requires NumPy, SciPy and FFmpeg.
