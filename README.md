# DRUM GEN STUDIO ONE SD3

Studio One extension prototype: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five distinct variation takes.

## Features
- Onset-based beat tracker with refined odd-time / prog time-signature detection (5/4, 5/8, 7/4, 7/8, 9/4, 9/8, 11/4, 11/8, 13/8, 13/16, 15/16, 17/16, 19/16, 21/16, 23/16, 25/16, 27/16, 29/16, 31/16, 33/16, 35/16, 37/16, 39/16 etc. + common groupings)
- Authentic SD3 MIDI output (GM drum map, channel 10, proper note-on/off, velocity curves tuned for metal punch, micro-timing with accent-aware jitter, same-note collision handling, time-signature meta, track name)
- High variation diversity: Meshuggah-style chugs (incl. 4-over-3 / 13-style / polymetric), Tool-like odd backbeats and ghost-heavy, djent/polymetric, blasts-to-groove, ghost notes, fills, double-bass, ride/china/bell patterns, plus periphery, cascade, open-hat prog and more (90+ styles)
- Correct bar length for any numerator/denominator
- Pure-Python MIDI writer (no external deps beyond numpy/soundfile)
- Group-aware patterns: accents locked to group starts
- Adaptive onset threshold (~0.012), stronger odd-meter scoring bias with distance weighting, expanded extreme odd + /4 candidates, two-pass tempo estimation with half-tempo avoidance for metal chugs, higher phase resolution

## Usage
```bash
pip install -r requirements.txt
python -m src.main --audio guitar.wav --variations 5 --bars 8 --out drum_takes
# or demo mode:
python -m src.main --meter 7/8 --tempo 140 --variations 5
```

Outputs `drum_takes_1.mid` … `drum_takes_5.mid` ready for Superior Drummer 3 / Studio One.

## Refinements (v12 - latest)
- Beat tracker: refined multi-band energy novelty (better low/mid/high split with longer smooth and residual), adaptive threshold base 0.012, tighter phase window (0.22), higher phase resolution (96), stronger IOI consistency bonus (0.22 weight, tighter match), stronger odd/prog bias for extreme meters
- Drum generator: expanded to ~90 styles (added meshuggah_polymetric_heavy, tool_ghost_heavy_odd, djent_chug_odd, blast_half_time, periphery_ride_poly, cascade_ghost, open_hat_poly, double_bass_china, math_rock_fill, polymetric_overlay, tool_backbeat_ride, meshuggah_open_poly, ghost_tom_cascade, china_ride_blast and more); higher diversity via wider velocity scale, stronger bar-wise density modulation, additional ride/china boosts, higher cull rates
- SD3 MIDI: punchier kick/snare velocity curves (higher multipliers + offsets), tighter ghost reduction, longer cymbal sustain, shorter kick/snare/ghost durations, increased jitter on hats/ghosts, note-aware velocity noise, better overall authenticity for metal kits
- Five distinct variation takes with diverse themes, dynamics, ghost densities, density variation, and style shifts
