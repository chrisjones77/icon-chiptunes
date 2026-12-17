# The Pipe Says Who? · ChipTune Hero full DAC band

This separate native ICON2 DAC edition retains the Hero trio and its three fundamental registers (middle C = C4). Upright bass owns C2–B2, guitar owns C3–B3, and mandolin owns C4–B5. Overtones supply the string timbres. The native player checks each instrument's limits when loading its note grid.

The reviewed lead-first melody supplies the mandolin's pitch classes, attacks and rests. Phrase voicing balances the original register against changes to the original melodic intervals. The bass picks from the original MIDI's two low bands on a locally phase-adjusted pulse. The guitar takes middle-band notes on the offbeat, dampens them under the lead, and allows longer answers in its rests. Source bass and guitar notes can move up or down whole octaves and up to about a tenth of a second onto their pulses. Postbot's original spoken cue has a dedicated gap.

ChipTune Hero validates 312 fixtures and exports their MIDI. The arranger decodes those exports, checks every 50 ms slot, stitches sustained notes across fixture boundaries and writes the three native note grids and editable MIDI. For the DAC tables, it renders a calibration note inside each register with Hero's chip or banjo preset, measures its harmonics, and shapes a separate attack and body for each instrument. The guest synthesizes the three parts at 12.5 kHz. MIDI program labels approximate the instruments for external players.

## Percussion

Pump thumps, rim clicks and brush ticks follow the previous full band's hit timings. The 38 pitched chorus pipe strikes keep their source pitch classes in C1–B1 (MIDI 24–35), below upright bass, guitar and mandolin. A short metallic decay adds upper partials at 2.72 and 4.02 times the pipe fundamental. DAC playback mixes the three live oscillators with resident percussion samples. Postbot retains its spoken break.

## Play and rebuild

Boot a 1 MiB LEXICON fileserver with the private image, start the ICON2 Video-card workstation on node 24, and log in as root / superuser. Run `sh /pipe/run`. Space pauses, B mutes, R restarts, brackets seek between cues, and Q exits.

From this directory under icon/ in the emulator checkout:

    python3 -m pip install -r requirements.txt
    python3 arrange.py "/path/to/chiptune-hero"
    python3 band.py
    cargo run --release --manifest-path recorder/Cargo.toml --bin alarm
    python3 alarm_pcm.py
    python3 build_native.py --socket /tmp/pipe-hero-band.sock
    python3 make_disk.py --base "$BASE" --output build/play.img
    cargo run --release --manifest-path recorder/Cargo.toml --bin capture -- "$FILESERVER_ROM" build/play.img

Use a separate logged-in Quantum C development fileserver for compilation. The comparison script requires NumPy, SciPy and the prior wrbg-pipe-hero sibling. Each WAV plays the Hero trio first and the full band second, aligned to the first sounding note and the shared alarm, with chorus RMS matched. The source archive contains the input MIDI and reviewed lead basis, Hero fixtures, native source and comparison evidence.
