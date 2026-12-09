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

## Refinements (v35 - latest)
- Beat tracker: refined odd-meter bias (capped growth 1.75+ with length penalty for bars >4.5 beats, reduced extreme /16 preference), improved multi-grouping candidates for 15-23, balanced phase search resolution (120/100), relative confidence calibration for more reliable prog time-signature detection on dense chugs without over-biasing extreme meters.
- Drum generator: expanded style pool and themes with additional extreme variants, moderated density/ghost ranges (0.18-2.20 / 0.08-2.50) and slightly higher style cycling (0.22 threshold) with unique per-take seeds and stronger bar-wise envelopes for expanded variation diversity while preserving group-locked accents and phrase fills.
- SD3 MIDI: refined velocity curves (kick 1.42+18, snare 1.35+16, crash/china 1.22+12) for better hard-layer bias with improved soft/med/hard separation (soft <40, hard >100) and reduced clipping, more reliable durations for kicks/snares (0.006-0.018), tighter ghosts/hats, improved note-off collision handling for more authentic SD3 metal kit triggering.
- Five distinct high-diversity variation takes ready for SD3.
