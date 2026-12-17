# Quantize Something Blue • Synth, Keyboard and Bass

Run `sh /qsb/run` on the ICON2 Video workstation at node 24 with the private 1 MiB QNX fileserver disk. Space pauses, B mutes, brackets seek, R restarts and Q exits.

The only musical inputs are the supplied Suno Synth, Keyboard and Bass MIDI and MP3 pairs. Each MIDI supplies candidate notes and its own MP3 spectrum resolves overlaps. Timing uses the previously measured film offsets of 327 ms for MIDI and 47 ms for audio. Synth carries the lead. Keyboard answers in gaps of at least 200 ms. Bass plays shorter notes with a release between attacks. The native three-oscillator player has no percussion lane. The film contains 57 still shots from the approved Chiptune Cut.

## Rebuild

Place wrbg-qsb-trio under icon/ beside wrbg-qsb. Use Python with mido, NumPy and Pillow, FFmpeg, and the icon-emu release tools. Run `python arrange.py` to regenerate the score. The included guest executable can be rebuilt using `python build_native.py --socket SOCKET` on an isolated logged-in Quantum C fileserver. Run `python install.py` to create a fresh build/QSB-Trio.img using the first QSB edition as the filesystem and picture source.

Build the recorder using `cargo build --release --manifest-path recorder/Cargo.toml --bin capture --target-dir build/host`. Run `build/host/release/capture FILESERVER_ROM build/QSB-Trio.img` and then `python verify.py MASTER.mp4` with QSB-Chiptune-Cut.mp4. The film soundtrack is used for verification only. The MP4 contains the recorded emulator output at 3× gain.
