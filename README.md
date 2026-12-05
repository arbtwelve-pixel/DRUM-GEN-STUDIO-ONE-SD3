# DRUM GEN STUDIO ONE SD3

Prototype Studio One extension logic: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five variation takes of authentic metal/prog drum MIDI from guitar audio analysis.

## Features
- Onset-based beat tracker with refined odd-time / prog time-signature detection: multi-band (HP/mid/LP) high-frequency emphasis, adaptive median threshold, smoothed spectral-flux onset, two-stage phase search, heavier downbeat weighting, more meter candidates (incl. 5/16 9/16 etc.), improved groupings, metal-range tempo bias + parabolic + octave correction, relative confidence. Correct bar length for any meter.
- Authentic SD3 MIDI output: GM + common SD3 articulations, proper note-on/off sequencing (offs before ons), stuck-note prevention, tighter articulation-aware durations (hats ~5 ms, controlled kicks/snares, longer crashes), stronger metal velocity curve with accent boost, time-signature + tempo meta, track name.
- Further expanded variation diversity: themed takes (groove/gallop/blast/half-time/poly/meshuggah etc.) mixed with expanded combinatorial styles (more kick/snare/hat/fill variants including group_gallop, djent_odd, poly_group, rim_ghost, ghost_only, washes, polyrhythm_fill, blast_tom, meshuggah, ghost_gallop, poly_blast etc.), density, ghosts/flams/swing, double-bass, blast variants, humanized timing & velocity, syncopation. Fill placement clamped.
- Correct bar length calculation for any meter (numerator/denominator consistent with groupings).
- CLI to process audio and export MIDI takes

## Setup
```bash
pip install -r requirements.txt
python -m src.main --audio path/to/guitar.wav --tempo 140 --meter 7/8 --variations 5
```

## Structure
- `src/beat_tracker.py` — onset detection + improved meter estimation for prog odd times
- `src/drum_generator.py` — pattern synthesis for prog/metal with high variation diversity
- `src/sd3_midi.py` — MIDI writing with SD3-friendly note map, time sig meta, and correct event ordering
- `src/main.py` — entry point

## Notes
This is a logic scaffold. Full Studio One Extension would wrap this via the community Studio Pro Scripting API or as a companion tool exporting MIDI for drag-drop into SD3 tracks.

## Last refinement
2026-12-05 — Tighter multi-band onset (higher HP weight, adaptive threshold), stronger downbeat weighting and odd-meter bias in scoring, denser phase search. Expanded kick styles (meshuggah, ghost_gallop, poly_blast) and themes for greater variation diversity. Ultra-short hat durations (~5 ms) and stronger velocity compression/accent boost for more authentic SD3 metal response.
