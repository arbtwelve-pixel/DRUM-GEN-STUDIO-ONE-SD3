# DRUM GEN STUDIO ONE SD3

Studio One extension prototype: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five distinct variation takes.

## Features
- Onset-based beat tracker with refined odd-time / prog time-signature detection (5/4, 5/8, 7/4, 7/8, 9/4, 9/8, 11/4, 11/8, 13/8, 13/16, 15/16, 17/16, 19/16, 21/16, 23/16, 25/16, 27/16, 29/16, 31/16, 33/16, 35/16, 37/16, 39/16 etc. + common groupings)
- Authentic SD3 MIDI output (GM drum map, channel 10, proper note-on/off, velocity curves tuned for metal punch, micro-timing with accent-aware jitter, same-note collision handling, time-signature meta, track name)
- High variation diversity: Meshuggah-style chugs (incl. 4-over-3 / 13-style / polymetric), Tool-like odd backbeats and ghost-heavy, djent/polymetric, blasts-to-groove, ghost notes, fills, double-bass, ride/china/bell patterns, plus periphery, cascade, open-hat prog and more (32 styles)
- Correct bar length for any numerator/denominator
- Pure-Python MIDI writer (no external deps beyond numpy/soundfile)
- Group-aware patterns: accents locked to group starts
- Adaptive onset threshold (~0.025), stronger odd-meter scoring bias with distance weighting, expanded extreme odd + /4 candidates, two-pass tempo estimation

## Usage
```bash
pip install -r requirements.txt
python -m src.main --audio guitar.wav --variations 5 --bars 8 --out drum_takes
# or demo mode:
python -m src.main --meter 7/8 --tempo 140 --variations 5
```

Outputs `drum_takes_1.mid` … `drum_takes_5.mid` ready for Superior Drummer 3 / Studio One.

## Refinements (v6 - latest)
- Beat tracker: lower adaptive threshold (0.025), distance-weighted group-start scoring, expanded candidates (9/4, 11/4, 13/8, 15/8, 39/16 etc.), stronger odd/prog bias, more groupings
- Drum generator: 32 styles (added tool_5_4_back, meshuggah_13chug, blast_china, ghost_ride_poly, tom_odd_fill, open_ride_odd, double_ghost), wider velocity scaling, higher ghost/fill boost chance, hat density drops, light per-event timing nudges for diversity
- SD3 MIDI: tighter micro-timing (less on kicks/snares), refined metal velocity curves, articulation-aware durations (longer cymbals, shorter hats/ghosts), track name meta, same-note collision handling
- Five distinct variation takes with diverse themes, dynamics, ghost densities, and style shifts
