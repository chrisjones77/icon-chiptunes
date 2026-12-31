# Honeygrit Connected · TK-101

Private, offline classroom pilot. The fictional storage tank follows the local HG-SIM-001 reference scenario. No HONEYGRIT source is executed or modified. No external connection, industrial protocol, physical equipment or production data is involved.

## Archive status · 31 December 2026

Parked as source and synthetic receipts only. The playable local bundle includes the movie, prepared assets and raw captures. Those files are deliberately absent here. The two JSONL files under reference/ record the historical runs. local-manifest.sha256 applies to the original private bundle, not this source checkout.

To restore on the original Mac, use River Keepers at a46096e9dedb054b177240a677d8093c1bbf7251 and the prerequisites below. Provide its prepared build/qnx-icon2/pumpart, the ACTION-enabled emulator, and your own compatible private media. Review lab.py first. It expects the stock disposable lab login. Run `python3 assets.py` from this directory before opening the launcher. To regenerate evidence, build the Swift clients as described below, run `python3 pilot.py capture`, then `mkdir -p check`, `python3 test_clean.py`, `python3 compare.py` and `python3 pilot.py movie`. These instructions apply only to the standalone prototype.

## Play on this Mac

Open **Play TK-101.command** in Finder. Allow roughly a minute for a private fileserver copy, compilation in Quantum C, ICON2 network boot and panel loading. Press Q or close the window to quit. If Finder opens an editor, run `./"Play TK-101.command"` from Terminal in this folder.

1. Click **Pump** or press **P** to switch the inlet on. Each **Step** or **S** advances exactly one simulated second. The flow animation shows the selected setting. Time between presses does not change storage.
2. The inlet supplies 30 litres each second. The town takes 10. How many seconds will take you from 800 to the high alarm at 900?
3. Stop the pump when the alarm lights. Step again. Can you clear the alarm without spilling water?
4. Press **R** to reset. Leave the pump on for 11 steps. Compare the high alarm, a full tank and an actual spill. Check the delivered and spilled amounts.

The first run in **TK-101.mp4** leaves the pump on. The second clears the alarm. The two views are labelled. Quack's blue panel is the actual ICON2 screen. The right view is a separate Metal render on the Mac. The plot, history and larger buttons are host-side aids.

## What is connected

- The local launcher sends horizontal trackball deltas and ACTION through the existing River Keepers emulator mapping. Either row of buttons works. Keyboard shortcuts in the Mac window use the same route. Each action waits for guest processing. This is a step experiment, not a free-running plant.
- Quantum C on the emulated ICON2 executes the whole-litre balance and alarm challenge, updates a 320 × 240 four-bit framebuffer, then submits the appropriate phrase to the ICON2 DAC using DMA. The screen's bottom-right diagnostic lamps encode level in tens of litres (7 bits), next pump command, spill latch, success, unmet demand and a marker. The bridge reads the actual screenshot and checks both those lamps and the visible gauge against an independent Python balance before rendering. A mismatch stops the session.
- The LEXICON serves QNX over emulated ARCNET. The GPU link is local framebuffer readback through icon-ci and a private pipe to Swift/Metal. It is not an ARCNET GPU node or a guest-accessible Metal driver. The shader ray marches a cutaway with animated water, pump, inlet, high beacon and spill. The shader illustrates states. It does not solve fluid dynamics.
- Guest audio uses three existing River Keepers phrases from qnx/icon2/pump_score.py. Pump on plays a roll, pump off changes chord and high water brings in Quack. The viewer and video trim initial quiet and apply 5× gain to the guest capture. The video holds each command for one or more seconds and interpolates visual changes. Its soundtrack is edited per action rather than recorded continuously.
- The original Rust submission remains separate. This is an independent translation of its documented fixed rates and challenge trace. The QNX display adds a latched spill and a reward for clearing the alarm. The pilot does not establish verification or deployment readiness of HONEYGRIT.

## Local reproduction

Requires the existing private Rel 2.11 ROM, River Keepers development disk, ACTION-enabled icon-cli and icon-ci paths in lab.py. No ROM, QNX disk, SDK or emulator included. The disposable disk is APFS-cloned under /tmp. The launcher expects Python 3 with Pillow, macOS Swift and a Metal device. Rebuilding the video also requires ffmpeg.

- `python3 assets.py` rebuilds the panel and audio from the local River Keepers pumpart and score. The Swift clients can be rebuilt with `swiftc Render.swift -o metalview` and `swiftc Window.swift -o window`.
- `python3 pilot.py test` checks the host reference, Metal frame, window hit regions and audio decoder using saved evidence.
- `python3 pilot.py exercise` tests the hidden Mac window's scripted recovery controls with a freshly compiled guest.
- `python3 pilot.py capture` replaces the 22 local evidence snapshots, audio chunks and JSONL trace. `python3 pilot.py movie` rebuilds TK-101.mp4 from that trace. Use a separate folder copy to preserve the original receipts.
- `python3 test_clean.py` repeats the emulator scenarios in check/. `python3 compare.py` verifies that both runs match except for minor audio capture amplitude differences.

The source of the tank description is the private HG-SIM-001 verification folder README. River Keepers supplies artwork, music and QNX hardware assembly. See [River Keepers](https://github.com/chrisjones77/river-keepers) and [Dan's emulator](https://github.com/danifunker/icon-emu).
