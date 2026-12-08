# DRUM GEN STUDIO ONE SD3

Studio One extension prototype: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five distinct variation takes.

## Features
- Onset-based beat tracker with refined odd-time / prog time-signature detection (5/4, 5/8, 7/4, 7/8, 9/4, 9/8, 11/4, 11/8, 13/8, 13/16, 15/16, 17/16, 19/16, 21/16, 23/16, 25/16, 27/16, 29/16, 31/16, 33/16, 35/16, 37/16, 39/16, 41/16, 43/16, 45/16, 47/16, 49/16, 51/16, 53/16, 55/16, 57/16, 59/16 etc. + common groupings)
- Authentic SD3 MIDI output (GM drum map, channel 10, proper note-on/off, velocity curves tuned for metal punch and SD3 layer bias, micro-timing with accent-locked jitter, same-note collision handling, time-signature meta, track name)
- High variation diversity: Meshuggah-style chugs (incl. 4-over-3 / 13-style / polymetric / clockworks / rational / nyquist), Tool-like odd backbeats and ghost-heavy, djent/polymetric, blasts-to-groove, ghost notes, fills, double-bass, ride/china/bell patterns, plus periphery, cascade, open-hat prog, tesseract, animals, car bomb, dillinger and more (180+ styles)
- Correct bar length for any numerator/denominator
- Pure-Python MIDI writer (no external deps beyond numpy/soundfile)
- Group-aware patterns: accents locked to group starts
- Adaptive onset threshold, stronger odd-meter scoring bias with multi-grouping awareness and distance weighting, expanded extreme odd + /4 candidates, two-pass tempo estimation with density-aware half/double and metal-range soft bias, coarse-to-fine phase search with multi-grouping scoring

## Usage
```bash
pip install -r requirements.txt
python -m src.main --audio guitar.wav --variations 5 --bars 8 --out drum_takes
# or demo mode:
python -m src.main --meter 7/8 --tempo 140 --variations 5
```

Outputs `drum_takes_1.mid` … `drum_takes_5.mid` ready for Superior Drummer 3 / Studio One.

## Refinements (v24 - latest)
- Beat tracker: multi-band novelty with 5 bands and stronger high/low weights for denser chug/attack detection, tighter adaptive threshold and min-distance, improved median+histogram tempo with better density-aware half/double and soft metal bias, multi-grouping scoring (tests more groupings per meter including complex odds), finer coarse-to-fine phase (40/32 steps), stronger odd bias and grouping bonus for better prog meter detection.
- Drum generator: expanded style pool and themes (obzen_lock, aenima, marigold_odd, clock, rational etc.), tighter grid and group-locked accents, dedicated polymetric/clockworks/car-bomb layers with higher density, higher bar-to-bar style cycling + density/ghost envelopes, phrase-aware fills (every 4 bars + random), improved off-group ghost placement for greater variation diversity while preserving thematic identity.
- SD3 MIDI: refined velocity curves (kick 1.42+18, snare 1.32+16) for punch with better hard/med/soft layer separation and less clipping, near-zero jitter on accents/kicks/snares, tighter controlled durations, refined note-off collision handling, subtle note-aware humanization.
- Five distinct high-diversity variation takes ready for SD3.
