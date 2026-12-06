# DRUM GEN STUDIO ONE SD3

Studio One extension prototype: guitar audio in → beat-tracked odd-time prog/metal drum generation → Superior Drummer 3 MIDI bridge.

Generates five distinct variation takes.

## Features
- Onset-based beat tracker with refined odd-time / prog time-signature detection (5/8, 7/8, 9/8, 11/8, 13/16, 15/16, 17/16, etc. + common groupings)
- Authentic SD3 MIDI output (GM drum map, channel 10, proper note-on/off, velocity curves tuned for metal punch)
- High variation diversity: Meshuggah-style chugs, Tool-like odd backbeats, djent, blasts, ghost notes, fills, double-bass, ride/china/bell patterns
- Correct bar length for any numerator/denominator
- Pure-Python MIDI writer (no external deps beyond numpy/soundfile)

## Usage
```bash
pip install -r requirements.txt
python -m src.main --audio guitar.wav --variations 5 --bars 8 --out drum_takes
# or demo mode:
python -m src.main --meter 7/8 --tempo 140 --variations 5
```

Outputs `drum_takes_1.mid` … `drum_takes_5.mid` ready for Superior Drummer 3 / Studio One.

## Refinements (latest)
- Tighter prog onset detection and metal-range tempo bias
- Milder, more authentic SD3 velocity curve and reliable hat/kick durations
- Expanded take themes (Opeth-style, Periphery djent, Gojira odd, Tool half-time, dense poly)
- Higher style randomization for more diverse five-take sets
