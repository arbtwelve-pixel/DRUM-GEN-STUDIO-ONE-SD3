# DRUM GEN STUDIO ONE SD3

Prototype Studio One extension logic: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five variation takes of authentic metal/prog drum MIDI from guitar audio analysis.

## Features
- Onset-based beat tracker with improved odd-time / prog time-signature detection (5/4, 7/8, 11/8, 13/16 groupings)
- Authentic SD3 MIDI output using General MIDI + common SD3 articulations (kick 35/36, snare 38, hats, crashes)
- Variation diversity: density, ghost notes, fills, double-bass, blast variants, syncopation styles
- CLI to process audio and export MIDI takes

## Setup
```bash
pip install -r requirements.txt
python -m src.main --audio path/to/guitar.wav --tempo 140 --meter 7/8 --variations 5
```

## Structure
- `src/beat_tracker.py` — onset detection + meter estimation
- `src/drum_generator.py` — pattern synthesis for prog/metal
- `src/sd3_midi.py` — MIDI writing with SD3-friendly note map
- `src/main.py` — entry point

## Notes
This is a logic scaffold. Full Studio One Extension would wrap this via the community Studio Pro Scripting API or as a companion tool exporting MIDI for drag-drop into SD3 tracks.
