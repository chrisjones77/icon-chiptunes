# Quantize Something Blue (Chiptune Instrumental Remix) for ICON2

Boot the private image on a 1 MiB fileserver with an ICON2 Video workstation at node 24. Log in on the workstation and run `sh /qsb/run`. Space pauses and resumes. B mutes, brackets move by four shots, R restarts and Q exits.

The film master is QSB-Chiptune-Cut.mp4, SHA-256 a9261d6431ba305fc1e50934fc6c109ec51d530cf0a89a204c9edfcbc97384e1, from the QSB film release. The prepared BOB MIDI is the six-band inferred score for recording 59ddcb65-6d56-469b-9b33-003e57e62203 in bridgeincluded-codex/wrbg-midi-compare/prepared-bob. Each 50 ms slot chooses the strongest sounding MIDI note in each of three pitch ranges. Bass, middle and lead retain the selected pitches and use the native Hero trio wavetables. The cut plays as 57 stills sampled from the master, each at 160 × 90 colour samples doubled to 320 × 180. A separate QNX worker clocks the DAC while the display process streams compressed picture banks.

## Rebuild in icon-emu

Place this project in icon/wrbg-qsb. Install FFmpeg, liblz4 and Python with NumPy, Pillow and mido. The included generated banks, headers and executable allow rebuilding the disk directly. To regenerate them, run `python prepare.py MASTER.mp4` in this folder. On a private logged-in development fileserver, run `python build_native.py --socket SOCKET` to compile on QNX 2 and export the executable. Run `python install.py` with the Hero trio disk in the sibling project. It builds build/QSB-ICON2.img on a fresh copy, removes the old application on that copy, and verifies every installed QSB file.

Build the recorder with `cargo build --release --manifest-path recorder/Cargo.toml --bin capture --target-dir build/host`. From this directory run `build/host/release/capture FILESERVER_ROM build/QSB-ICON2.img`, then `python verify.py MASTER.mp4`. The latter measures the selected lead's spectral energy against the original and the guest, checks the prepared raster at each captured shot midpoint and muxes actual emulated sound with a constant gain.

[Official Chiptune Cut](https://qsb.bridgeincluded.ca/films/chiptune)
