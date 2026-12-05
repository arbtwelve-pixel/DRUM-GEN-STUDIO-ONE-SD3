# DRUM GEN STUDIO ONE SD3

Prototype Studio One extension logic: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five variation takes of authentic metal/prog drum MIDI from guitar audio analysis.

## Features
- Onset-based beat tracker with improved odd-time / prog time-signature detection (5/4, 5/8, 7/8, 9/8, 11/8, 13/8, 7/4, 13/16 etc. with common groupings like 2+2+3). Scoring favors accent alignment on group starts + density fit; tempo via IOI histogram.
- Authentic SD3 MIDI output using General MIDI + common SD3 articulations (kick 35/36 open/hit, snare 38/40 rim, hats/ride/pedal/china, crashes, toms) with proper note-on/off sequencing, stuck-note prevention, and articulation-aware durations (longer crashes/rides).
- Expanded variation diversity: density, ghost notes, fills (toms / snare flams / kick-snare / rolls), double-bass, blast variants (traditional / gravity / snare-led), hat/ride/china/open styles, humanized timing & velocity, syncopation, multiple kick patterns (group/gallop/straight/sparse/chug/double_group), djent-like options.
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
- `src/sd3_midi.py` — MIDI writing with SD3-friendly note map and correct event ordering
- `src/main.py` — entry point

## Notes
This is a logic scaffold. Full Studio One Extension would wrap this via the community Studio Pro Scripting API or as a companion tool exporting MIDI for drag-drop into SD3 tracks.
