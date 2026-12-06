# DRUM GEN STUDIO ONE SD3

Studio One extension prototype: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five distinct variation takes.

## Features
- Onset-based beat tracker with refined odd-time / prog time-signature detection (5/8, 7/8, 9/8, 11/8, 13/16, 15/16, 17/16, etc. + common groupings)
- Authentic SD3 MIDI output (GM drum map, channel 10, proper note-on/off, velocity curves tuned for metal punch)
- High variation diversity: Meshuggah-style chugs (incl. 4-over-3), Tool-like odd backbeats and ghost-heavy, djent/polymetric, blasts-to-groove, ghost notes, fills, double-bass, ride/china/bell patterns, plus polymetric overlays and cascade fills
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

## Refinements (latest)
- Beat tracker: tighter onset threshold (0.058), multi-scale residual flux for denser riffs, stronger odd-meter scoring and group-start priority, expanded candidates (incl. 29/16, 31/16, etc.) for more reliable prog time-signature detection
- Drum generator: expanded to 20 styles including meshuggah_4over3, tool_ghost_heavy, djent_polymetric, blast_to_groove, china_ride_odd; enhanced per-take density modulation, velocity humanization, and micro-timing for greater variation diversity
- SD3 MIDI: refined velocity curve (milder compression, stronger kick/snare/cymbal accent boost), optimized articulation durations, wider micro-timing (±4 ticks) for more authentic sample response
- Five distinct variation takes with diverse themes, dynamics, and occasional intra-take style shifts
