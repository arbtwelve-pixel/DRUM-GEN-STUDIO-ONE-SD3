# DRUM GEN STUDIO ONE SD3

Studio One extension prototype: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five distinct variation takes.

## Features
- Onset-based beat tracker with refined odd-time / prog time-signature detection (5/4, 5/8, 7/4, 7/8, 9/4, 9/8, 11/4, 11/8, 13/8, 13/16, 15/16, 17/16, 19/16, 21/16, 23/16, 25/16, 27/16, 29/16, 31/16, 33/16, 35/16, 37/16, 39/16, 41/16, 43/16, 45/16, 47/16, 49/16, 51/16, 53/16, 55/16, 57/16, 59/16 etc. + common groupings)
- Authentic SD3 MIDI output (GM drum map, channel 10, proper note-on/off, velocity curves tuned for metal punch and SD3 layer bias, micro-timing with accent-locked jitter, same-note collision handling, time-signature meta, track name)
- High variation diversity: Meshuggah-style chugs (incl. 4-over-3 / 13-style / polymetric / clockworks / rational / nyquist / immutable), Tool-like odd backbeats and ghost-heavy, djent/polymetric, blasts-to-groove, ghost notes, fills, double-bass, ride/china/bell patterns, plus periphery, cascade, open-hat prog, tesseract, animals, car bomb, dillinger, vildhjarta, hlb, monuments and more (200+ styles)
- Correct bar length for any numerator/denominator
- Pure-Python MIDI writer (no external deps beyond numpy/soundfile)
- Group-aware patterns: accents locked to group starts
- Adaptive onset threshold, stronger odd-meter scoring bias with multi-grouping awareness and distance weighting, expanded extreme odd + /4 candidates, two-pass tempo estimation with density-aware half/double and metal-range soft bias, coarse-to-fine phase search with multi-grouping scoring

## Usage
```bash
pip install -r requirements.txt
python -m src.main --audio guitar.wav --variations 5 --bars 8 --out drum_takes
# or demo mode:
python -m src.main --meter 7/8 --tempo 140 --variations 5
```

Outputs `drum_takes_1.mid` … `drum_takes_5.mid` ready for Superior Drummer 3 / Studio One.

## Refinements (v28 - latest)
- Beat tracker: further refined multi-band novelty weights (0.42/0.18/0.22/0.62/0.58) for denser chug/attack, lower adaptive threshold and higher MAD multiplier, tighter density-aware half/double thresholds with stronger metal-range soft bias, higher-resolution coarse-to-fine phase search (72/56 steps), stronger capped odd-meter bias (1.52+ with classic odds including 29 boost), improved scoring/confidence for better extreme prog time-signature detection.
- Drum generator: expanded style pool and themes (gojira_odd, meshuggah_immutable_poly, tool_lateralus_ghost, periphery_marigold_fill, animals_cascade, btbam_colors, protest_fortress, contortionist_language, veil_the_common, chimp_all_roads, cloudkicker_let_yourself, scale_summit_prog, faceless_planetary, osiris_the_discovery, vildhjarta_masstaden, monuments_gnosis, hlb_the_great and more), stronger density/ghost modulation ranges and higher style cycling rate for expanded variation diversity while preserving group-locked accents and phrase fills.
- SD3 MIDI: refined velocity curves (kick 1.42+18, snare 1.32+16, crash/china 1.22+12) for punchier hard-layer bias with controlled clipping, subtle human jitter even on accents (tight range), tighter durations for kicks/snares/ghosts/hats, improved soft-ghost separation and note-off collision handling for more authentic SD3 metal kit triggering.
- Five distinct high-diversity variation takes ready for SD3.
