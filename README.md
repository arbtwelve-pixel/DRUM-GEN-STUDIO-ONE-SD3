# DRUM GEN STUDIO ONE SD3

Studio One extension prototype: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five distinct variation takes.

## Features
- Onset-based beat tracker with refined odd-time / prog time-signature detection (5/8, 7/8, 9/8, 11/8, 13/16, 15/16, 17/16, 29/16, 31/16, etc. + common groupings)
- Authentic SD3 MIDI output (GM drum map, channel 10, proper note-on/off, velocity curves tuned for metal punch)
- High variation diversity: Meshuggah-style chugs (incl. 4-over-3), Tool-like odd backbeats and ghost-heavy, djent/polymetric, blasts-to-groove, ghost notes, fills, double-bass, ride/china/bell patterns, plus polymetric overlays, cascade fills, and new periphery/meshuggah-ghost/tool-ride/double-bass-odd/5-over-4 styles
- Correct bar length for any numerator/denominator
- Pure-Python MIDI writer (no external deps beyond numpy/soundfile)

## Usage
```bash
pip install -r requirements.txt
python -m src.main --audio guitar.wav --variations 5 --bars 8 --out drum_takes
# or demo mode:
python -m src.main --meter 7/8 --tempo 140 --variations 5
```

Outputs `drum_takes_1.mid` … `drum_takes_5.mid` ready for Superior Drummer 3 / Studio One.

## Refinements (v2 - latest)
- Beat tracker: adaptive onset threshold (base 0.042, density-aware), stronger multi-scale residual flux, expanded extreme odd candidates (incl. 33/16), tighter phase windows, improved density model for chug/poly riffs, enhanced group-start priority and odd-meter scoring for more reliable prog time-signature detection
- Drum generator: expanded to 25 styles (added periphery_odd, meshuggah_ghost, tool_ride, double_bass_odd, polymetric_5over4); patterns more group-aware with accents locked to group starts; enhanced per-take density/ghost/fill modulation, wider velocity humanization, intra-take style shifts, and bar-bound clipping for greater variation diversity
- SD3 MIDI: refined velocity curve (milder power, layered accent boosts, slight jitter), optimized articulation durations, wider micro-timing (±6 ticks), same-note collision handling for stuck-note prevention, more authentic sample response
- Five distinct variation takes with diverse themes, dynamics, ghost densities, and occasional intra-take style shifts
