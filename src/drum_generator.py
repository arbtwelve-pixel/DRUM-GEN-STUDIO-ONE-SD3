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
    "china": 52,
}

def _humanize(t: float, vel: int, rng: random.Random, amount: float = 0.012) -> tuple:
    """Slight timing and velocity humanization."""
    dt = rng.uniform(-amount, amount)
    dv = rng.randint(-10, 10)
    return max(0.0, t + dt), max(1, min(127, vel + dv))

def generate_pattern(meter: Dict, bpm: float, bars: int = 4, style: str = "metal", variation: int = 0) -> List[Dict]:
    """Return list of MIDI events: {time, note, velocity, duration}. Correct bar timing via eighths."""
    num = meter.get("numerator", 4)
    den = meter.get("denominator", 4)
    groupings = meter.get("groupings", [2, 2, 2, 2])
    events: List[Dict] = []
    beat_dur = 60.0 / bpm
    eighth = beat_dur / 2.0
    t = 0.0
    rng = random.Random(variation * 23 + 137)

    # Variation parameters for greater diversity
    ghost_prob = 0.12 + 0.18 * (variation % 5) / 4.0
    double_kick_prob = 0.15 + 0.25 * ((variation % 3) / 2.0)
    hat_style = ["closed", "open", "ride", "pedal_mix", "china_mix"][variation % 5]
    fill_style = variation % 4  # 0=toms, 1=snare_flams, 2=mixed, 3=kick_snare
    density = 0.45 + 0.45 * ((variation % 6) / 5.0)
    syncopation = 0.1 + 0.3 * (variation % 4) / 3.0
    kick_pattern = ["group", "gallop", "straight", "sparse"][variation % 4]

    num_eighths = sum(groupings) or int(num * 8 / den)

    for bar in range(bars):
        bar_start = t
        # Occasional crash / china on bar or every other
        if bar % 2 == 0 or (variation % 3 == 1 and bar == 0):
            cym = NOTES["china"] if hat_style == "china_mix" and rng.random() < 0.4 else (NOTES["crash"] if variation % 2 == 0 else NOTES["crash2"])
            ht, hv = _humanize(t, 95, rng, 0.004)
            events.append({"time": ht, "note": cym, "velocity": hv, "duration": 0.15})

        if style == "blast" or variation == 4:
            # Blast / double-time: alternating kick/snare on sixteenths or eighths
            steps = max(8, num_eighths * 2)
            for s in range(steps):
                st = t + s * (eighth / 2)
                if s % 2 == 0:
                    note = NOTES["kick_open"] if rng.random() < 0.25 else NOTES["kick"]
                    ht, hv = _humanize(st, 105, rng)
                    events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.028})
                else:
                    sn = NOTES["snare_rim"] if rng.random() < 0.3 else NOTES["snare"]
                    ht, hv = _humanize(st, 100, rng)
                    events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.028})
                # Hats / ride
                if rng.random() < 0.55:
                    hnote = NOTES["hat_closed"] if hat_style != "ride" else NOTES["ride"]
                    ht, hv = _humanize(st, 48 + rng.randint(0, 30), rng, 0.007)
                    events.append({"time": ht, "note": hnote, "velocity": hv, "duration": 0.018})
        else:
            # Standard metal / prog: kick on group starts + optional doubles, snare on backbeat positions
            pos = 0
            for g_idx, g in enumerate(groupings):
                for sub in range(g):
                    st = t + pos * eighth
                    # Kick patterns
                    do_kick = False
                    if kick_pattern == "group" and sub == 0:
                        do_kick = True
                    elif kick_pattern == "gallop" and (sub == 0 or (g >= 3 and sub == g-1)):
                        do_kick = True
                    elif kick_pattern == "straight" and pos % 2 == 0:
                        do_kick = True
                    elif kick_pattern == "sparse" and sub == 0 and g_idx % 2 == 0:
                        do_kick = True
                    if rng.random() < double_kick_prob and sub == g - 1:
                        do_kick = True
                    if do_kick or (rng.random() < syncopation and sub > 0):
                        note = NOTES["kick_open"] if (variation % 2 == 1 and sub == 0) else NOTES["kick"]
                        ht, hv = _humanize(st, 110 if sub == 0 else 95, rng)
                        events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.042})
                    # Snare: classic backbeat adapted to odd meter
                    if (pos % 4 == 2) or (num in (5, 7) and pos in (3, 4, 6)) or (g_idx == len(groupings)//2 and sub == g//2) or (rng.random() < syncopation * 0.5):
                        sn = NOTES["snare_rim"] if rng.random() < 0.22 else NOTES["snare"]
                        ht, hv = _humanize(st, 102, rng)
                        events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.042})
                    # Hats / ride / pedal
                    if rng.random() < density:
                        if hat_style == "open":
                            hnote = NOTES["hat_open"]
                        elif hat_style == "ride":
                            hnote = NOTES["ride_bell"] if pos % 8 == 0 else NOTES["ride"]
                        elif hat_style == "pedal_mix" and pos % 4 == 3:
                            hnote = NOTES["hat_pedal"]
                        elif hat_style == "china_mix" and pos % 6 == 0:
                            hnote = NOTES["china"]
                        else:
                            hnote = NOTES["hat_closed"]
                        ht, hv = _humanize(st, 45 + rng.randint(0, 45), rng, 0.009)
                        events.append({"time": ht, "note": hnote, "velocity": hv, "duration": 0.022})
                    pos += 1

            # Fill near end of bar or on variation 3
            if bar == bars - 1 or (variation % 5 == 3 and bar % 4 == 3):
                fill_len = 4 if fill_style != 2 else 6
                fill_start = t + max(0, num_eighths - fill_len // 2) * eighth
                toms = [NOTES["tom_hi"], NOTES["tom_mid"], NOTES["tom_low"], NOTES["floor"]]
                for f in range(fill_len):
                    ft = fill_start + f * (eighth / 2)
                    if fill_style == 1:
                        # Snare flams / ghosts
                        note = NOTES["snare"] if f % 2 == 0 else NOTES["snare_sidestick"]
                        vel = 92 if f % 2 == 0 else 48
                    elif fill_style == 3:
                        note = NOTES["kick"] if f % 2 == 0 else NOTES["snare"]
                        vel = 100
                    else:
                        note = toms[f % len(toms)]
                        vel = 78 + rng.randint(0, 18)
                    ht, hv = _humanize(ft, vel, rng)
                    events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.032})

        t += num_eighths * eighth

    # Ghost notes on snare (more realistic placement)
    if ghost_prob > 0:
        snare_times = [e["time"] for e in events if e["note"] in (NOTES["snare"], NOTES["snare_rim"])]
        for st in snare_times:
            if rng.random() < ghost_prob:
                gt = st - eighth * 0.25
                if gt > 0:
                    ht, hv = _humanize(gt, 28 + rng.randint(0, 22), rng, 0.005)
                    events.append({"time": ht, "note": NOTES["snare_sidestick"], "velocity": hv, "duration": 0.014})

    return sorted(events, key=lambda x: x["time"])

def generate_variations(meter: Dict, bpm: float, n: int = 5, bars: int = 8) -> List[List[Dict]]:
    styles = ["metal", "prog", "metal", "half", "blast"]
    takes = []
    for v in range(n):
        style = styles[v % len(styles)]
        takes.append(generate_pattern(meter, bpm, bars=bars, style=style, variation=v))
    return takes
