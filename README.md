# DRUM GEN STUDIO ONE SD3

Studio One extension prototype: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five distinct variation takes.

## Features
- Onset-based beat tracker with refined odd-time / prog time-signature detection (5/4, 5/8, 7/4, 7/8, 9/4, 9/8, 11/4, 11/8, 13/8, 13/16, 15/16, 17/16, 19/16, 21/16, 23/16, 25/16, 27/16, 29/16, 31/16, 33/16, 35/16, 37/16, 39/16 etc. + common groupings)
- Authentic SD3 MIDI output (GM drum map, channel 10, proper note-on/off, velocity curves tuned for metal punch, micro-timing with accent-aware jitter, same-note collision handling, time-signature meta, track name)
- High variation diversity: Meshuggah-style chugs (incl. 4-over-3 / 13-style / polymetric), Tool-like odd backbeats and ghost-heavy, djent/polymetric, blasts-to-groove, ghost notes, fills, double-bass, ride/china/bell patterns, plus periphery, cascade, open-hat prog and more (50+ styles)
- Correct bar length for any numerator/denominator
- Pure-Python MIDI writer (no external deps beyond numpy/soundfile)
- Group-aware patterns: accents locked to group starts
- Adaptive onset threshold (~0.018), stronger odd-meter scoring bias with distance weighting, expanded extreme odd + /4 candidates, two-pass tempo estimation with half-tempo avoidance for metal chugs

## Usage
```bash
pip install -r requirements.txt
python -m src.main --audio guitar.wav --variations 5 --bars 8 --out drum_takes
# or demo mode:
python -m src.main --meter 7/8 --tempo 140 --variations 5
```

Outputs `drum_takes_1.mid` … `drum_takes_5.mid` ready for Superior Drummer 3 / Studio One.

## Refinements (v10 - latest)
- Beat tracker: circular distance scoring for group starts, higher phase resolution (64), tighter window (0.28 unit), stronger odd/prog bias (esp. extreme /16), expanded candidates (incl. 5/16 7/16 11/16), adaptive threshold lowered to 0.018, refined half-tempo avoidance for metal chugs
- Drum generator: expanded to ~68 styles (added tool_poly_ghost, meshuggah_open_chug, blast_ghost_ride, periphery_china, odd_cascade_poly, double_open_prog, ghost_china_odd, ride_bell_poly, seven_chug_ghost, eleven_poly, tool_open_ride, meshuggah_sidestick_poly, blast_to_odd_groove, tom_ride_fill, open_ghost_china, polymetric_11over4); higher diversity via unused-style preference, wider velocity scale, more boosts (ghost/fill/china/accent), increased density modulation
- SD3 MIDI: punchier kick/snare velocity curves, longer cymbal sustain, tighter ghost/hat durations, reduced jitter on non-accents, improved humanization
- Five distinct variation takes with diverse themes, dynamics, ghost densities, density variation, and style shifts
