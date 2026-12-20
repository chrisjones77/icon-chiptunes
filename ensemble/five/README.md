# 5-Bit ICON Video Wall

[Demo](../build/five/Five-Bit.mp4) · [Offline mixer](../build/five/Five-Bit.html) · [Behind the scenes](../build/five/Five-Bit-Syslog.mp4)

Choose **5-Bit title** and **Play**. Return to **Whole wall** if zoomed in. The **Bezels** switch reveals the uninterrupted picture. Use **Band stage** and **Chorus** for the singers.

## Edit list

- 0:00–0:12 · Condensed boot, login and public commands from the [band recording](../groove/README.md). The opening is silent.
- 0:12–0:24 · Separate native marquee take. Five-bit addresses light up in order, two beavers pick banjos, the title drops in and the river floods the wall. Audio reprises seconds 39–51 of the eight recorded instrumental channels with short fades. The two vocal tracks enter only in the complete song.
- 0:24–3:13 · Previous full performance, including its count-in, on the original common clock. No individual timing offsets. The mixer includes all ten channels on the same edited timeline.

The title is a separate run of 31 ICON2 workstations and a four-colour LEXICON. Each runs the same Quantum C executable with a different screen position. The rig sends one Return cue to the waiting programs. Each guest then advances on local QNX ticks. The song uses its own QNX network synchronization. Screen position 3 belongs to node 1. The five bits identify screen positions, independent of colour depth and network addresses.

The syslog cut adds an editorial panel below the native wall. It reconstructs events from snapshot statistics, the title capture clock, ARCNET counters and application receipts. Times on the left are movie times. Packet counters belong to their respective runs and include other traffic. Flip counts cover six scene nodes and fifteen plant nodes. The final receipt includes messages processed during the post-song flush. This is not an OS syslog dump. The ten meters show recorded channel levels after track gain.

## Local reproduction

Follow the [build guide](../BUILD.md) for private inputs, the band and the separate title run. The [verification record](verification.json) identifies the local exports by SHA-256. Generated playback files stay under the ignored build directory.

Export uses the existing private groove recording, FFmpeg, NumPy, Pillow, SciPy, macOS Menlo and a Playwright Python interpreter with Chrome (set BROWSER_PY). The recorder reads one RGB sample from the centre of each solid four-pixel square, 20 times a second. The audit compares one shared sample phase against an independent build of the artwork. Only the recorded dots feed the movie. The checker never supplies replacement pixels.
