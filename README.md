# DRUM GEN STUDIO ONE SD3

Studio One extension prototype: guitar audio in â beat-tracked odd-time prog/metal drum generation â Superior Drummer 3 MIDI bridge.

Generates five distinct variation takes.

## Features
- Onset-based beat tracker with refined odd-time / prog time-signature detection (5/4, 5/8, 7/4, 7/8, 9/4, 9/8, 11/4, 11/8, 13/8, 13/16, 15/16, 17/16, 19/16, 21/16, 23/16, 25/16, 27/16, 29/16, 31/16, 33/16, 35/16, 37/16, 39/16, 41/16 etc. + common groupings)
- Authentic SD3 MIDI output (GM drum map, channel 10, proper note-on/off, velocity curves tuned for metal punch, micro-timing with accent-aware jitter, same-note collision handling, time-signature meta, track name)
- High variation diversity: Meshuggah-style chugs (incl. 4-over-3 / 13-style / polymetric), Tool-like odd backbeats and ghost-heavy, djent/polymetric, blasts-to-groove, ghost notes, fills, double-bass, ride/china/bell patterns, plus periphery, cascade, open-hat prog and more (120+ styles)
- Correct bar length for any numerator/denominator
- Pure-Python MIDI writer (no external deps beyond numpy/soundfile)
- Group-aware patterns: accents locked to group starts
- Adaptive onset threshold (~0.007), stronger odd-meter scoring bias with distance weighting, expanded extreme odd + /4 candidates, two-pass tempo estimation with half-tempo avoidance for metal chugs, higher phase resolution (360)

## Usage
```bash
pip install -r requirements.txt
python -m src.main --audio guitar.wav --variations 5 --bars 8 --out drum_takes
# or demo mode:
python -m src.main --meter 7/8 --tempo 140 --variations 5
```

Outputs `drum_takes_1.mid` â¦ `drum_takes_5.mid` ready for Superior Drummer 3 / Studio One.

## Refinements (v17 - latest)
- Beat tracker: even tighter phase window (0.09) and higher phase resolution (360), stronger IOI consistency bonus (0.48 weight), increased odd/prog bias for extreme meters (up to 2.05 * 1.85), improved multi-band novelty weighting (higher high-band for chugs) and adaptive threshold (base 0.007) for denser chug detection, tighter min_dist, added 43/16 45/16 and more candidates, better half-tempo avoidance
- Drum generator: further expanded style pool (added meshuggah_chug_poly, tool_odd_ghost, djent_open, periphery_poly, blast_double, cascade_poly, open_hat_ghost, math_odd_fill, double_bass_odd etc.) and unique handlers, even stronger group-locked accents (higher base vel 118+), more Meshuggah/Tool/djent/blast/double-bass/math-rock/cascade/open-hat/periphery styles, improved bar-wise density and ghost modulation, 24 themed high-diversity takes with better thematic consistency and style cycling, more musical ghost placement avoiding accent clashes
- SD3 MIDI: punchier kick/snare velocity curves (higher multipliers + offsets up to 1.42 + 20), tighter ghost/hat durations and velocities, controlled cymbal sustain (0.55), reduced jitter on accents for tighter metal feel (0 ticks on strong), note-aware noise (less on kicks/snares), shorter punchy kicks/snares (0.0028s)
- Five distinct variation takes with diverse themes, dynamics, ghost densities, density variation, and style shifts
