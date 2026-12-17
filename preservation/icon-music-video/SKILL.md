---
name: icon-music-video
description: Dequantize a recorded music video into a native ICON2/QNX performance with a MIDI-derived DAC arrangement, release-matched 16-colour pictures, a playable disk, and an emulator capture.
---

# Music video dequantization for ICON2

Identify the exact recording, arrangement and cut. Match the film bytes to a release receipt when available. Cross-check the MIDI's track ID, duration, note-bearing channels and timing against the film audio. Prefer source MIDI or stems when available. Label an inferred score explicitly. Instrumental cuts need no speech assets.

Build in a separate project. The icon-qnx-native-c skill covers the guest toolchain and disk workflow. In the icon-emu checkout, icon/wrbg-qsb is the worked instrumental example. Its prepare.py invokes the two helpers included here. icon/wrbg-pipe-release supplies a tested two-bank frame decoder and icon/wrbg-pipe-robot illustrates pitched vocal synthesis for sung material.

1. Inspect the film's actual cut times, motion and representative colours. Repeated shots belong in the playback sequence. For a hard-cut illustrated film use scripts/film.py with a master path, its expected SHA-256 and a build directory. It samples a settled picture for each detected cut and generates palette, frame tables, LZ4 banks and verification rasters. For pans or performance animation, add intermediate frames and compare the resulting bandwidth with the guest's read-ahead capacity.
2. Identify the musical roles before reducing polyphony. scripts/score.py accepts a MIDI, film duration in seconds and a build directory. It resolves up to three simultaneous parts by register for a general instrumental first pass. For a featured solo or an exchange between instruments, select source channels and preserve the exchange explicitly. Inspect pitch ranges, occupancy and cadence. Check recognizable phrases against the reference audio.
3. Use Quantum C and the guest linker in /tmp on a private development disk. Size score arrays, DMA and transport limits from the new track. Use the DAC position as the film clock. Use owned segments for video memory and bank buffers. Verify every installed file by readback on a separately named disk.
4. Record the native framebuffer and DAC together through the whole song. Derive the expected terminal tick and note-attack counts from the new score. Exercise transport and shutdown. Compare pictures recovered from the encoded capture with the prepared rasters throughout the cut. Check audio onset, headroom, elapsed time and the presence of the intended score in the recording. Report reduced motion, pitch changes, capture gain, and the scope of listening and hardware verification.

Deliver the capture, editable inputs and source, private playable image and guest receipts. Keep the working film, ROM and OS outside the skill package.
