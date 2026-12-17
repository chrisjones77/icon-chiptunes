# The Pipe Says Who? — Suno full band for ICON2

Boot the private disk using the same 1 MiB LEXICON fileserver and ICON2 Video workstation as the Hero band. Log in on node 24 and run `sh /pipe/run`. The complete arrangement runs on the guest DAC. The capture uses emulator video and audio.

Suno auto-split recording 49994749-b70b-4972-8c36-e62ab2c917e1 into ten WAV and MIDI pairs using Follow tempo changes. The downloaded ZIP SHA-256 is ad846fc5998c5ca57ce9c1d39750d9a74e3fd11ba4d972aa9cedf248c36c8369. These are Suno’s extractions from the selected recording. The original multitrack production session was unavailable.

The mandolin follows the lead-vocal MIDI throughout. Stable pitches measured on the vocal WAV resolve some note choices. Synth and keyboard answer during vocal rests of at least 600 ms. The bass follows Suno’s bass lane. The guitar takes backing vocals, source guitar and keyboard chops. Kick, snare and hat MIDI drive the resident pump, rim and brush samples. Percussion MIDI triggers low pipe hits voiced from the bass pitch class. The native spoken alarm keeps its dedicated break. The 50 ms grid folds pitches into the existing Hero registers. The player and SCADA animation are shared with Hero. The executable has its pitch lookup tables extended to cover the full registers.

The WAVs in dist play the original recording, Suno lead vocal, older Hero band, then this version, with half a second between takes. Levels are matched across all three choruses. The demo MP4 plays the new version alone. Exported MIDI contains the arranged parts for editing. MIDI instrument programs approximate the native sounds.

## Reproduce

Place both source directories under icon/ in the icon-emu checkout. Supply the existing private Hero disk in wrbg-pipe-hero-band/dist. Scripts use Python with mido, NumPy, SciPy and librosa, plus FFmpeg, the local icon-cli and Cargo.

1. Run vocal_pitch.py, arrange_track.py, export_midi.py, then build_disk.py from wrbg-pipe-suno. The disk builder requires a new output name and verifies all installed files by reading them back. The included header files reproduce the table changes for a guest Quantum C rebuild using the Hero native build script.
2. Run cargo build --release --manifest-path recorder/Cargo.toml --bin capture --target-dir build/host. Invoke build/host/release/capture with the fileserver ROM and the new disk as arguments. The recorder asserts the guest’s note count, completed pass, alarm, control actions and DAC operation.
3. Run verify_vocal.py and compare_choruses.py ORIGINAL_MP3 assets/Vocals.wav. The reference check samples periodic, near-semitone vocal windows. Results apply to those windows. Listening determines how clearly the band conveys the words.
