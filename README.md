# DRUM GEN STUDIO ONE SD3

Prototype Studio One extension logic: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five variation takes of authentic metal/prog drum MIDI from guitar audio analysis.

## Features
- Onset-based beat tracker with improved odd-time / prog time-signature detection (5/4, 5/8, 7/8, 9/8, 11/8, 13/8, 7/4, 13/16, 15/16, 10/8, 14/8, 23/16, 25/16, 27/16, 19/8 etc. with common groupings like 2+2+3). Scoring favors weighted accent alignment on group starts (heavier downbeat weight + stronger missing-downbeat penalty) + missing-accent penalty + match-ratio + downbeat-ratio bonus + density fit + finer full-bar phase offset search (up to 80 steps); tempo via refined multi-scale IOI histogram + autocorrelation boost with stronger metal-range preference and more candidates. Strengthened high-frequency emphasis and adaptive smoothing + median-based threshold in onset envelope. Improved /16 eighth-count accuracy with better mappings and more candidate meters.
- Authentic SD3 MIDI output using General MIDI + common SD3 articulations (kick 35/36 open/hit, snare 38/40 rim, hats/ride/pedal/china, crashes, toms) with proper note-on/off sequencing on channel 10 (offs before ons at same tick to prevent stuck notes), stuck-note prevention, articulation-aware durations (longer crashes/rides, short hats, controlled kicks/snares, toms), time-signature meta event, and track name meta. Tighter duration mapping for better SD3 response.
- Expanded variation diversity: density, ghost notes + flams + swing option, fills (toms / snare flams / kick-snare / rolls / china / tom rolls / linear / flam-toms / snare-tom / double-stop / kick-tom / blast_fill / china_crash / tom_flam_roll / snare_roll / linear_kick / poly_fill / tom_snare_flam etc.), double-bass, blast variants (traditional / gravity / snare-led / hybrid / sparse / extreme / double-bass / hybrid-sparse + more), hat/ride/china/open/sparse/bell/half-open/ride-china/crash-accent/washes/linear/quarter_ride/sparse_china/pedal_only/open_sparse/ride_bell_mix/half_time_ride etc. styles, humanized timing & velocity, syncopation, multiple kick patterns (group/gallop/straight/sparse/chug/double_group/syncopated/djent/prog_accent/odd_group/blast_kick/polyrhythm/chug_gallop/triplet/poly_hint/odd_chug/double_poly/prog_gallop/odd_accent etc.), snare styles (backbeat/syncopated/rim/ghost/linear/prog_odd/offbeat/rim_ghost/ghost_sync/prog_rim/flam_back/odd_back etc.), djent-like / half-time / prog-odd / groove / chug / polyrhythm options. Fill placement clamped to bar bounds.
- Correct bar length calculation for any meter (eighths-per-bar consistent with groupings).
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
