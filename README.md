# DRUM GEN STUDIO ONE SD3

Prototype Studio One extension logic: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five variation takes of authentic metal/prog drum MIDI from guitar audio analysis.

## Features
- Onset-based beat tracker with refined odd-time / prog time-signature detection: multi-band (HP/mid/LP) high-frequency emphasis, adaptive median threshold, smoothed spectral-flux onset, two-stage phase search, heavier downbeat weighting, more meter candidates (incl. 5/16 9/16 etc.), improved groupings, metal-range tempo bias + parabolic + octave correction, relative confidence. Correct bar length for any meter.
- Authentic SD3 MIDI output: GM + common SD3 articulations, proper note-on/off sequencing (offs before ons), stuck-note prevention, tighter articulation-aware durations (hats ~1.2 ms, controlled kicks/snares max ~6.5 ms, longer crashes), stronger metal velocity curve (**0.48 + higher accent/kick boosts), time-signature + tempo meta, track name.
- Further expanded variation diversity: themed takes (groove/gallop/blast/half-time/poly/meshuggah/djent/ghost/polyblast/chug/meshuggah_poly/tool/blast_gallop/odd_poly/poly_chug/tool_poly/blast_odd/meshuggah_ghost/odd_mesh/china_groove/gallop_flam etc.) mixed with expanded combinatorial styles (more kick/snare/hat/fill variants including group_gallop, djent_odd, poly_group, rim_ghost, ghost_only, washes, polyrhythm_fill, blast_tom, meshuggah, ghost_gallop, poly_blast, meshuggah_poly, tool_odd, blast_gallop, china_kick, odd_mesh etc.), density, ghosts/flams/swing, double-bass, blast variants, humanized timing & velocity, syncopation. Occasional mid-phrase fills. Fill placement clamped.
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
2026-12-06 (later still) — Further refined beat tracker for prog time-sig: HP weight 0.96, adaptive threshold 1.08, phase search 480 steps, downbeat weight 7.5, tighter alignment window 0.0075, metal tempo bias center 152 (sigma 14). SD3 MIDI: ultra-short hats (~1.2 ms), tighter kick/snare (max ~6.5 ms), stronger velocity compression (**0.48) + higher accent/kick boosts for punchier multi-layer response. Expanded variation diversity to 21 themes (added odd_mesh, china_groove, gallop_flam), theme fidelity raised to 92%/89%/85%, plus china_kick / odd_mesh / tom_snare / china_snare implementations.
