# Quantize Something Blue • Continuity trio

Private ICON2 Video workstation at node 24, 1 MiB fileserver. Run `sh /qsb/run`. Space pauses, B mutes, brackets seek, R restarts and Q exits. The 57 still shots and DAC wavetable sounds are shared with the first trio. No drums, speech, or additional musical sources.

## Recovery pass

The Phrase trio’s existing lead pitches, starts and stops are locked. In rests of at least 400 ms, the second pass looks for groups of at least two MIDI onsets within 450 ms of one another. The fundamental plus the second and third harmonics provide evidence for quiet notes. The same phrase selector picks one path through chords. This version still excludes Synth below C4. Keyboard answers are recomputed in remaining gaps. Bass stays identical. The guest executable is reused from the Phrase trio. Only the installed score and keyboard data change.

## Arrangement

The supplied Suno Synth, Keyboard and Bass MIDI and MP3 pairs are the only score inputs. Timing uses the previously measured offsets against the Chiptune Cut of 327 ms for MIDI and 47 ms for audio. The original and the film soundtrack are for comparison only.

The score uses 50 ms ticks. The selector groups competing MIDI attacks, scores their stem energy, and follows a continuous path through each group of phrases separated by at least half a second between candidate onsets. The Synth filter admits lower energy notes inside repeated figures. Pitches come from source events without octave shifts. One voice per part means simultaneous alternatives are omitted. Synth takes MIDI 60–88, Keyboard 48–59 during rests, and Bass 22–47. Duration and register constraints are editorial. Close attacks can merge. The MIDI is polyphonic and does not identify a single ground-truth lead.

Each score byte has seven pitch bits and an alternating high bit on adjacent repeats. The player compares whole bytes for phase, attack, release and note counts, and masks the bit for oscillator frequency and display. Do not install these scores on a first-trio executable.

## Rebuild

Place wrbg-qsb-continuity under icon/ beside wrbg-qsb. Use Python with mido, NumPy, SciPy and Pillow, FFmpeg, and the icon-emu release tools. Run `python arrange.py` to regenerate the score. Rebuild the guest with `python build_native.py --socket SOCKET` on an isolated logged-in Quantum C fileserver. Run `python install.py` to create a fresh build/QSB-Continuity.img using the first QSB edition as the filesystem and picture source.

Build the recorder with `cargo build --release --manifest-path recorder/Cargo.toml --bin capture --target-dir build/host`. Run `build/host/release/capture FILESERVER_ROM build/QSB-Continuity.img`, then `python verify.py MASTER.mp4` with QSB-Chiptune-Cut.mp4. The MP4 contains the recorded emulator output at 3× gain.

## Isolated comparison

Create dist/ and solo/build/ if needed. Copy build/QSB-Continuity.img into dist/ and build/score and build/reference.npz into solo/build/. In solo/ run `python isolate.py` on a fresh destination. Run `../build/host/release/capture FILESERVER_ROM build/Lead.img` and `python ../verify.py MASTER.mp4`. For comparison, return to the project root and run `python review.py` beside the original wrbg-qsb-phrases project with its solo capture. The synchronized player uses that original raw capture, the new raw capture and the Synth MP3 with matched integrated loudness. The reel alternates Suno, old lead, new lead at 26 and 39 seconds. The comparison checks the dominant frequency of each addition against its selected MIDI pitch. This tests playback accuracy only.
