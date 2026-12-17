# The Pipe Says Who? · ICON/QNX

A standalone Wasi River Bluegrass chiptune player for the original 1 MiB
ICON, running QNX 2.05b and SSW 4.10.05. The panel follows the complete
2:45 recording timeline with a beaver on banjo, Postbot at the alarm panel,
animated valve and packets, a queue meter and timed lyric excerpts. The
SCADA panel is a fictional performance display.

## Play

Use `dist/WRBG-The-Pipe-Says-Who-ICON-QNX.img` as the fileserver disk in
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

The catalogue entry for **The Pipe Says Who (SCADA Chiptune)** has recording
ID `49994749-b70b-4972-8c36-e62ab2c917e1`. The archive MP3 SHA-256 was
matched to the prepared BOB MIDI manifest. See `assets/source.json` for the
MIDI and source recording hashes and the repository revision. The MIDI was
inferred using Basic Pitch from the source recording. Its six channels are
pitch bands, and their program numbers do not identify original instruments.
The archived R02 cue sheet and timing notes retain their ASR/editorial
provenance. The original catalogue lyrics are in `assets/lyrics-source.txt`.

`score.py` reads the prepared MIDI and picks one active pitch per 50 ms
QNX tick. It scores candidate pitches by source velocity, duration, register
and continuity and discounts some octave duplicates. The pitch bend and
simultaneous parts are omitted. `build/score-review.tsv` exposes each
selected pitch and its time for editing or review. The 5.25 s window at the
source's spoken alarm uses the TMS5220 for Postbot's reading of the original
line. The one-bit speaker stays quiet throughout that window and until the
speech service has cleared. Lyric excerpts are displayed across the full
timeline. The guest performs the instrumental transcription and the one
spoken line. The MP3, accompaniment stems and original vocal audio are
absent from the disk.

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
python3 score.py
python3 voice.py
python3 build_native.py --icon-ci /path/to/icon-ci --socket /tmp/wrbg-pipe.sock
python3 make_disk.py --icon-cli /path/to/icon-cli \\
  --base '/path/to/Solo ICON working.bin' \\
  --output dist/WRBG-The-Pipe-Says-Who-ICON-QNX.img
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
for measured peaks, guest telemetry and delivery hashes. The MIDI reduction,
caption alignment and speech intelligibility have no independent listening
acceptance. Physical ICON hardware remains untested.
