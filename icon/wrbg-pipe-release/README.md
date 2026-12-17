# The Pipe Says Who? — ICON2 release visuals

On a 1 MiB LEXICON fileserver, boot the separate image with an ICON2 Video workstation at node 24. Log in and run `sh /pipe/run`. Space pauses and resumes, B mutes, R restarts, brackets seek, and Q returns to the console. The trackball selects a transport button.

The picture comes from the approved SCADA Chiptune R02 master. The project checks its SHA-256 against the release receipt, samples the original cuts and maps them to a 320 × 180 raster with a shared 16-colour palette. The player displays the 16:9 picture in a 320 × 240 native mode with lyrics, time and transport in the borders. The audio worker runs the original robot singer, mandolin, guitar, bass, percussion and alarm. The capture takes the workstation framebuffer and emulated audio together.

## Rebuild in the icon-emu checkout

Place this folder under `icon/` alongside `wrbg-pipe-robot` and `wrbg-pipe-hero-band`. The install script uses the existing robot-band disk as its base. The source archive includes the compressed film banks and generated headers used by Quantum C.

1. To select different frames or a different palette, copy the release-receipt master to `build/reference.mp4` and run `python prepare.py` with NumPy, FFmpeg and liblz4. The ready-to-build banks can also be used directly.
2. Run `python3 build_native.py --socket PATH` against a logged-in private ICON/QNX development fileserver. It stages source on floppy and compiles in the guest's /tmp directory.
3. Create `dist/`, then run `python3 install.py`. The script creates a fresh disk from the robot-band image and reads each installed asset back.
4. Copy score, bass, harmony, voice1 and voice2 from the robot-band build directory into this build directory. Run `cargo build --release --manifest-path recorder/Cargo.toml --target-dir build/host`. From this folder run `build/host/release/capture FILESERVER_ROM dist/WRBG-Pipe-Release-Visuals.img`.
5. Run `python finish.py` with NumPy, Pillow, SciPy and FFmpeg. This uses the master and the prepared frame reference to compare captured shots, mux the emulated DAC audio, check decoded headroom and package the result.

The film uses LZ4 keyframes and byte-run updates between them. The player prefetches the next bank into a second 16,000-byte buffer as the score advances. Bracket seeks reconstruct the selected shot from a stored keyframe. The pictures are timed to the DAC worker's reported score position.
