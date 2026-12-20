# The Pipe Says Who? · Music-responsive lab

[Movie](../build/groove/stage/build/capture/Pipe-Lab.mp4) · [Offline mixer](../build/groove/stage/build/capture/Pipe-Lab.html) · [First review](../lab/README.md#opening-review--first-pass)

Choose **Band stage**, **Chorus** and **Play**. Use **Lead**, **Trio** or **Voices** to follow the vocal parts. Select **Whole wall** and **Reset mix** to return to the ensemble. Solo the UV pair to watch the outfall. Click any screen to zoom. The recording shows the original guest performance. Muting a channel during playback affects only the sound.

## Two sources of movement

The six scene machines read their own QNX DMA position. The existing 23 chapters and MIDI attacks remain. The score compiler also measures root mean square intensity across each 200 ms interval of the lead voice, bass, drums and brass reference parts. It packs four 4-bit levels per picture into 1,652 bytes. A separate 826-byte table contains the backing vocal levels. Quantum C uses the levels for the singer's mouth, microphone light, gauge needle, horn, drum accents, river and movement of the operator. The moustached operator sings the lead. The female trio is a staging choice based on the listener’s description. Their mouth openings share one backing track, while their head and hand movements differ. This is amplitude animation at five pictures per second. There is no speech recognition or phoneme matching.

The ten instrument machines sample their own playing buffer. Each draws a 32-column peak envelope of one 50 ms block with aligned fills and changes its meter decay to half the difference per update. The level travels over ARCNET to the dedicated machinery, history and status nodes. The tank sight glasses show both senders independently. The status lamps keep the louder of the two readings in each batch. Outfall retains peak rails above current levels, with a short combined history underneath. The LEXICON still measures the application messages.

All displays are native, with one machine per cell. The host condenses the launch sequence, arranges active guest displays and mixes the ten recorded channels. This run uses the same score and new emulated DAC recordings. Boot captures and system images remain private.

## Reproduce

Use the [lab prerequisites](../lab/README.md), including the private development guest, disk copies, ten existing part banks and PCM references. Run from the ensemble directory with a fresh destination.

```sh
umask 077
mkdir -p build/groove/stage
cp build/lab/chapters.json build/groove/
python3 groove/score.py
cc -O2 -std=gnu89 -Wno-return-type -Wno-deprecated-non-prototype -Ibuild/groove -Igroove -I../icon/wrbg-pipe-release/qnx native/check.c -o build/groove/compare
python3 native/build.py "$SOCKET" --groove
python3 native/install.py "$BASE" build/groove/live.img --groove
cargo build --release --offline --locked --bin wall
(cd build/groove/stage && PIPE_LAB=1 PIPE_GRID=1 PIPE_METERS=1 ../../../target/release/wall "$ROM" ../live.img)
sh groove/proof.sh
```

Inspect commands.png and lex.png under build/groove before export. The checks read the performer receipts and compare all six sets of animation pixels against a separate build. The media checks decode the movie and mixer display and verify the embedded audio channels. The visual comparisons use the previous reviewed lab as the parent.

```sh
sh groove/export.sh
uv run --offline --with numpy --with scipy --with pillow python groove/measure.py
uv run --offline --with numpy --with pillow python groove/contact.py --before
uv run --offline --with numpy --with pillow python groove/contact.py
python3 groove/check_media.py
```

For a close look at the first chorus, compare 1:01 with 1:05. The trio enters around 1:02.6 and returns around 1:37 and 2:36. Each entrance has a one-frame lead and tail. The shared backing part drives the three mouths, so the three traces should agree. The pixel check identifies the jackets and lip heights without reading the cue table. It compares entrances to the backing PCM and mouth heights to the separately recorded ICON output. This catches a wrong vocal assignment even when the guest matches the reference renderer.

Set `H` to the local image coverage harness directory. After inspecting the contact sheets and browser captures, bind the review to both local files. The review requires the previous edition’s manifests. A hold awaits a human decision.

```sh
python3 groove/record.py
cd build/groove/stage/build/capture
for asset in film mixer; do
  python3 "$H/scripts/harness.py" "$asset.json" --json > "$asset-result.json"
done
```

## Local take results

All 4,956 native scene pages matched the comparison build. The 16 performers started within 329 microseconds of each other in emulator time. Across 764 visible lead poses, the correlation of opening height with vocal RMS moved from −0.252 to 0.984. The trio appeared in exactly 198 expected frames. Each mouth measured 0.978 against the common backing RMS. These are measurements of animation response, not listening scores.

Median delay from a music block to the aeration display fell from 394 to 154 ms. The longest observed delay there fell from 1,634 to 321 ms. The outfall display changed 208 times across 412 transitions, up from seven. See [motion data](../build/groove/stage/build/capture/motion.json) and [the chorus comparison](../build/groove/stage/build/capture/after.png).
