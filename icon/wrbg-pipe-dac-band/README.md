# The Pipe Says Who? · DAC band

The ICON2 plays this edition through its mono DAC at 12,500 samples per second. Launch it on the ICON2 Video-card workstation, node 24, networked to a 1 MiB LEXICON fileserver using the supplied private disk. Log in as root / superuser and run:

    sh /pipe/run

Space pauses or resumes, B mutes, R restarts, brackets select lyric cues and Q exits. The trackball selects transport buttons.

## Arrangement

The lead, bass and chorus harmony retain the trio's score. Each lead attack starts with a brighter picked waveform and settles into the sustained tone after 50 ms. The bass has more low harmonics. The percussion part uses a descending pump thump, a short metallic rim, a brushed-noise tick and tuned pipe strikes. The score builder follows a 147 BPM pulse with local phase corrections from low MIDI note onsets. Pitched strikes use nearby source MIDI notes on chorus offbeats. The kit rhythms and sample designs were authored for this edition.

The guest generates the three pitched voices and mixes in resident percussion samples before DMA reads each buffer. Postbot's spoken alarm takes its own cue, with the original 8 kHz speech sample interpolated to the DAC rate. The DAC clock uses a 20 MHz source divided by 20 and 80. Port F7E0's one-bit speaker output stays low. The 22,050 Hz mono recording contains the emulator's audio output. Its presentation gain is fixed at 4×.

## Rebuild

Place this source directory under icon/ in the icon-emu checkout. Supply an isolated Quantum C development fileserver on its own socket, a separate base OS disk, the fileserver ROM, FFmpeg and the emulator CLI. Run from this directory:

    python3 -m pip install -r requirements.txt
    python3 arrange.py
    cargo run --release --manifest-path recorder/Cargo.toml --bin alarm
    python3 alarm_pcm.py
    python3 build_native.py --socket /tmp/pipe-band.sock
    python3 make_disk.py --base "$BASE" --output build/play.img
    cargo run --release --manifest-path recorder/Cargo.toml --bin capture -- "$FILESERVER_ROM" build/play.img

The recorder boots a fresh guest, captures a complete performance, checks the DAC registers, and tests the controls in a second run. The source archive includes the editable band MIDI, the native arrangement, sample generator and guest receipts. Percussion note numbers in the MIDI use GM conventions for auditioning. The guest uses its own PCM kit.

The three comparison WAVs pair a chorus from the prior trio with the same chorus from this edition, separated by half a second. Each excerpt is level-matched. Run compare.py with NumPy, SciPy and the sibling wrbg-pipe-trio capture to generate them. Score provenance is under assets and the inherited alarm asset notices are under licenses.
