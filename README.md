# DRUM GEN STUDIO ONE SD3

Studio One extension prototype: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five distinct variation takes.

## Features
- Onset-based beat tracker with refined odd-time / prog time-signature detection (5/4, 5/8, 7/4, 7/8, 9/8, 11/8, 13/16, 15/16, 17/16, 19/16, 21/16, 23/16, 25/16, 27/16, 29/16, 31/16, 33/16, 35/16, 37/16 etc. + common groupings)
- Authentic SD3 MIDI output (GM drum map, channel 10, proper note-on/off, velocity curves tuned for metal punch, micro-timing with accent-aware jitter, same-note collision handling, time-signature meta)
- High variation diversity: Meshuggah-style chugs (incl. 4-over-3 / polymetric), Tool-like odd backbeats and ghost-heavy, djent/polymetric, blasts-to-groove, ghost notes, fills, double-bass, ride/china/bell patterns, plus periphery, cascade, open-hat prog and more (25 styles)
- Correct bar length for any numerator/denominator
- Pure-Python MIDI writer (no external deps beyond numpy/soundfile)
- Group-aware patterns: accents locked to group starts
- Adaptive onset threshold (~0.028), stronger odd-meter scoring bias, expanded extreme odd + /4 candidates, two-pass tempo estimation

## Usage
```bash
pip install -r requirements.txt
python -m src.main --audio guitar.wav --variations 5 --bars 8 --out drum_takes
# or demo mode:
python -m src.main --meter 7/8 --tempo 140 --variations 5
```

Outputs `drum_takes_1.mid` … `drum_takes_5.mid` ready for Superior Drummer 3 / Studio One.

## Refinements (v5 - latest)
- Beat tracker: multi-scale energy novelty, adaptive threshold, two-pass IOI histogram+median tempo, expanded candidates (/4 odds + more /8), stronger group-start phase scoring with odd/prog bias
- Drum generator: 25 styles with group-aware accents, density/ghost/fill modulation, per-take velocity scaling + ghost boost + fill emphasis + hat density variation for greater diversity
- SD3 MIDI: pure-Python SMF writer, channel 10, accent-aware micro-timing, metal velocity curves (accent boost / ghost compression), articulation-aware durations, same-note collision handling, time-signature meta event
- Five distinct variation takes with diverse themes, dynamics, ghost densities, and style shifts
