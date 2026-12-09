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

## Refinements (v34 - latest)
- Beat tracker: refined multi-band novelty weights (0.70/0.12/0.15/0.88/0.72) and adaptive threshold (base 0.0020, MAD 1.68) for denser chug/attack, tighter min-distance (0.40 factor), higher-resolution coarse-to-fine phase search (160/140 steps), stronger capped odd-meter bias (1.92+ with expanded classic/extreme odds including 61/63/65 boost and 1.72 /8-/16 factor), improved grouping weighting and relative confidence scaling (vs 4/4 baseline) for better extreme prog time-signature detection. Added 63/16 and 65/16 candidates.
- Drum generator: expanded style pool and themes (meshuggah_catch33_extreme, tool_lateralus_extreme_ghost, periphery_thall_nyquist, car_bomb_extreme, djent_thall_lock and more extremes), wider density/ghost modulation ranges (0.12-2.40 / 0.05-2.80) and higher style cycling rate (0.18 threshold) with unique per-take seeds and stronger bar-wise envelopes for expanded variation diversity while preserving group-locked accents and phrase fills.
- SD3 MIDI: refined velocity curves (kick 1.55+24, snare 1.42+20, crash/china 1.28+16) for punchier hard-layer bias with better soft/med/hard separation (soft <42, hard >105) and controlled clipping, zero-jitter on strong accents, more reliable shorter durations for kicks/snares/ghosts/hats (0.0035-0.009 etc.), improved soft-ghost separation and note-off collision handling for more authentic SD3 metal kit triggering.
- Five distinct high-diversity variation takes ready for SD3.
