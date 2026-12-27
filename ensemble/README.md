# The Pipe Says Who? • Local ICON ensembles

The [ICON choir](choir/README.md) pairs four singing original ICONs with 27 ICON2s and one LEXICON. The [full show](build/encore/Pipe-Choir.mp4) opens with the network boot and a 32-screen animated marquee. In the [offline mixer](build/encore/Pipe-Choir.html), select **5-Bit title** or jump to **Concert**. The [behind-the-scenes cut](build/encore/Pipe-Choir-Syslog.mp4) follows the speech chips, instrument scores and ARCNET activity. The [concert-only cut](build/choir/Pipe-Choir.mp4) is also available.

The [oscillator edition](synth/README.md) synthesizes all ten MIDI parts in native QNX code, including wordless lead and harmony voices. It needs no recorded audio inputs.

See the [build and verification guide](BUILD.md) and the [public ICON Music Video skill](https://github.com/chrisjones77/skills/tree/main/icon-music-video). Movie, mixer and receipt links under `build/` refer to private, locally generated files.

The [Christmas Wall](christmas/) uses twelve ICON2s and a LEXICON for *Leave the Light On*. Its backstage cut follows the ARCNET start and eleven audio handoffs.

Start with the [5-Bit ICON Video Wall and syslog cut](five/README.md), watch the [music-responsive performance](groove/README.md) or compare the [original 32-monitor lab](lab/README.md). Thirty-one ICON2 workstations and one LEXICON each drive a single screen. Click ARCNET Top in the mixer to see the five reporting nodes on the server.

The [21-workstation treatment train](train/README.md) uses auxiliary video pages. Five dedicated ICON2s receive live readings from ten musicians, alongside the six animation screens and the LEXICON.

Earlier versions include the [8 × 4 control room](grid/README.md) to watch the LEXICON and workstations boot, log in and play. Open the [16-screen control room](plant/README.md) for the full performance with instrument panels and an interactive treatment train. See the [QNX procedural stage](native/README.md) for the six-screen performance drawn from the R02 production notes. See also the [ten-player MIDI ensemble](ten/README.md) and the [six-screen wall with sixteen ICON2s](wall/README.md).

## Original quartet

Open [the mixer](build/arcnet/ARCNET-Mixer.html) in Chrome and press **Play**. Try soloing the guitar and bass together, then **Reset mix** and jump to **Alarm**. The transport and faders control the recorded take. The four guest screens are video. [MP4](build/arcnet/ARCNET-Ensemble.mp4) and [24-bit WAV](build/arcnet/ARCNET-Ensemble.wav) are also available after rendering.

This uses the Turning Machine idea of one score with independently selectable parts. Dan's unmodified icon-emu core runs one LEXICON and four network-booted ICON2 Video workstations on a private emulated ARCNET. Each guest runs a role of the same Quantum C player under QNX. No network service, cloud relay or premixed source recording is required.

| Node | Part | Screen |
| --- | --- | --- |
| 24 | Robot voice, title and alarm | Original SCADA film |
| 25 | Mandolin | Cyan score |
| 26 | Guitar | Pink harmony |
| 27 | Bass and percussion samples | Amber bass line |

## Guest synchronization

The recorder boots four independent ICON2 guests under QNX 2 on one LEXICON. Only node 24 gets the Space key. Nodes 25–27 send their part numbers to the WRBGBAND service on 24 using QNX name lookup, virtual circuits and Send/Receive/Reply. The audio tasks prime four score slots first. The bandleader holds the three ready requests until everyone is present.

Each audio task counts silent DMA transfers at 12,500 Hz. Node 24 serves six timestamp requests per player in turn. Each follower uses the shortest round trip to estimate the leader clock at the midpoint, then waits for a final group release. All four aim for leader sample 6000, 480 ms into its count-in. The guest switches to its primed music ring locally. The assembly rewind keeps the mirrored ring's source and count together across a 64 KiB boundary. See [sync.c](sync.c) and [rewind.a](rewind.a).

Synchronization covers the initial launch. Local controls after that are independent. There is no ongoing clock correction, network retransmission protocol at the application layer or guarantee on physical hardware. Dan's emulator steps the machines on one virtual timeline. It models ARCNET delivery with a short delay and no physical token rotation.

The recorder reads sound control every 100 CPU cycles (about 14 µs) around launch. It distinguishes silent count-in (1) from playback (9). The four raw 22,050 Hz streams begin together before the cue. The stereo mix uses only channel balance and common gain. All channels retain their original leading silence, duration and rate. The browser plays the four FLACs from the same offset, with no per-channel timing adjustments.

## Replay from a prepared private disk

Run from this directory. Requires a sibling icon-emu checkout (tested at ad760e3), Rust with cached dependencies, FFmpeg with libx264, Python and NumPy. Set QNX_USER and QNX_PASS privately in the environment for the guest login. Set ROM to the local Release 2.11 combined ROM path. Preserve any wanted previous captures first, as the renderer reuses build filenames.

```sh
cargo build --release --offline --locked
target/release/pipe-ensemble "$ROM" build/arcnet-show.img
uv run --offline --with numpy python mix.py
```

## Rebuild the guest

Use a fresh private build directory with mode 700. Keep ROMs, QNX media, SDK, captures and credentials local. Start with an independent copy of a bootable 1 MiB development image with Quantum C, the hardware library dependencies and no existing /pipe directory. Here the source was the local River Keepers ICON2 development boot image. Never compile against the source disk itself.

```sh
umask 077
mkdir -p build
test ! -e build/dev.img && cp "$DEV_SOURCE" build/dev.img || exit 1
tools="$PWD/../../icon-emu/target/release"
dir=$(mktemp -d)
"$tools/icon-cli" serve --socket "$dir/ci" --rom "$ROM" --hd build/dev.img --ram-kb 1024 --workstations 0 &
server=$!
# Once the socket is ready, use the configured private guest login.
"$tools/icon-ci" --socket "$dir/ci" power 0
"$tools/icon-ci" --socket "$dir/ci" login 0
python3 prepare.py --socket "$dir/ci" --icon-ci "$tools/icon-ci"
kill "$server"
wait "$server" || true
python3 install.py build/dev.img build/arcnet-show.img
```

prepare.py stages the archived wrbg-pipe-release sources, checks each edit site and adds panel.c, sync.c and rewind.a. install.py creates a new disk exclusively and verifies all 37 files including wrbg-pipe-robot banks and the 25 movie banks by readback. Both images remain private. Run the replay commands above after installation.

## Verification

The music take and a separate four-second cold-boot probe both observed playback starts at 761214, 761174, 761187 and 761187 µs after the key. The measured spread was 40 µs. The old simultaneous keyboard take had about 32 ms spread and is retained in build/Pipe-Mixer.html. Run with PROBE=1 for a short handshake test under build/probe. The full take completed all 3,304 ticks on each node, with two late polls on the singer, zero underruns and zero guest faults. Each follower reported a best round trip of 72 samples (5.76 ms). The 31 ms spread in DAC disable times reflects separately polled shutdown after the final rendered block.

For an in-song test, rebuild the guest with prepare.py --calibration, then install to a separate new image. Run the recorder from a different empty working directory so the music capture stays intact. Run measure.py with that directory's build/arcnet path using NumPy. The instrumented binary renders each part and replaces a slot with a shared 32-sample pulse every 200 ticks and at tick 3300. Never use this image for the music mix.

The 18 measured pulses from 0 to 165 seconds differed by four or five output samples across the quartet (0.181–0.227 ms). These are separate test measurements. They do not imply every note of the music take was measured. The earlier C rewind peaked at 1.270 ms in the same test.

Local evidence includes the [music receipt](build/arcnet/receipt.txt), [mix settings](build/arcnet/mix.json), [repeat launch](build/arcnet/repeat.txt), [48 application packets](build/arcnet/handshake.log), [diagnostic receipt](build/arcnet/calibration.txt) and [raw pulse indices](build/arcnet/pulses.json). Keep full network logs private as they can contain guest data. mix.py checks part counts, launch spread, completion, the alarm solo and decoded AAC peak and duration. Keep Python assertions enabled.
