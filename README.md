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

## Refinements (v20 - latest)
- Beat tracker: coarse-to-fine phase search (160 + 40 refine) for better precision/speed, tighter phase window (0.055), stronger IOI consistency bonus (0.60-0.65), increased odd/prog bias for extreme meters (up to 2.45 * 2.15), improved multi-band novelty weighting (higher high-band 0.56 for chugs) and adaptive threshold (base 0.0055) for denser chug detection, tighter min_dist, added 55/16 57/16 59/16 candidates and more /8, better half-tempo avoidance with lower density threshold and metal tempo preference
- Drum generator: further expanded style pool (added meshuggah_clockworks, meshuggah_rational, tool_schism, periphery_reptile, tesseract_one, animals_as_leaders etc.) and unique handlers, even stronger group-locked accents with dynamics ramp, more Meshuggah/Tool/djent/blast/double-bass/math-rock/cascade/open-hat/periphery/Animals styles, improved bar-wise density and ghost modulation, 45 themed high-diversity takes with better thematic consistency and style cycling, bar-aware fills (higher on phrase ends), more musical off-beat ghost placement avoiding accent clashes
- SD3 MIDI: refined punchy kick/snare velocity curves (controlled multipliers + offsets ~1.48 + 22), tighter ghost/hat durations and velocities, controlled cymbal sustain (0.50), reduced jitter on accents for tighter metal feel (1 tick on strong), note-aware noise, short but triggerable kicks/snares (0.0038–0.010s), cleaned jitter logic
- Five distinct variation takes with diverse themes, dynamics, ghost densities, density variation, and style shifts
