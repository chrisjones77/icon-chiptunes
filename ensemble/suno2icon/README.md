# suno2icon

**[Version 2 guide](V2.md)** covers per-instrument audio, hardware maps, original ICONs, mixed bands and the offline A/B player. Use `init --v2` for a new show. The original commands and reference builds below retain their v1 defaults.

## Original MIDI workflow

Compile a MIDI arrangement into a band of one to ten ICON2 Video workstations and a LEXICON. Each workstation reads a score bank, synthesizes one instrument in native Quantum C and assembly, and draws its own live scope, peak meter and chapter caption. One space on node 24 cues the band over ARCNET. The host records the DACs on a common clock.

## First build

Run from the repository root with Python 3.11+, uv and a C compiler. The launcher uses Mido, NumPy and SciPy. For offline operation set `UV_OFFLINE=1` after the dependencies have been cached. Use a fresh output name for each take.

```sh
./suno2icon build pipe -o ensemble/build/first-pipe
./suno2icon build qsb -o ensemble/build/first-qsb
./suno2icon verify ensemble/build/first-qsb
```

These commands need no emulator or SDK. Open `plan.json` for the node map, commands, cue timeline and source MIDI hashes. `play.c`, headers and `hw.a` are guest source. Each `pN` is one binary score. The host runs `ref.c` to check attack counts, control peaks and derive cues. Its `oracleN.pcm` files stay off the guest disk. `verify` compares the outputs with the local build hashes. Use trusted builds for deployment.

| Preset | Players | Duration | Notes | Cues |
|---|---:|---:|---:|---|
| [Pipe](pipe.json) | 10 | 165.2 s | 9,464 | 23 chapters, attacks and meters |
| [QSB](qsb.json) | 9 | 216.6 s | 18,122 | [57 shots](../qsb/shots.json) and meters |

The presets reproduce the original banks, pitch tables, cue headers, mix metadata and reference audio. The reusable player gives each musician an instrument display. The full wall artwork, title, speech choir and editorial cuts remain separate productions. Pipe uses the wordless oscillator arrangement. QSB’s “Vocals” stem is the instrumental lead. Neither build reads recorded audio or converts lyrics to phonemes.

## Bring another song

```sh
mkdir -p ensemble/build/new
./suno2icon init "/path/to/Suno export.zip" ensemble/build/new/show.json
# Review the manifest, especially the inferred patches, before compiling.
./suno2icon build ensemble/build/new/show.json -o ensemble/build/new/band
```

Use a ZIP or flat directory containing `Bass.mid`, `Track (Bass).mid` or similarly named MIDI files. Nested ZIP entries are supported. Audio entries are ignored. Duplicate stem names are rejected. To select a subset from a large ZIP, write a manifest listing just those parts. Use `--source PATH` on build to override its input location.

```json
{
  "version": 1,
  "title": "Porch duet",
  "source": "duet.zip",
  "lead_ms": 200,
  "parts": [
    {"stem": "Bass", "patch": "bass", "node": 24},
    {"stem": "Guitar", "patch": "guitar", "node": 16, "label": "Picker", "weight": 0.85}
  ],
  "chapters": [[0, "Count in"], [4, "Pick it"]]
}
```

- Resolve source paths relative to the manifest. Stem names are case sensitive. Use separate MIDI files per instrument. All channels within one file share its instrument.
- Choose `reed`, `choir`, `pulse`, `tine`, `horn`, `bass`, `drums`, `percussion`, `guitar` or `bell`. Unknown stems start as pulse. The patch determines the sound independently of node and bank order. Weight adjusts the recorded mix. Labels use the guest font and fit 13 characters.
- Start with node 24. Assign distinct remaining nodes from 2 through 32. Use one band per isolated network. Keep the default band layout for new music. Preset layouts have fixed node maps, timelines and part counts.
- Each chapter is a 50 ms tick and a caption of up to 24 displayed characters. Start at zero and increase strictly. Up to 128 captions are supported. Omit chapters to show the title throughout. Duration defaults to the latest note end plus a short tail. Optional `ticks` must be a multiple of four from 32 through 32,000.
- Tempo changes, velocity, repeated notes and overlapping keys are handled. Sustain pedals, program changes and pitch bends are ignored. Drum gates last 175 ms. Pitched gates run from 100 through 32,767 samples at 6,400 Hz. High pitches fold down by octaves. Pipe uses its original restricted pitch table. The engine has 24 lanes per player, allocated at block boundaries. Use at most 4,999 notes per part or 3,071 for Pipe. Reduce dense chords or split a part before retrying a rejected render.

## Compile, install and record

Follow [guest setup](../README.md#rebuild-the-guest) through compiler login only. See [prerequisites](../BUILD.md) for the sibling icon-emu checkout, binaries, local ROM and Quantum C guest. Use a dedicated disposable compiler socket. Deployment replaces its scratch floppy and copies headers into /tmp. Use a separate unmounted BASE without /suno. Keep credentials in the private shell environment. Never commit ROMs, disk images, logins or captures.

```sh
set -eu
umask 077
band=ensemble/build/new/band
image=ensemble/build/new/live.img
take=ensemble/build/new/take
./suno2icon deploy "$band" --socket "$SOCKET" --base "$BASE" --image "$image"
# With QNX_USER and QNX_PASS exported privately
./suno2icon capture "$band" --rom "$ROM" --image "$image" --take "$take"
```

Deployment compiles and links inside QNX, copies the executable and banks to a new disk, checks every file by readback and checks the filesystem. For manual playback boot the matching ICON2s, sign in and run the commands in plan.json on their assigned nodes. Wait until all panels appear and press space once on 24. Retrieve the /suno/rN receipts after the consoles return.

Capture uses Cargo offline with the sibling emulator core. It checks the banks, boots the LEXICON and players, waits for console prompts and sends one cue. It retains isolated 22,050 Hz float recordings, midpoint RGBA screens, raw start times and a private results disk. The automatic audit requires all expected probes, attacks and ticks, zero guest errors, less than 2 ms launch spread and correlation above 0.8 in active five-second windows within 1 ms of the common start. It never shifts individual tracks. The late counter records polling gaps longer than one OS tick. A buffer underrun is a separate guest error.

Play `concert.wav` for the normalized mono mix of guest recordings including the count-in and tail. Read `audit.json` for per-player measurements. To repeat analysis and regenerate the mix and receipts, run `./suno2icon audit "$band" --take "$take"`. Signal checks do not establish listening quality or physical-hardware timing.

## Regression tests

```sh
uv run --with numpy --with mido --with scipy python -B ensemble/suno2icon/test_toolchain.py -v
```

[Reference hashes](reference.json) come from the archived Pipe synthesis receipt and the QSB production outputs. The suite rebuilds both from MIDI, checks 45 artifacts and exercises a custom ZIP, tempo changes, repeated notes, invalid arrangements, damaged output and bad captures. The emulator commands above are the separate integration test.
