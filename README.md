# ICON Chiptunes

WRBG music experiments for the Unisys ICON and ICON2 running QNX 2. This private archive preserves the original 22 project snapshots from development with [Dani Sarfati’s ICON emulator](https://github.com/danifunker/icon-emu/tree/ad760e3745108466fcd60542456c95bbdeeffa80). The commits group the imported projects by subject. The individual folders preserve intermediate versions.

## Start here

| Project | What to explore |
|---|---|
| [Bionic Beaver Blistering Bluegrass Beats](beavers/) | Host-rendered original instrumentals, pixel stage generators and QA records. |
| [Leave the Light On · Christmas Wall](ensemble/christmas/) | Twelve QNX workstations share one recording over eleven DAC handoffs. Includes the cabinet, clean grid and backstage cut. |
| [suno2icon](ensemble/suno2icon/) | Arrange MIDI, recordings and speech for mixed ICON hardware, capture native QNX performances and [compare them offline](ensemble/suno2icon/V2.md). |
| [Quantize Something Blue · 5-Bit Wall](ensemble/qsb/) | Nine MIDI-driven ICON2 synthesizers, a 32-screen panorama, offline mixer, reconstructed syslog and phone editions. |
| [5-Bit ICON Video Wall](ensemble/five/) | [31 ICON2s and one LEXICON](ensemble/lab/), native marquee, ten-channel offline mixer and diagnostic cut. See the [build guide](ensemble/BUILD.md) and [verification record](ensemble/five/verification.json). |
| [The Pipe Says Who?](icon/wrbg-pipe-release/) | ICON2 release visuals, [robot vocals](icon/wrbg-pipe-robot/), [Suno band](icon/wrbg-pipe-suno/), [report card](icon/wrbg-pipe-report/REPORT-CARD.md) and the [original ICON version](icon/wrbg-pipe/) |
| [Quantize Something Blue](icon/wrbg-qsb/) | Instrumental remix, [phrase recovery](icon/wrbg-qsb-continuity/) and the [three-stem streaming player](icon/wrbg-qsb-sampled/) |
| [ICON2 MIDI sampler](icon/wrbg-qsb-sampler/) | [Native mixer](icon/wrbg-qsb-sampler/qnx/audio.c), [sample extraction](icon/wrbg-qsb-sampler/banks.py), [arranged MIDI](icon/wrbg-qsb-sampler/dist/QSB-Sampler.mid) and [emulator checks](icon/wrbg-qsb-sampler/build/verification.json) |

The sampler plays 36 pitched samples at 12,500 Hz. The guest reads note, retrigger and velocity data compiled from MIDI. The three instrument banks occupy 135,000 bytes. The streamed edition uses a different playback engine.

## Verify and rebuild

Run `shasum -a 256 -c SHA256SUMS` from a fresh checkout to check the imported project files. The receipts describe the original emulator runs. Hardware tests and listening approval are separate.

The ensemble builds beside a sibling emulator checkout. Its [instructions](ensemble/BUILD.md) cover the current performance and the private inputs needed to render it. The commands below apply to the original snapshots.

The original scripts expect the emulator's directory structure. To stage the projects without touching an existing checkout, run these commands from the repository root with an unused destination.

```sh
set -e
dest=../icon-chiptunes-lab
git clone https://github.com/danifunker/icon-emu.git "$dest"
git -C "$dest" checkout --detach ad760e3745108466fcd60542456c95bbdeeffa80
git archive HEAD icon | tar -x -C "$dest"
(cd "$dest" && cargo build --release --bin icon-cli --bin icon-ci)
```

Follow the project README in that lab. Keep sibling projects together. Historical instructions sometimes assume a local release bundle. Compile the guest programs first and supply your own compatible ROMs, QNX media, private base disks and Quantum C tools. Some builds also require earlier project disk images, external music tools or the original film masters. Check each script’s paths before running it. Use separate writable disk copies for testing.

## Archive boundaries

The project folders contain source, musical inputs, selected prepared banks, score tables, picture data and test records. The archive excludes system disks, ROMs, compiler and guest executables, caches, full renders and raw emulator captures. Selected files in ignored build and dist directories are tracked explicitly. Preserve the music and third-party notices. The [emulator license](EMULATOR-LICENSE.txt) applies to emulator-derived code. Keep source recordings and stems private.

[Preserved chorus reports, melody analysis and original conversion skill](preservation/)
