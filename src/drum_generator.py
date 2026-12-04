"""Prog/metal drum pattern generator with expanded variation diversity and SD3 authenticity."""
from __future__ import annotations
from typing import List, Dict
import random

# SD3 / GM note map (common defaults; SD3 maps these to articulations)
NOTES = {
    "kick": 36,          # closed/hit kick
    "kick_open": 35,     # open beater
    "snare": 38,         # center
    "snare_rim": 40,     # rimshot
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

def _humanize(t: float, vel: int, rng: random.Random, amount: float = 0.012) -> tuple:
    """Slight timing and velocity humanization."""
    dt = rng.uniform(-amount, amount)
    dv = rng.randint(-8, 8)
    return t + dt, max(1, min(127, vel + dv))

def generate_pattern(meter: Dict, bpm: float, bars: int = 4, style: str = "metal", variation: int = 0) -> List[Dict]:
    """Return list of MIDI events: {time, note, velocity, duration}."""
    num = meter.get("numerator", 4)
    den = meter.get("denominator", 4)
    groupings = meter.get("groupings", [2, 2])
    events: List[Dict] = []
    beat_dur = 60.0 / bpm
    eighth = beat_dur / 2.0
    t = 0.0
    rng = random.Random(variation * 17 + 42)

    # Variation parameters for diversity
    ghost_prob = 0.15 + 0.15 * (variation % 4)
    double_kick_prob = 0.2 if variation % 3 == 0 else 0.05
    hat_style = ["closed", "open", "ride", "pedal_mix"][variation % 4]
    fill_style = variation % 3  # 0=toms, 1=snare_flams, 2=mixed
    density = 0.55 + 0.35 * ((variation % 5) / 4.0)

    for bar in range(bars):
        bar_start = t
        # Occasional crash / china on bar or every other
        if bar % 2 == 0 or (variation == 1 and bar == 0):
            cym = NOTES["crash"] if variation % 2 == 0 else NOTES["crash2"]
            ht, hv = _humanize(t, 92, rng, 0.005)
            events.append({"time": ht, "note": cym, "velocity": hv, "duration": 0.12})

        if style == "blast" or variation == 4:
            # Blast / double-time: alternating kick/snare on eighths or sixteenths
            steps = max(8, int(sum(groupings) * 2))
            for s in range(steps):
                st = t + s * (eighth / 2)
                if s % 2 == 0:
                    note = NOTES["kick_open"] if rng.random() < 0.3 else NOTES["kick"]
                    ht, hv = _humanize(st, 102, rng)
                    events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.03})
                else:
                    sn = NOTES["snare_rim"] if rng.random() < 0.25 else NOTES["snare"]
                    ht, hv = _humanize(st, 98, rng)
                    events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.03})
                # Hats / ride
                if rng.random() < 0.5:
                    hnote = NOTES["hat_closed"] if hat_style != "ride" else NOTES["ride"]
                    ht, hv = _humanize(st, 55 + rng.randint(0, 25), rng, 0.008)
                    events.append({"time": ht, "note": hnote, "velocity": hv, "duration": 0.02})
        else:
            # Standard metal / prog: kick on group starts + optional doubles, snare on backbeat positions
            pos = 0
            total_eighths = sum(groupings)
            for g_idx, g in enumerate(groupings):
                for sub in range(g):
                    st = t + pos * eighth
                    # Kick: group start, or double on odd variations
                    if sub == 0 or (rng.random() < double_kick_prob and sub == g - 1):
                        note = NOTES["kick_open"] if (variation % 2 == 1 and sub == 0) else NOTES["kick"]
                        ht, hv = _humanize(st, 108, rng)
                        events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.045})
                    # Snare: classic backbeat adapted to odd meter (roughly mid-group or every 4 eighths)
                    if (pos % 4 == 2) or (num in (5, 7) and pos in (3, 4, 6)) or (g_idx == len(groupings)//2 and sub == g//2):
                        sn = NOTES["snare_rim"] if rng.random() < 0.2 else NOTES["snare"]
                        ht, hv = _humanize(st, 100, rng)
                        events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.045})
                    # Hats / ride / pedal
                    if rng.random() < density:
                        if hat_style == "open":
                            hnote = NOTES["hat_open"]
                        elif hat_style == "ride":
                            hnote = NOTES["ride_bell"] if pos % 8 == 0 else NOTES["ride"]
                        elif hat_style == "pedal_mix" and pos % 4 == 3:
                            hnote = NOTES["hat_pedal"]
                        else:
                            hnote = NOTES["hat_closed"]
                        ht, hv = _humanize(st, 50 + rng.randint(0, 40), rng, 0.01)
                        events.append({"time": ht, "note": hnote, "velocity": hv, "duration": 0.025})
                    pos += 1

            # Fill near end of bar or on variation 3
            if bar == bars - 1 or (variation == 3 and bar % 4 == 3):
                fill_len = 4 if fill_style != 2 else 6
                fill_start = t + max(0, total_eighths - fill_len // 2) * eighth
                toms = [NOTES["tom_hi"], NOTES["tom_mid"], NOTES["tom_low"], NOTES["floor"]]
                for f in range(fill_len):
                    ft = fill_start + f * (eighth / 2)
                    if fill_style == 1:
                        # Snare flams / ghosts
                        note = NOTES["snare"] if f % 2 == 0 else NOTES["snare_sidestick"]
                        vel = 90 if f % 2 == 0 else 45
                    else:
                        note = toms[f % len(toms)]
                        vel = 80 + rng.randint(0, 15)
                    ht, hv = _humanize(ft, vel, rng)
                    events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.035})

        t += sum(groupings) * eighth

    # Ghost notes on snare (more realistic placement)
    if ghost_prob > 0:
        snare_times = [e["time"] for e in events if e["note"] in (NOTES["snare"], NOTES["snare_rim"])]
        for st in snare_times:
            if rng.random() < ghost_prob:
                gt = st - eighth * 0.25
                if gt > 0:
                    ht, hv = _humanize(gt, 32 + rng.randint(0, 20), rng, 0.006)
                    events.append({"time": ht, "note": NOTES["snare_sidestick"], "velocity": hv, "duration": 0.015})

    return sorted(events, key=lambda x: x["time"])

def generate_variations(meter: Dict, bpm: float, n: int = 5, bars: int = 8) -> List[List[Dict]]:
    styles = ["metal", "prog", "metal", "half", "blast"]
    takes = []
    for v in range(n):
        style = styles[v % len(styles)]
        takes.append(generate_pattern(meter, bpm, bars=bars, style=style, variation=v))
    return takes
