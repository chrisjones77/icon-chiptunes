# The Pipe Says Who? — Robot singer for ICON2

Boot the private disk on a 1 MiB LEXICON fileserver with the ICON2 Video workstation at node 24. Log in and run `sh /pipe/run`. Space pauses, B mutes, R restarts, brackets seek and Q exits. The full-band score and rhythm come from the Suno full-band edition.

The host analyzes Suno’s isolated lead vocal in 12.5 ms frames for vowel shape, amplitude and consonant noise. Its vocal MIDI supplies the pitch, using the same 223 ms timing adjustment as the full-band arrangement. Overlapping notes resolve by MIDI velocity. Short gaps use the closest MIDI pitch while the vocal envelope decays. Instrumental passages are gated, and the existing spoken alarm has its own break.

For the three title questions, a single continuous pronunciation from the macOS Samantha voice sharpens “the pipe says who.” WORLD separates that pronunciation into its spectral envelope and aperiodic component, and resynthesizes it on the local Suno MIDI notes for each occurrence. The guest stores the three short renderings as a 46,250-byte signed sample bank. The extended responses continue with the Suno vocal envelope.

The guest synthesizes the singing by driving a changing pulse wavetable at the assigned note and adding spectrally shaped noise. Each frame selects one of 192 pulse shapes and one of 64 noise shapes, each with its own gain. The instruments and kit use 36 percent of the previous edition’s sample amplitude throughout the song. Scaling their tables during preparation leaves the guest CPU free for the vocal oscillators. The guest mixes these signals with its three string oscillators and sampled percussion before sending the block to the 12.5 kHz DAC. The two frame banks and both waveform dictionaries total 131,616 bytes. The capture records the emulator’s mixed output.

## Rebuild

Place this project under icon/ alongside wrbg-pipe-suno and wrbg-pipe-hero-band in the emulator checkout. The included frame and waveform banks can be used directly. To regenerate them, run voice.py with the Suno Vocals.wav and Vocals.mid in the Suno sibling’s assets directory. The script requires Python with NumPy, SciPy, scikit-learn and mido.

Run title_voice.py on macOS with pyworld and the Samantha voice to regenerate the title calls. Run mix_band.py to prepare the instrument levels and pitch table from the Suno build. Run build_native.py against an isolated logged-in QNX development fileserver. It compiles the C and assembly from /tmp in the guest and exports the load file. Run build_disk.py with the Suno full-band disk in the sibling dist directory. It requires a fresh output pathname and verifies the installed files by readback.

From this directory run the included recorder (build its capture binary with Cargo) with the fileserver ROM and the new image. The recorder validates a complete playthrough, the alarm and transport controls. Run review.py ORIGINAL_MP3 to align the captured output, test the voice signal and make the listening clips. The hook comparison plays the original, instrumental ICON2 and singing ICON2 takes in that order.
