# DRUM GEN STUDIO ONE SD3

Prototype Studio One extension logic: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five variation takes of authentic metal/prog drum MIDI from guitar audio analysis.

## Features
- Onset-based beat tracker with further refined odd-time / prog time-signature detection with multi-grouping scoring and sharper transient onset (5/4, 5/8, 7/8, 9/8, 11/8, 13/8, 7/4, 13/16, 15/16, 10/8, 14/8, 15/8, 17/16, 19/8, 21/16, 23/16, 25/16, 27/16, 6/8, 12/8 etc. with common groupings like 2+2+3, 3+2+2). Multi-band high-frequency emphasis, adaptive median threshold, smoothed spectral-flux onset envelope. Scoring favors weighted accent alignment on group starts (heavier downbeat weight + soft distant-onset penalty) + match coverage + downbeat coverage + density fit + full-bar phase offset search + relative confidence; tempo via multi-scale IOI histogram with metal-range preference and local refinement. Correct bar length for any meter (numerator/denominator → seconds). Real implementation in beat_tracker.py with parabolic tempo refinement.
- Authentic SD3 MIDI output using General MIDI + common SD3 articulations (kick 35/36 open/hit, snare 38/40 rim, hats/ride/pedal/china/splash, crashes, toms) with proper note-on/off sequencing on channel 10 (offs before ons at same tick to prevent stuck notes), stuck-note prevention, articulation-aware durations (longer crashes/rides, very short hats ~10 ms, controlled kicks/snares, toms), time-signature meta event, and track name meta. Tighter duration mapping, velocity curve with accent boost, and better SD3 response.
- Further expanded variation diversity with combinatorial styles, more kick/snare/hat/fill variants: density, ghost notes + flams + swing option, fills (toms / snare flams / kick-snare / rolls / china / tom rolls / linear / flam-toms / snare-tom / double-stop / kick-tom / blast_fill / china_crash / tom_flam_roll / snare_roll / linear_kick / poly_fill / tom_snare_flam / odd_group_fill / rim_roll / china_tom / kick_flam / odd_tom_roll / poly_snare / kick_china / flam_kick / tom_china_roll / sparse_tom / double_kick_fill / prog_odd_fill etc.), double-bass, blast variants (traditional / gravity / snare-led / hybrid / sparse / extreme / double-bass / hybrid-sparse / prog-accent + more), hat/ride/china/open/sparse/bell/half-open/ride-china/crash-accent/washes/linear/quarter_ride/sparse_china/pedal_only/open_sparse/ride_bell_mix/half_time_ride/splash_mix/open_pedal/china_ride_bell/ride_bell_sparse/open_china/pedal_ride etc. styles, humanized timing & velocity, syncopation, multiple kick patterns (group/gallop/straight/sparse/chug/double_group/syncopated/djent/prog_accent/odd_group/blast_kick/polyrhythm/chug_gallop/triplet/poly_hint/odd_chug/double_poly/prog_chug/half_gallop/accent_sparse/odd_poly/group_gallop/djent_odd/poly_group etc.), snare styles (backbeat/syncopated/rim/ghost/linear/prog_odd/offbeat/rim_ghost/ghost_sync/prog_rim/odd_backbeat/sparse_rim/odd_sync/flam_backbeat etc.), djent-like / half-time / prog-odd / groove / chug / polyrhythm options. Fill placement clamped to bar bounds.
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
