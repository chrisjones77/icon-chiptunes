# Comparing the ICON chorus with WRBG's original

The comparison starts at 0:38.56, 1:12.42 and 2:11.98 in the original recording.
The release verification record binds the exact native score and MP4 by hash.
The pitch matches in the captured audio estimate use the actual audio, aligned
to its score by fitting a start offset and clock ratio to sparse note anchors.
The waveform in each review clip is ordered original recording, shipped ICON,
ChipTune Hero preview, with 0.75 seconds of silence between segments. Excerpts
are mono and peak-matched for comparison. Hero's speaker renderer uses a
software square wave with a short envelope.

## Lead-first MIDI

An estimated vocal stem from HTDemucs is measured on the 50 ms ICON grid with
CREPE Tiny and a YIN-like period estimator. Exact agreement between them on a
pitched, sufficiently energetic slot supplies a conservative reference. That
reference can follow a harmony voice or octave when several singers overlap.
It is also selective. In particular, the first chorus has few reference slots.

Candidate parameters were selected from four CREPE periodicity gates and three
minimum note lengths using choruses 1 and 2, with a small cost per note change.
Chorus 3 was held out of that choice. The separate YIN-only check gives a
comparison with fewer dependencies on CREPE. Pitch agreement measures the
estimated note at each eligible time. It does not measure phrasing quality,
subjective recognition or faithful lyric delivery.

The first title hook (0:47.64–0:48.70 from the archived ASR word alignment)
retains the shipped notes. Away from the vocal contour the candidate falls
back to the prepared MIDI reduction where it fits the native preview's pitch
range. The spoken capacity-alarm window remains quiet in the MIDI. The full
165.2-second candidate was partitioned to fit ChipTune Hero fixture limits,
exported with its unmodified MIDI function, and reassembled. The verified MIDI
recreates exactly the 3,304 bytes of the native note grid. Its 150 BPM setting
encodes a 50 ms tick as one eighth of a beat.

## Reproduce

Use Python 3.12, FFmpeg, Node.js 22+, NumPy, SciPy, Demucs 4.1.0, Torch and
TorchAudio 2.8.0, TorchCREPE 0.0.24, mido 1.3.3 and Matplotlib. The comparison
takes the archived source MP3 and the local ChipTune Hero checkout as input.
Read the recording and tooling hashes in the generated comparison JSON.

    python -m demucs --two-stems vocals --shifts 0 -d cpu -n htdemucs -o build/melody-review /path/to/song.mp3
    python review/compare.py /path/to/song.mp3 build/melody-review/htdemucs/song/vocals.wav /path/to/chiptune-hero
    python review/native_basis.py
    python review/plot.py

The resulting MIDI and native build inputs are candidates. The audition files
pair the original and shipped emulator capture with the Hero-rendered
candidate. Candidate playback on the native emulator remains unverified.
