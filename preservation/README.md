# Original comparison records

These files were recovered from the private ICON music archive. The measurements describe previous renders. They do not establish listening acceptance.

- [Eight chorus reports](choruses/) preserve the comparison order and measurements for each Pipe arrangement. Each filename matches its project under icon/. The initial [melody review](../icon/wrbg-pipe-lead/build/lead-provenance.json) is already archived.
- [First QSB trio metrics](qsb-trio-metrics.txt) are the output of [review.py](../icon/wrbg-qsb-trio/review.py). The first three groups compare the score against the Suno master, the Synth stem and the emulator. Within each row the three values are exact pitch agreement, octave-independent agreement and the fraction of empty lead ticks. The spectral peak can be a harmonic.
- [Music video skill](icon-music-video/SKILL.md) is the original bundled version. Its film.py and score.py are byte-identical to the [QSB helpers](../icon/wrbg-qsb/). Copy them into a scripts/ subdirectory beside SKILL.md to reconstruct the bundle.

The original SHA256SUMS covers the initial import. Check the additions from the repository root with `shasum -a 256 -c preservation/SHA256SUMS`.
