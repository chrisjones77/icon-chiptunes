# The Pipe Says Who? · ICON2 DAC duet

Native Quantum C player for QNX 2.05b, ICON Series SSW 4.10.05. Mount the supplied private disk as a 1 MiB LEXICON fileserver on node 1. Power on an **ICON2 with the Video card**, node 24, on the same network. Use the emulator's built-in ICON2 ROM. Log in on the ICON2 as root / superuser and run:

    sh /pipe/run

Space pauses or resumes, B mutes, R restarts, brackets step between cues and Q exits. The trackball selects a transport button. The lead is the reviewed ChipTune Hero lead-first MIDI. A second voice plays selected notes from the two lowest bands of the original WRBG MIDI transcription. Selection keeps a sounding note through overlaps and leaves at least five semitones below the lead whenever both sound. The lead uses a bright harmonic wavetable and the bass a quieter, rounder one. Short ramps at note edges limit clicks.

## Chorus comparison

The three WAVs in dist/choruses each play the previous ICON2 speaker chorus, a half-second pause, then the DAC duet. They use the recorded emulator outputs aligned to the spoken alarm and matched for chorus RMS. The prior speaker edition includes its smoother chorus edits and gap fills. This edition restores the exact lead-first MIDI and carries the bass independently.

## Display and audio

The renderer allocates its own 38,432-byte segment for a 320 × 240, four-bit packed framebuffer and 16 palette entries. It switches F708 to the segment and F700 to mode 5, and restores the prior console base and mode on exit. The emulator doubles the horizontal pixels to its 640 × 240 scanout. The capture doubles the lines for 4:3 presentation.

The guest mixes both voices at 8 kHz into a mirrored DMA buffer. The read position of DMA channel 0 clocks the score. At the alarm cue the same buffer carries Postbot's sampled voice. The mono DAC at F7E8 plays the entire performance. Run from a text console with the sound device free.

## Rebuild and capture

Place this directory under the emulator repository's icon directory. Use a logged-in Quantum C development fileserver on its own socket and a separate unmounted base OS image for packaging. These commands assume the emulator CLI is already built.

    python3 -m pip install -r requirements.txt
    python3 arrange.py
    cargo run --release --manifest-path recorder/Cargo.toml --bin alarm
    python3 build_native.py --socket /tmp/pipe-dac-build.sock
    python3 make_disk.py --base "$BASE" --output build/play.img
    cargo run --release --manifest-path recorder/Cargo.toml --bin capture -- "$FILESERVER_ROM" build/play.img
    ffmpeg -i build/picture.mp4 -f f32le -ar 22050 -ac 1 -i build/speaker.f32 -map 0:v -map 1:a -c:v copy -af volume=4 -c:a aac -b:a 96k -movflags +faststart -shortest demo.mp4

The recorder boots the fileserver, logs into the ICON2, captures its framebuffer and audio, and checks full playback, console restoration and a second run with interactive controls. The image passed to the recorder stays on the host. Guest receipts live on the recorder's in-memory copy. Source and attribution for the score are under assets. The alarm originated with the icon-elks/Flite assets in the smoother edition. Their notices are under licenses.

Run compare.py with NumPy and SciPy installed and the prior wrbg-pipe-icon2 capture in its sibling directory to regenerate the auditions. The separate source archive includes build/duet.mid with independently editable lead and bass tracks, and both native parts.
