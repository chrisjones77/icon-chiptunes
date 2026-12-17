# R02 timing correction

The R01 cuts used editorial estimates. R02 uses local `faster-whisper small.en`
word/phrase onsets from the exact retained recording, reconciled with the
catalogue's section order. `asr-raw.json` preserves the uncorrected recognition
output, including misheard words. `lyrics-source.txt` preserves the catalogue
wording; the visuals use only short phrases. This is a timing aid, **not** a
completed human listening review or verified lyric transcript.

| Event | R01 visual cue | R02 cue | Basis |
| --- | ---: | ---: | --- |
| First sung intro | 0.00 s | 6.44 s | ASR `Pressure steady` onset; instrumental boot until then |
| First verse | 7.00 s | 17.52 s | ASR `At the river plant` onset |
| Thermos | 16.00 s | 21.42 s | ASR `The operator lifts his thermos` onset |
| Blue readings | 16.00 s | 23.96 s | ASR word `usually`, checked against source `unusually blue` |
| Pre-chorus question | 26.00 s | 31.02 s | ASR `How much room remains?` onset |
| Meter's self-check answer | 26.00 s | 35.70 s | ASR `The meter checked itself` onset |
| First overflow chorus | 34.00 s | 38.56 s | ASR `Buffer ...` onset in first chorus |
| Forty more | 42.00 s | 43.34 s | ASR `It's back again with 40 more` onset |
| First pipe question | 42.00 s | 47.64 s | ASR `The pipe says who?` onset |
| Night-shift verse | 51.00 s | 51.30 s | ASR `The night shift` onset |
| Cabinet | 60.00 s | 54.58 s | ASR `A field tech taps the cabinet` onset |
| Counter past 999 | 70.00 s | 61.30 s | ASR `... rolls past 999` onset |
| Restart reply | 78.00 s | 71.36 s | ASR `Please restart` onset |
| Second chorus | 85.00 s | 72.42 s | ASR repeated `Buffer ...` onset |
| Glitch break | 96.00 s | 85.92 s | ASR `One more reading` onset |
| Human bridge | 103.00 s | 91.88 s | ASR `There's a hand beside the panel` onset |
| Ask the late shift | 103.00 s | 97.28 s | ASR word `ask` in bridge |
| Visible limit | 113.00 s | 98.82 s | ASR `Write the limit` onset |
| Spoken capacity alarm | 124.00 s | 108.62 s | ASR `Queue capacity exceeded` onset |
| Backup verse | 132.00 s | 115.24 s | ASR `The backup waits` onset |
| Final chorus | 144.00 s | 131.98 s | ASR repeated `Buffer ...` onset |
| Check person and gauge | 144.00 s | 146.20 s | ASR `Check the person, check the gauge` onset |
| Outro question | 154.00 s | 147.88 s | ASR `Is it fixed?` onset |
| New reading | 160.00 s | 151.72 s | ASR `New reading` onset |
| Instrumental tail | not separated | 154.50 s | Last ASR vocal ends near 154.5 s; lyric text clears |

The timing table identifies the phrase boundaries used for cuts and in-scene
text changes. It does not claim exact phoneme synchronization. R02 retains the
complete 165.2-second soundtrack and ends at the same hard stop. The R01
export and kit remain unchanged in their sibling directory.
