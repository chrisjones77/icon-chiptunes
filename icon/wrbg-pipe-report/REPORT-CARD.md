# The Pipe Says Who? · ICON2 robot band report card

**Keep the current robot band as the baseline.** The guest delivers the entire 2:45 score and responds to the trackball. The second chorus communicates the title most reliably. The strongest opportunities are consonant timing across the full vocal and a stage display that follows the DAC playhead closely enough to cue the singer.

[Listen to all three hooks](dist/three-hook-comparison.wav). Within each chorus the order is original recording, current ICON2, articulation trial. The reel moves through the first, second and final choruses. Each excerpt includes the lead-in and is RMS-matched for listening.

### Grades

A means the measured requirement passed. B means the core result is present with an important acceptance check open. C means the result is repeatable but only partly meets its purpose. D means the test exposed a material shortfall. Grades describe this emulator build.

| Dimension | Grade | Evidence |
|---|---|---|
| Native playback and controls | A | A complete guest pass delivered 3,304 ticks, 595 mandolin attacks, one alarm and zero underruns or faults. A separate control run exercised pause/resume, mute, seek, restart, trackball and clean worker exit. |
| Musical identity and band | B | The three strings retain their separate registers and the Suno full-band note grids. Pump, rim, brush and low pipe strikes retain their event timing. Instrument levels are 36% of the preceding full-band edition. A listener still needs to judge whether the mandolin and bass hold their places under the voice. |
| Title diction | C | Both recognizers recovered all four words in the second chorus. Both missed the complete phrase in the first and final choruses. Both recovered it in all three excerpts from the original recording. |
| Running lyric diction | D | On 37 reference words across the intro, bridge and outro, the current capture required 26 word edits with Whisper small.en and 31 with base.en. The same models required four and five edits respectively on the recording. This sample measures recognition difficulty across sections. |
| Stage timing | D | The bitmap clock showed only 60 distinct seconds across the scored interval. Against the independently aligned audio, median displayed lag was 4 s, the 95th percentile was 7 s and the maximum was 9 s. The clock was exactly decodable in 2,456 of 2,477 eligible frames. |
| Capture and headroom | A | The recording contains 2,520 video frames and guest DAC audio. A constant 4× recording gain produced a decoded peak of 0.675 full scale (−3.4 dBFS). |

### What the articulation trial established

The experimental disk changes only the 46,250-byte title sample bank. It emphasizes 1.2–5.4 kHz during consonant transitions and lifts quieter portions of each phrase, matching its RMS before the final signed-byte limit. MIDI pitch, sample count, band arrangement, guest binary and DAC rate are shared. The new disk passed filesystem and asset readback checks. Its guest completed the full pass with zero underruns and passed the control run. The decoded capture peaked at −3.2 dBFS.

| Title recovered in context | First | Second | Final |
|---|---|---|---|
| Original · both recognizers | Yes | Yes | Yes |
| Current robot · both recognizers | No | Yes | No |
| Brighter consonants · both recognizers | No | Yes | No |

The trial preserves the working second hook and gives no measured reason to replace the baseline. Differences in transcripts outside the edited title windows also occurred between captures. Treat small changes in word-error counts as measurement variability.

### How to push it further

1. **Give “pipe” a decisive ending.** Keep the vowel on its Suno note. Move a short closure and release for the final **p** immediately ahead of **says**, borrowing time from the preceding vowel. Tune the first occurrence, then apply the rule to the final occurrence without retuning. Compare all three in context with lyrics hidden. Aim for a listener to write down all four words on first play. Preserve the second hook as a regression check.
2. **Give the display a playback deadline.** Record the audio position when the renderer receives status and when it copies the clock to video memory. That distinguishes a stale position from a delayed draw. Refresh the small clock and cue regions before the character panels, and make the expensive panel redraws conditional on visible changes. Target a 95th-percentile clock lag of at most one displayed second while repeating the zero-underrun and control tests.
3. **Spend the next voice bytes on consonants shared across words.** Try a small bank of stop releases and fricative transitions on the intro and bridge, preserving MIDI-driven vowels. Reserve the outro for a held-out test. One second of dedicated title-style PCM costs 12,500 bytes at this DAC rate. Twelve reusable 60 ms transitions would cost about 9,000 bytes before indexing. Confirm guest allocation, alarm playback and complete transport runs before expanding the bank.
4. **Test the balance by ear before adding another voice.** Compare backing levels on the same sung phrase at matched overall loudness. Ask separately what words were sung and whether the listener can follow the mandolin and bass. This protects the musical character while improving speech recognition.

### Scope and reproduction

The excerpts were aligned independently to the first sounding note and the spoken alarm. Recognition used local Whisper base.en and small.en, English, beam size three, and no lyric prompt. The title test accepts sustained spellings such as “hoo” or “whoo” after “the pipe says.” The 37-word probe uses the source lyric and counts word insertions, deletions and substitutions. The original recording provides a control for recognition errors. The models share an architecture, and the score is sensitive to excerpt boundaries and normalization. Human listening and physical hardware remain open.

The clock check reads the actual pixel glyphs in the shipped MP4 against the guest font and compares them to whole seconds of aligned song time. It measures the displayed timestamp. The cause of the delay still needs instrumentation.

The comparison scripts, per-excerpt transcripts, score counts and guest receipts are in this report directory. [Trial capture](dist/articulation.mp4) · [Trial disk](dist/articulation.img) · [Original robot capture](../wrbg-pipe-robot/dist/WRBG-Pipe-Robot-Band.mp4)
