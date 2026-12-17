# Quantize Something Blue (Chiptune Instrumental Remix) • Suno edition

Run `sh /qsb/run` on the ICON2 Video workstation at node 24 with the private QNX fileserver disk. Space pauses and resumes, B mutes, R restarts, brackets seek and Q exits.

The supplied Suno archive has SHA-256 9c10d70f54bcb232786160085bde03b185f124f91a7294be61405f62df4b5189. It contains nine MP3 stems and nine MIDI extractions. The summed stems align to the official film at +47 ms. The score uses a measured +327 ms MIDI-to-film offset, including that audio delay. Pitched candidates come from the Suno MIDI. Velocity and spectral energy in each stem and the film resolve overlapping notes. Bass owns pitches below 53. The middle voice plays 53–64 and the lead takes 65–103. The instrumental uses pitched material in Suno’s Vocals lane. The guest mixes three oscillators with 31 sampled 50 ms attacks selected from the drum and percussion stems. The 57 film shots come from the first ICON2 QSB edition.

## Reproduce

Place under icon/wrbg-qsb-suno alongside wrbg-qsb. Use Python with mido, numpy, scipy and Pillow, FFmpeg, and the icon-emu release CLI. Run `python arrange.py MASTER.mp4` with QSB-Chiptune-Cut.mp4. Guest compilation uses `python build_native.py --socket SOCKET` on a private logged-in development fileserver. Run `python install.py` with a fresh build/QSB-Suno.img pathname. The first edition supplies the base filesystem and artwork.

Build with `cargo build --release --manifest-path recorder/Cargo.toml --bin capture --target-dir build/host`. Run `build/host/release/capture FILESERVER_ROM build/QSB-Suno.img`, then `python verify.py MASTER.mp4` and `python compare.py MASTER.mp4`. Create dist first if needed. The comparison repeats the original, first ICON2 trio and Suno ICON2 performance at 39 and 169 seconds. Each excerpt lasts eight seconds with a half-second gap.
