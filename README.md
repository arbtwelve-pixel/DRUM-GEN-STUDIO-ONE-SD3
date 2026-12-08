# DRUM GEN STUDIO ONE SD3

Studio One extension prototype: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five distinct variation takes.

## Features
- Onset-based beat tracker with refined odd-time / prog time-signature detection (5/4, 5/8, 7/4, 7/8, 9/4, 9/8, 11/4, 11/8, 13/8, 13/16, 15/16, 17/16, 19/16, 21/16, 23/16, 25/16, 27/16, 29/16, 31/16, 33/16, 35/16, 37/16, 39/16, 41/16, 43/16, 45/16, 47/16, 49/16, 51/16, 53/16, 55/16, 57/16, 59/16 etc. + common groupings)
- Authentic SD3 MIDI output (GM drum map, channel 10, proper note-on/off, velocity curves tuned for metal punch, micro-timing with accent-aware jitter, same-note collision handling, time-signature meta, track name)
- High variation diversity: Meshuggah-style chugs (incl. 4-over-3 / 13-style / polymetric / clockworks / rational), Tool-like odd backbeats and ghost-heavy, djent/polymetric, blasts-to-groove, ghost notes, fills, double-bass, ride/china/bell patterns, plus periphery, cascade, open-hat prog, tesseract, animals and more (160+ styles)
- Correct bar length for any numerator/denominator
- Pure-Python MIDI writer (no external deps beyond numpy/soundfile)
- Group-aware patterns: accents locked to group starts
- Adaptive onset threshold (~0.0055), stronger odd-meter scoring bias with distance weighting, expanded extreme odd + /4 candidates, two-pass tempo estimation with half-tempo avoidance for metal chugs, coarse-to-fine phase search

## Usage
```bash
pip install -r requirements.txt
python -m src.main --audio guitar.wav --variations 5 --bars 8 --out drum_takes
# or demo mode:
python -m src.main --meter 7/8 --tempo 140 --variations 5
```

Outputs `drum_takes_1.mid` … `drum_takes_5.mid` ready for Superior Drummer 3 / Studio One.

## Refinements (v21 - latest)
- Beat tracker: implemented full onset-based analysis with multi-band novelty (weighted high-band for chugs), adaptive threshold (~0.0055 + MAD), two-pass tempo with half-tempo avoidance for metal density, coarse-to-fine phase search, strong odd-meter scoring bias (up to ~2.4x for extreme), expanded candidates including 55/16–59/16, improved grouping suggestions for 5/7/9/11/13/15/17 etc., min-distance peak picking.
- Drum generator: expanded style pool (+ meshuggah_clockworks/rational/catch33, tool_schism/fear, periphery_reptile, tesseract_one, animals_as_leaders, car_bomb_poly, dillinger, polyphia/plini/intervals etc.), more unique thematic takes (50+), stronger group-locked accents, improved poly/4over3/13 handling, better bar-wise density/ghost modulation and style cycling for higher diversity while preserving thematic identity.
- SD3 MIDI: tighter punchy kick/snare velocity curves (1.48+22 / 1.38+18), controlled cymbal sustain (0.50), shorter triggerable kicks/snares (0.0038–0.010s), tighter ghosts/hats, reduced accent jitter for authentic metal tightness, note-aware noise.
- Five distinct high-diversity variation takes ready for SD3.
