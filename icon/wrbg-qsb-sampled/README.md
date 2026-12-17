# Quantize Something Blue • Sampled DAC edition

Private ICON2 Video workstation (node 24, 1 MiB fileserver). Run `sh /qsb/run` with the DAC and DMA0 free on a dedicated workstation. Space pauses, B mutes, brackets seek by cue, R restarts and Q exits. This disk uses the same 57 release shots and cue table as Continuity.

## Sound

The new audio source is a premix of only Suno Synth, Keyboard and Bass. sample.py time-aligns the stems to the film, removes low spill from the upper parts, filters the bass and balances by RMS with relative weights 1, 0.33 and 0.55. This restores natural envelopes, chords and decays from the separated tracks. It replaces Continuity's oscillator performance. The old MIDI score still drives the transport note counter. Its 870 markers do not measure how many notes are audible in the recording.

The 12,500 Hz mono asset uses 8-bit square-root companding. On QNX the audio process reads 2,500-byte blocks and expands them with a signed 16-bit lookup table into mirrored DMA buffers. The DAC advances the film clock. No original master or host audio is added to the emulator capture. The streaming path needs sustained disk throughput of 12.5 kB/s alongside movie reads. The receipt's late polls include blocking reads. DMA buffer underruns and continuity probes are separate checks. Only emulator behavior has been tested.

## Reproduce

Use this folder under icon/ next to wrbg-qsb and wrbg-qsb-continuity with the icon-emu release tools, Python with NumPy, SciPy, Pillow and mido, and FFmpeg. The generated transport score and guest executable are included. Run `python sample.py` before rebuilding with `python build_native.py --socket SOCKET` on a separate logged-in development disk. Keep the matching expand table and music file together. Run `python install.py` for a new disk using wrbg-qsb as the picture source.

Build the capture tool with `cargo build --release --manifest-path recorder/Cargo.toml --bin capture --target-dir build/host`. Run `build/host/release/capture FILESERVER_ROM build/QSB-Sampled.img` and `python verify.py PATH_TO_QSB_CHIPTUNE_CUT_MP4`. Timing checks compare half-second audio segments at two-second intervals with the installed PCM, low-passed to 1.8 kHz for correlation only. The video uses the emulator output with constant recording gain. The three-way comparison uses aligned mono takes matched by integrated loudness. Run `python compare.py` with the Suno master and film in Downloads/Media and the adjacent Continuity capture in place.
