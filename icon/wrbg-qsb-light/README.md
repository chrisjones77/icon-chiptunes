# Quantize Something Blue • Light arrangement

Boot the QNX image with a 1 MiB fileserver and ICON2 Video workstation at node 24. Run `sh /qsb/run`. Space toggles play, B mutes, R restarts, brackets seek and Q exits.

The assets folder contains the full Suno edition's three pitch lanes, drum kit and Suno drum MIDI. The light arrangement drops single-tick lead ornaments, joins repeated pitches around short interruptions, shortens the bass and gives harmony only longer lead rests. Kick and snare samples play at 42% of the previous amplitude, with at least 300 ms between hits. Recording gain is 3×. The comparison matches excerpt levels and plays the full Suno mix followed by the light mix at 0:39 and 2:49.

Place under icon/wrbg-qsb-light beside wrbg-qsb and wrbg-qsb-suno. Python needs NumPy, mido, Pillow and SciPy. Use FFmpeg and the built icon-emu tools. Run `python trim.py`, then `python install.py` to create a fresh build/QSB-Light.img. The guest executable is shared with the Suno edition. To rebuild it, run build_native.py with --socket pointing to a private logged-in QNX development server before installing.

Run `cargo build --release --manifest-path recorder/Cargo.toml --bin capture --target-dir build/host` and `build/host/release/capture FILESERVER_ROM build/QSB-Light.img`. Run `python verify.py MASTER.mp4` with the official QSB Chiptune Cut and `python compare.py` with dist present.
