# DRUM GEN STUDIO ONE SD3

Studio One extension prototype: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five distinct variation takes.

## Features
- Onset-based beat tracker with refined odd-time / prog time-signature detection (5/8, 7/8, 9/8, 11/8, 13/16, 15/16, 17/16, 29/16, 31/16, 33/16, 35/16, 37/16 etc. + common groupings)
- Authentic SD3 MIDI output (GM drum map, channel 10, proper note-on/off, velocity curves tuned for metal punch, micro-timing ±8 ticks, same-note collision handling)
- High variation diversity: Meshuggah-style chugs (incl. 4-over-3), Tool-like odd backbeats and ghost-heavy, djent/polymetric, blasts-to-groove, ghost notes, fills, double-bass, ride/china/bell patterns, plus polymetric overlays, cascade fills, periphery/meshuggah-ghost/tool-ride/double-bass-odd/5-over-4, meshuggah_4over3, tool_ghost_ride, periphery_poly, blast_odd, ride_bell_prog and more (20 styles)
- Correct bar length for any numerator/denominator
- Pure-Python MIDI writer (no external deps beyond numpy/soundfile)
- Group-aware patterns: accents locked to group starts
- Adaptive onset threshold (~0.032), stronger odd-meter scoring bias, expanded extreme odd candidates

## Usage
```bash
pip install -r requirements.txt
python -m src.main --audio guitar.wav --variations 5 --bars 8 --out drum_takes
# or demo mode:
python -m src.main --meter 7/8 --tempo 140 --variations 5
```

Outputs `drum_takes_1.mid` … `drum_takes_5.mid` ready for Superior Drummer 3 / Studio One.

## Refinements (v4 - latest)
- Beat tracker: fully implemented energy-novelty onset detection, adaptive threshold, IOI histogram tempo, extensive odd-meter candidate search with group-start phase scoring and odd bias
- Drum generator: 20 styles with group-aware accents, density/ghost/fill modulation, per-take velocity scaling + ghost boost + fill emphasis for greater variation diversity
- SD3 MIDI: pure-Python SMF writer, channel 10, micro-timing, metal velocity curves (accent boost / ghost compression), articulation-aware durations, same-note collision handling
- Five distinct variation takes with diverse themes, dynamics, ghost densities, and style shifts
