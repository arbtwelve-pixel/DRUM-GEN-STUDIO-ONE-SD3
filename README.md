# DRUM GEN STUDIO ONE SD3

Studio One extension prototype: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five distinct variation takes.

## Features
- Onset-based beat tracker with refined odd-time / prog time-signature detection (5/4, 5/8, 7/4, 7/8, 9/4, 9/8, 11/4, 11/8, 13/8, 13/16, 15/16, 17/16, 19/16, 21/16, 23/16, 25/16, 27/16, 29/16, 31/16, 33/16, 35/16, 37/16, 39/16, 41/16, 43/16, 45/16, 47/16, 49/16, 51/16, 53/16, 55/16, 57/16, 59/16, 61/16, 63/16, 65/16 etc. + common groupings)
- Authentic SD3 MIDI output (GM drum map, channel 10, proper note-on/off, velocity curves tuned for metal punch and SD3 layer bias, micro-timing with accent-locked jitter, same-note collision handling, time-signature meta, track name)
- High variation diversity: Meshuggah-style chugs (incl. 4-over-3 / 13-style / polymetric / clockworks / rational / nyquist / immutable / extreme / catch33 / obzen), Tool-like odd backbeats and ghost-heavy, djent/polymetric, blasts-to-groove, ghost notes, fills, double-bass, ride/china/bell patterns, plus periphery, cascade, open-hat prog, tesseract, animals, car bomb, dillinger, vildhjarta, hlb, monuments and more (260+ styles)
- Correct bar length for any numerator/denominator
- Pure-Python MIDI writer (no external deps beyond numpy/soundfile)
- Group-aware patterns: accents locked to group starts
- Adaptive onset threshold, stronger odd-meter scoring bias with multi-grouping awareness and distance weighting, expanded extreme odd + /4 candidates, two-pass tempo estimation with autocorrelation blend, density-aware half/double and metal-range soft bias, coarse-to-fine phase search with multi-grouping scoring

## Usage
```bash
pip install -r requirements.txt
python -m src.main --audio guitar.wav --variations 5 --bars 8 --out drum_takes
# or demo mode:
python -m src.main --meter 7/8 --tempo 140 --variations 5
```

Outputs `drum_takes_1.mid` … `drum_takes_5.mid` ready for Superior Drummer 3 / Studio One.

## Refinements (v48 - latest)
- Beat tracker: stronger classic odd bias (2.75 for 5/7/9/11/13), tighter adaptive threshold (1.42 MAD), higher-resolution phase search (260/240), multi-scale IOI clustering bonus for better meter discrimination, refined novelty weights (stronger low/high for denser chugs/attacks), improved density-aware penalties.
- Drum generator: wider density contrast (0.25-2.45), higher theme preference (0.96), denser polymetric/clockworks/nyquist layers (48/44/40 hits), more aggressive style cycling and density envelopes, expanded distinct personalities and extreme/thall variants for greater diversity while preserving take identities.
- SD3 MIDI: refined hard-layer punch on kicks/snares (1.55/1.42 with better caps), better soft ghost audibility (0.48 scale), tighter trigger durations (0.0075-0.0105) for clearer soft/med/hard separation, accent-locked zero microtiming, improved SD3 metal kit layer bias and punch.
- Five distinct high-diversity variation takes ready for Superior Drummer 3.
