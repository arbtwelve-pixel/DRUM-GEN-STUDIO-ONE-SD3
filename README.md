# DRUM GEN STUDIO ONE SD3

Studio One extension prototype: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five distinct variation takes.

## Features
- Onset-based beat tracker with refined odd-time / prog time-signature detection (5/4, 5/8, 7/4, 7/8, 9/4, 9/8, 11/4, 11/8, 13/4, 13/8, 13/16 … extreme /16 odds + common groupings [2,2,3], [3,2], [2,2,2,3], 3+2 chains, etc.)
- Authentic SD3 MIDI output (GM drum map, channel 10, proper note-on/off, velocity curves tuned for metal punch and SD3 layer bias, micro-timing with accent-locked jitter, same-note collision handling, time-signature meta, track name)
- High variation diversity: Meshuggah-style chugs (incl. 4-over-3 / 13-style / polymetric / clockworks / rational / nyquist / immutable / extreme / catch33 / obzen), Tool-like odd backbeats and ghost-heavy, djent/polymetric, blasts-to-groove, ghost notes, fills, double-bass, ride/china/bell patterns, plus periphery, cascade, open-hat prog, tesseract, animals, car bomb, dillinger, vildhjarta, hlb, monuments and more (20+ distinct style personalities, density contrast 0.22–2.4)
- Correct bar length for any numerator/denominator
- Pure-Python MIDI writer (no external deps beyond numpy/soundfile)
- Group-aware patterns: accents locked to group starts
- Adaptive onset threshold, stronger odd-meter scoring bias with multi-grouping awareness, two-pass tempo estimation with autocorrelation, density-aware half/double and metal-range soft bias

## Usage
```bash
pip install -r requirements.txt
python -m src.main --audio guitar.wav --variations 5 --bars 8 --out drum_takes
# or demo mode:
python -m src.main --meter 7/8 --tempo 140 --variations 5
```

Outputs `drum_takes_1.mid` … `drum_takes_5.mid` ready for Superior Drummer 3 / Studio One.

## Refinements (v50)
- Beat tracker: multi-peak autocorrelation tempo candidates with half/double scoring, adaptive median-based onset thresholding, coarse phase-offset search (4 phases) for better accent matching, expanded candidates including /4 odds, higher bias (3.0) on classic 5/7/9/11/13, improved confidence.
- Drum generator: expanded style-specific layers (polymetric 4-over-3 overlays, end-of-bar tom fills, cascading hats/toms, per-bar density micro-variation, denser Meshuggah chugs, better blast-to-groove transition, thall sparsity with ghosts), wider density contrast 0.22–2.4, light same-note collision prune.
- SD3 MIDI: stronger hard-layer punch (1.62/1.48), tighter soft ghosts (0.42), shorter trigger durations (0.0065–0.0095) for clearer layer separation, refined cymbal sustains, track name v50.
- Fixed scaffold placeholders; project now fully functional for demo and audio-in analysis.
