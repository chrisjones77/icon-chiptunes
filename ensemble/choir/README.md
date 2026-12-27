# The Pipe Says Who? · ICON choir

## Full show with the mixed marquee

[Watch the full show](../build/encore/Pipe-Choir.mp4) or [open the mixer](../build/encore/Pipe-Choir.html) in Chrome. Press Play for the silent boot, select **5-Bit title** for the instrumental entrance or **Concert** to hear the whole song. The section menu includes login, both sets of commands and the song sections.

| Movie time | What happens |
| --- | --- |
| 0:00–0:12 | Condensed workstation boot, login prompts and the public marquee commands |
| 0:12–0:24 | Five-bit cell roll call, two banjo beavers, the wall title, the song title and the flood |
| 0:24–0:26 | QNX launch commands for the server, musicians, singers and displays |
| 0:26–3:15 | The complete mixed-generation concert with all twelve channels and 72 caption lines |

The opening is a separate native recording using the same node assignments. The edit staggers boot and login snapshots. It never presents the fields where credentials were entered. The recorder types the performance commands after the title returns to the shell. The concert itself comes from the verified synchronized performance below.

[The marquee](../five/marq.c) runs one Quantum C program on each machine. Slots 3, 12, 18, 19 and 20 use the four-colour path and the other 27 use 16 colours. A common Return cue starts the animation. Each guest advances independently on QNX ticks. [The checker](opening.py) tests all 60 frames on each of the 32 screens against the drawing code at one common sampling phase. Only captured pixels go into the movie.

The title reprises seconds 39–51 of the concert's instrument channels with short fades. Percussion rests in this passage. Vocal channels remain silent until the performance. Mute, gain and solo controls also apply to the reprise.

### Behind the scenes

[Watch the 1080p syslog cut](../build/encore/Pipe-Choir-Syslog.mp4) or [read the event list and QNX receipts](../build/encore/syslog.txt). Try **0:26** for the count-in, **1:15.4** for four pitches on “Who?” and **3:11** for the result files.

- **Left** — Movie-time commentary and discrete packet samples from the emulator. The marquee and concert use separate network counters. Concert snapshots start 200 ms into the take and recur every ten seconds. They include all network traffic. The final totals come from the QNX result files after disk flush.
- **Centre** — The word and TI pitch target come from the compressed guest score at the midpoint of each 200 ms block, adjusted for each singer’s measured median delay. Each coloured strip shows forty 25 ms energy codes. Green indicates periodic excitation and yellow indicates noise. The white bars measure audio. The signed offsets are per-take medians, not continuous clock readings.
- **Right** — Recent note starts from the MIDI event banks and RMS levels measured from the twelve lossless mixer channels, with a −60 dBFS floor. The title reuses the selected instrumental passage on its original note timeline.

The panel is an editorial reconstruction. Event times place explanations in the movie. The rig did not log every QNX call or chip write. The main movie’s AAC stream and optional captions are copied through. Turn off subtitles if your player places them over the commentary.

After exporting the full show, run `uv run --with numpy --with pillow python choir/syslog.py` from ensemble. The exporter checks the streams and compares the upper wall with the main movie once per second.

### Rebuild the opening

Complete the concert build first. Keep the compiler guest available and use a fresh build/encore directory. From ensemble with the same environment run

```sh
set -eu
umask 077
cargo build --release --locked --offline --bin chancel
MIXED=1 BASE="$PWD/build/choir/show.img" SOCKET="$SOCKET" bash five/build.sh live
(cd build/encore && PIPE_MARQUEE=1 ../../target/release/chancel "$ROM" live.img >take.log)
uv run --with numpy --with pillow python choir/opening.py
```

Review boot17.png, boot35.png, boot59.png and boot122.png under build/encore. Confirm that the login screens are empty prompts and only public command rows appear after login. Then run

```sh
uv run --with numpy --with pillow python choir/opening.py --render
uv run --with numpy python choir/export.py --opening
uv run --with numpy python choir/verify.py --opening
uv run --with playwright python choir/test.py --opening
```

## Concert-only edition

Play the [concert](../build/choir/Pipe-Choir.mp4) with optional English subtitles or open the [standalone mixer](../build/choir/Pipe-Choir.html) in Chrome. Select **First chorus**, press **Play** and switch between **Lead**, **Trio**, **Quartet** and **Band**. Use **Band stage** for the six centre screens, **ARCNET Top** for the server or click a single screen to enlarge it. Each channel has solo, mute and gain. Reset mix restores the concert balance.

## Stage

Every screen is an emulated machine. The movie is a direct concert cut at 5 frames per second. The previous all-ICON2 boot and marquee are in the separate oscillator edition.

| ARCNET | Machines | Job |
| --- | --- | --- |
| 1 | LEXICON | QNX network boot, file service and traffic display |
| 28–31 | Four ICON1s | Lead, alto, mezzo and high voice, each on a TMS5220C |
| 24 and 16 | Two ICON2s | Conductor and trio cue station with silent DMA and speech envelope meters |
| 17–23 and 25 | Eight ICON2s | MIDI instruments synthesized on guest DACs |
| 26–27 | Two ICON2s | Native scenes |
| 32–46 | Fifteen ICON2s | Five plant receivers and their two downstream displays each |

The [score compiler](score.py) reads the private R02 lyric sheet and the two vocal MIDI event streams. Phrase boundaries are an arrangement based on the retained timing notes. CMUdict supplies pronunciations. Vowels and consonants are [analytic resonances](tract.py). Diphthongs change shape during the note. Syllables share each phrase, with special timing for the title and closing words. Fast clusters are simplified to fit the 25 ms frames. Pitch follows nearby MIDI notes with octave folding and TI pitch quantization. The trio uses available chord tones and arranged harmony when the backing MIDI is sparse. The lyrics and performance are synthetic, with no voice recordings or audio sample banks.

[Quantum C](sing.c) loads compressed speech and word cues before the count-in. Each singer sends its own ready request to WRBGBAND on node 24. The conductor waits for all fifteen peers, performs three round trips per DMA follower and releases the four pending singer requests 320 sample clocks before the common target. Each workstation then feeds its own FIFO at FA01, driven by the chip's buffer status. The lyrics on the faces follow byte offsets, so the displays lead or lag individual phonemes slightly. The chips free-run after the ARCNET start. There is no ongoing phase correction.

[The recorder](../src/bin/chancel.rs) takes the twelve outputs on one emulated clock. Each guest draws its own cell. Audio gains and pans are fixed at export. A common quarter-second of preroll is silenced to suppress the initial speaker transient. The final complete wall is held for the last 3.8 seconds as the guests return to their private consoles. No per-channel timing edits or guide vocals enter the mix. The browser plays embedded FLACs against the recorded wall. It does not run QNX.

## Recorded result

All 32 QNX result records reported zero errors. The monitor received 8,260 readings. Twelve ICON2 playback clocks started across 262 microseconds. Against the conductor, the median voice delays in milliseconds were −0.50, −2.00, −7.03 and +4.22 for lead through high. The 81 active five-second vocal windows ranged from −7.03 to +4.26 ms. These compare the chip output envelopes with the arranged score. They do not measure alignment with a human recording. The chip filters are reset to near-flat coefficients during long rests to prevent low-level ringing. All three backing channels measured silent from 53 through 64 seconds.

The 169-second concert has 845 frames at 2560 × 960, AAC stereo and 72 optional caption lines. The offline Chrome check covers all 32 zoom selections, section seeks, faders, presets and narrow layout. [Listen to the first chorus](../build/choir/Chorus.mp3).

## Reproduce

Use a private, fresh build directory and the [oscillator build](../synth/README.md) through disk installation, including its compiler socket and generated sources. The oscillator capture and movie are unnecessary. Use the same sibling emulator revision and the private ROM and guest credentials in the [build guide](../BUILD.md). Set R02 to the retained production folder. Install the Python dependencies and Chrome once. From ensemble run

```sh
set -eu
umask 077
cargo build --offline --locked --release --bin choir --bin chancel
uv run --with cmudict==1.1.3 --with numpy --with scipy python choir/score.py "$R02/lyrics-source.txt"
python3 choir/build.py "$SOCKET"
python3 choir/install.py
(cd build/choir && ../../target/release/chancel "$ROM" show.img >take.log)
uv run --with numpy --with scipy python choir/check.py
uv run --with numpy python choir/export.py
uv run --with numpy python choir/verify.py
uv run --with playwright python choir/test.py
```

[The audit](../build/choir/audit.json) contains QNX result records and per-window measurements. The [checker](check.py) compares the four guest outputs to independent emulated chip runs and the eight instruments to their oscillator references. Timing refers to the emulated network. These checks cannot establish how clearly a listener hears a word.

## Earlier test · The Pipe Says Who? · Speech test

[hook.py](hook.py) scores the four words of the first title hook by hand. The MIDI supplies note starts and pitches, with the last lead note lowered an octave. There are no backing events on this line, so three additional parts harmonize the question and land on E major. The four singers have different vocal tract lengths. Consonants use chip noise, vowels use the chip's periodic excitation. No recording, speech dictionary or sampled voice enters the encoder.

[choir.rs](../src/bin/choir.rs) sends each packed stream to a fresh instance of the emulator's original ICON TMS5220C. It issues Speak External and feeds the FIFO on buffer low. The check covers stream consumption, duration, peaks and the sustained note's periodicity. The preview drops the device's 400-sample startup delay. A live player would need to start early and allow for chip phase and scheduler jitter.

From ensemble, after the [oscillator build and capture](../synth/README.md), run

```sh
cargo build --release --locked --offline --bin choir
uv run --offline --with numpy --with scipy python choir/hook.py
```

Play build/choir/Question.mp3 for lead, trio, quartet, then quartet with the eight captured instruments. The four .lpc files are compressed FIFO data, without the command byte. They are distinct from Speech Administrator's unpacked phrase files.

The earlier hook alone was a device test and offline mix. The current ICON2 emulation lacks the original workstation speech port. A native quartet would need four speech-equipped workstations or a software implementation on the DAC. The existing wall and mixer are unchanged.
