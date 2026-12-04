"""Prog/metal drum pattern generator with variation diversity."""
from __future__ import annotations
from typing import List, Dict, Tuple
import random
import numpy as np

# SD3 / GM note map (common defaults)
NOTES = {
    "kick": 36,      # or 35 for open/hit
    "kick_open": 35,
    "snare": 38,
    "snare_rim": 40,
    "snare_sidestick": 37,
    "hat_closed": 42,
    "hat_open": 46,
    "hat_pedal": 44,
    "crash": 49,
    "crash2": 57,
    "ride": 51,
    "ride_bell": 53,
    "tom_hi": 48,
    "tom_mid": 47,
    "tom_low": 45,
    "floor": 43,
}

def generate_pattern(meter: Dict, bpm: float, bars: int = 4, style: str = "metal", variation: int = 0) -> List[Dict]:
    """Return list of MIDI events: {time, note, velocity, duration}."""
    num = meter.get("numerator", 4)
    den = meter.get("denominator", 4)
    groupings = meter.get("groupings", [2, 2])
    events: List[Dict] = []
    beat_dur = 60.0 / bpm
    eighth = beat_dur / 2
    t = 0.0
    rng = random.Random(variation * 17 + 42)

    for bar in range(bars):
        # Downbeat kick
        events.append({"time": t, "note": NOTES["kick"], "velocity": 110, "duration": 0.05})
        # Style-dependent density
        density = 0.6 + 0.3 * (variation % 3) / 2
        if style == "blast" or variation == 4:
            # Blast: 16th kick/snare alternating
            steps = int(num * 2)  # eighths roughly
            for s in range(steps):
                st = t + s * eighth
                if s % 2 == 0:
                    events.append({"time": st, "note": NOTES["kick"], "velocity": 100, "duration": 0.04})
                else:
                    events.append({"time": st, "note": NOTES["snare"], "velocity": 95, "duration": 0.04})
                if rng.random() < 0.4:
                    events.append({"time": st, "note": NOTES["hat_closed"], "velocity": 70, "duration": 0.03})
        else:
            # Standard metal / prog: kick on groups, snare on backbeats adapted
            pos = 0
            for g in groupings:
                for sub in range(g):
                    st = t + pos * eighth
                    # Kick on start of group or double
                    if sub == 0 or (variation % 2 == 1 and sub == g-1):
                        events.append({"time": st, "note": NOTES["kick"], "velocity": 105, "duration": 0.05})
                    # Snare on 2nd half-ish
                    if pos % 4 == 2 or (num == 7 and pos == 4):
                        events.append({"time": st, "note": NOTES["snare"], "velocity": 100, "duration": 0.05})
                    # Hats
                    if rng.random() < density:
                        hat_note = NOTES["hat_open"] if variation == 2 and pos % 4 == 0 else NOTES["hat_closed"]
                        events.append({"time": st, "note": hat_note, "velocity": 60 + rng.randint(0, 30), "duration": 0.03})
                    pos += 1
            # Occasional crash on bar start
            if bar % 2 == 0 or variation == 1:
                events.append({"time": t, "note": NOTES["crash"], "velocity": 90, "duration": 0.1})
            # Fill at end of last bar or variation
            if bar == bars - 1 or variation == 3:
                fill_start = t + (sum(groupings) - 2) * eighth
                for f in range(4):
                    ft = fill_start + f * (eighth / 2)
                    tom = [NOTES["tom_hi"], NOTES["tom_mid"], NOTES["tom_low"], NOTES["floor"]][f % 4]
                    events.append({"time": ft, "note": tom, "velocity": 85, "duration": 0.04})
        t += sum(groupings) * eighth
    # Ghost notes / variations
    if variation % 2 == 0:
        for e in list(events):
            if e["note"] == NOTES["snare"] and rng.random() < 0.3:
                events.append({"time": e["time"] - eighth/4, "note": NOTES["snare_sidestick"], "velocity": 40, "duration": 0.02})
    return sorted(events, key=lambda x: x["time"])

def generate_variations(meter: Dict, bpm: float, n: int = 5, bars: int = 8) -> List[List[Dict]]:
    styles = ["metal", "metal", "prog", "metal", "blast"]
    takes = []
    for v in range(n):
        style = styles[v % len(styles)]
        takes.append(generate_pattern(meter, bpm, bars=bars, style=style, variation=v))
    return takes
