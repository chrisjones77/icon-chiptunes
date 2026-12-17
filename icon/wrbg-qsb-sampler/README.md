# Quantize Something Blue • Native ICON2 MIDI sampler

Run `sh /qsb/run` on a private ICON2 Video workstation at node 24 with the network fileserver and DAC/DMA0 available. Space pauses, B mutes, R restarts, brackets seek and Q exits.

## Instrument design

Continuity's three monophonic lanes use only the supplied Suno Synth, Keyboard and Bass MIDI/MP3 pairs. The host reduces those MIDI files to note and retrigger bytes at 50 ms intervals. The fourth byte lane packs velocity-derived gain for bass and the alternating Synth/Keyboard. The guest does not parse standard MIDI files. The exported MIDI represents the arranged score with source velocities. Its 120 BPM tempo is a timebase for the 50 ms grid.

banks.py selects short stem excerpts with sustained support for each target pitch. It applies frequency masks around the harmonics to reduce other voices, tunes and resamples, normalizes, and crossfades the sustain loop. Sample provenance is in build/samples.json. Some samples share an excerpt at different transpositions. Extracting notes from polyphonic recordings can leave bleed or smooth away transients.

The guest loads 16 Synth, 5 Keyboard and 15 Bass samples into three owned segments. Each is 300 ms at 12,500 Hz, signed 8-bit. An alternating high bit retriggers adjacent repeats. The sampler determines the offset from note age for transport seeks, loops long notes, tapers the final 96 frames and accumulates signed sample products into a 16-bit DMA ring. Synth and Keyboard take turns with Bass independent. The only music data installed are /qsb/score, harmony, bass, gain, samp, keys and low. The host reference.pcm is regenerated solely for waveform verification and never transferred to QNX.

## Rebuild

Place this project under icon/ next to wrbg-qsb. Use the icon-emu release binaries, Python with NumPy, SciPy, Pillow and mido, and FFmpeg. From the project folder, create dist/ and run `python arrange.py`, `python banks.py`, and `python export_score.py`. For changes to the sample map rebuild the included guest executable using `python build_native.py --socket SOCKET` on a private logged-in Quantum C development machine. Run `python install.py` with a fresh output name to copy the QSB film disk and install the native player, samples and lanes with readback.

Build the recorder with `cargo build --release --manifest-path recorder/Cargo.toml --bin capture --target-dir build/host`. Run `build/host/release/capture FILESERVER_ROM build/QSB-Sampler.img` then `python verify.py MASTER.mp4` with QSB-Chiptune-Cut.mp4. The emulator audio receives constant recording gain. Timing checks compare 0.5 s segments every two seconds against the expected note mix, filtered to 1.8 kHz for correlation only. The unchanged movie uses 57 still shots. Run `python compare.py` with the prior wrbg-qsb-sampled capture beside this checkout and the Suno original and release film in Downloads/Media. The comparison uses synchronized mono audio and equal integrated loudness. This is an emulator test only.
