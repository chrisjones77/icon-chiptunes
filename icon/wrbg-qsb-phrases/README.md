# Quantize Something Blue • Phrase trio

Private ICON2 Video workstation at node 24, 1 MiB fileserver. Run `sh /qsb/run`. Space pauses, B mutes, brackets seek, R restarts and Q exits. The 57 still shots and DAC wavetable sounds are shared with the first trio. No drums, speech, or additional musical sources.

## Arrangement

The supplied Suno Synth, Keyboard and Bass MIDI and MP3 pairs are the only score inputs. Timing uses the previously measured offsets against the Chiptune Cut of 327 ms for MIDI and 47 ms for audio. The original and the film soundtrack are for comparison only.

The score uses 50 ms ticks. The selector groups competing MIDI attacks, scores their stem energy, and follows a continuous path through each group of phrases separated by at least half a second between candidate onsets. The Synth filter admits lower energy notes inside repeated figures. Pitches come from source events without octave shifts. One voice per part means simultaneous alternatives are omitted. Synth takes MIDI 60–88, Keyboard 48–59 during rests, and Bass 22–47. Duration and register constraints are editorial. Close attacks can merge. The MIDI is polyphonic and does not identify a single ground-truth lead.

Each score byte has seven pitch bits and an alternating high bit on adjacent repeats. The player compares whole bytes for phase, attack, release and note counts, and masks the bit for oscillator frequency and display. Do not install these scores on a first-trio executable.

## Rebuild

Place wrbg-qsb-phrases under icon/ beside wrbg-qsb. Use Python with mido, NumPy, SciPy and Pillow, FFmpeg, and the icon-emu release tools. Run `python arrange.py` to regenerate the score. Rebuild the guest with `python build_native.py --socket SOCKET` on an isolated logged-in Quantum C fileserver. Run `python install.py` to create a fresh build/QSB-Phrases.img using the first QSB edition as the filesystem and picture source.

Build the recorder with `cargo build --release --manifest-path recorder/Cargo.toml --bin capture --target-dir build/host`. Run `build/host/release/capture FILESERVER_ROM build/QSB-Phrases.img`, then `python verify.py MASTER.mp4` with QSB-Chiptune-Cut.mp4. The MP4 contains the recorded emulator output at 3× gain. Copy build/QSB-Phrases.mp4 to dist/ before running `python review.py`, which expects the prior wrbg-qsb-trio checkout and the Suno MP3 in ~/Downloads/Media/Audio.

The private comparison uses mono, aligned clocks and equal integrated loudness, with one shared peak ceiling. Playback starts at 39 seconds. The WAV contains 39–47 s and 169–177 s in Suno, first trio, phrase trio order. The MIDI onset audit counts any exact same-pitch source onset on the 50 ms grid. It cannot determine whether that note carries the melody.
