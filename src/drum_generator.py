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
    dv = rng.randint(-14, 14)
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
    rng = random.Random(variation * 47 + 317)

    # Expanded variation parameters
    ghost_prob = 0.06 + 0.28 * (variation % 7) / 6.0
    double_kick_prob = 0.10 + 0.40 * ((variation % 5) / 4.0)
    hat_styles = ["closed", "open", "ride", "pedal_mix", "china_mix", "open_ride", "sparse_hat", "bell_accent"]
    hat_style = hat_styles[variation % len(hat_styles)]
    fill_styles = ["toms", "snare_flams", "mixed", "kick_snare", "rolls", "china_fill", "tom_roll"]
    fill_style = variation % len(fill_styles)
    density = 0.35 + 0.55 * ((variation % 8) / 7.0)
    syncopation = 0.05 + 0.40 * (variation % 6) / 5.0
    kick_patterns = ["group", "gallop", "straight", "sparse", "chug", "double_group", "syncopated", "djent"]
    kick_pattern = kick_patterns[variation % len(kick_patterns)]
    blast_variant = variation % 4

    num_eighths = sum(groupings) or int(num * 8 / den)

    for bar in range(bars):
        bar_start = t
        # Occasional crash / china on bar or every other
        if bar % 2 == 0 or (variation % 3 == 1 and bar == 0) or (variation % 4 == 2 and bar % 4 == 0) or (variation % 5 == 3 and bar % 3 == 0):
            cym = NOTES["china"] if (hat_style == "china_mix" or fill_style == 5) and rng.random() < 0.5 else (
                NOTES["crash"] if variation % 2 == 0 else NOTES["crash2"])
            ht, hv = _humanize(t, 98 + rng.randint(-8, 10), rng, 0.004)
            events.append({"time": ht, "note": cym, "velocity": hv, "duration": 0.22})

        if style == "blast" or variation == 4:
            # Blast / double-time variants
            steps = max(8, num_eighths * 2)
            for s in range(steps):
                st = t + s * (eighth / 2)
                if blast_variant == 0:
                    # Traditional alternating
                    if s % 2 == 0:
                        note = NOTES["kick_open"] if rng.random() < 0.35 else NOTES["kick"]
                        ht, hv = _humanize(st, 110, rng)
                        events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.022})
                    else:
                        sn = NOTES["snare_rim"] if rng.random() < 0.4 else NOTES["snare"]
                        ht, hv = _humanize(st, 104, rng)
                        events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.022})
                elif blast_variant == 1:
                    # Gravity / kick-heavy
                    if s % 4 != 3:
                        note = NOTES["kick"]
                        ht, hv = _humanize(st, 112 if s % 2 == 0 else 96, rng)
                        events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.020})
                    if s % 2 == 1:
                        sn = NOTES["snare"]
                        ht, hv = _humanize(st, 100, rng)
                        events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.020})
                elif blast_variant == 2:
                    # Snare-led
                    sn = NOTES["snare_rim"] if s % 2 == 0 else NOTES["snare"]
                    ht, hv = _humanize(st, 106, rng)
                    events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.020})
                    if s % 2 == 1:
                        note = NOTES["kick"]
                        ht, hv = _humanize(st, 102, rng)
                        events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.020})
                else:
                    # Hybrid blast with occasional open
                    if s % 2 == 0:
                        note = NOTES["kick"]
                        ht, hv = _humanize(st, 108, rng)
                        events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.022})
                    if s % 3 != 2:
                        sn = NOTES["snare"]
                        ht, hv = _humanize(st, 99, rng)
                        events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.022})
                # Hats / ride
                if rng.random() < 0.55:
                    hnote = NOTES["hat_closed"] if hat_style not in ("ride", "bell_accent") else NOTES["ride"]
                    ht, hv = _humanize(st, 38 + rng.randint(0, 40), rng, 0.007)
                    events.append({"time": ht, "note": hnote, "velocity": hv, "duration": 0.014})
        else:
            # Standard metal / prog / djent
            pos = 0
            for g_idx, g in enumerate(groupings):
                for sub in range(g):
                    st = t + pos * eighth
                    # Kick patterns
                    do_kick = False
                    if kick_pattern == "group" and sub == 0:
                        do_kick = True
                    elif kick_pattern == "gallop" and (sub == 0 or (g >= 3 and sub == g - 1)):
                        do_kick = True
                    elif kick_pattern == "straight" and pos % 2 == 0:
                        do_kick = True
                    elif kick_pattern == "sparse" and sub == 0 and g_idx % 2 == 0:
                        do_kick = True
                    elif kick_pattern == "chug" and (sub == 0 or sub == 1):
                        do_kick = True
                    elif kick_pattern == "double_group" and (sub == 0 or (sub == 1 and rng.random() < 0.75)):
                        do_kick = True
                    elif kick_pattern == "syncopated" and (sub == 0 or (sub > 0 and rng.random() < 0.35)):
                        do_kick = True
                    elif kick_pattern == "djent" and (sub == 0 or (g >= 3 and sub == 2 and rng.random() < 0.6)):
                        do_kick = True
                    if rng.random() < double_kick_prob and sub == g - 1:
                        do_kick = True
                    if do_kick or (rng.random() < syncopation and sub > 0):
                        note = NOTES["kick_open"] if (variation % 3 == 1 and sub == 0) else NOTES["kick"]
                        ht, hv = _humanize(st, 114 if sub == 0 else 90, rng)
                        events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.038})
                    # Snare: classic backbeat adapted to odd meter + occasional ghost positions
                    backbeat_like = (pos % 4 == 2) or (num in (5, 7) and pos in (3, 4, 6)) or (
                        g_idx == len(groupings) // 2 and sub == g // 2)
                    if backbeat_like or (rng.random() < syncopation * 0.5):
                        sn = NOTES["snare_rim"] if rng.random() < 0.3 else NOTES["snare"]
                        ht, hv = _humanize(st, 107, rng)
                        events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.038})
                    # Hats / ride / pedal / open / sparse / bell
                    if rng.random() < density:
                        if hat_style == "open":
                            hnote = NOTES["hat_open"]
                        elif hat_style == "ride":
                            hnote = NOTES["ride_bell"] if pos % 8 == 0 else NOTES["ride"]
                        elif hat_style == "open_ride":
                            hnote = NOTES["ride"] if pos % 2 == 0 else NOTES["hat_open"]
                        elif hat_style == "pedal_mix" and pos % 4 == 3:
                            hnote = NOTES["hat_pedal"]
                        elif hat_style == "china_mix" and pos % 6 == 0:
                            hnote = NOTES["china"]
                        elif hat_style == "sparse_hat" and pos % 4 != 0:
                            hnote = None
                        elif hat_style == "bell_accent" and pos % 8 == 0:
                            hnote = NOTES["ride_bell"]
                        else:
                            hnote = NOTES["hat_closed"]
                        if hnote is not None:
                            ht, hv = _humanize(st, 36 + rng.randint(0, 55), rng, 0.009)
                            events.append({"time": ht, "note": hnote, "velocity": hv, "duration": 0.018})
                    pos += 1

            # Fill near end of bar or on selected variations
            if bar == bars - 1 or (variation % 5 == 3 and bar % 4 == 3) or (variation % 6 == 2 and bar % 3 == 2) or (variation % 7 == 4 and bar % 5 == 4):
                fill_len = 4 if fill_style not in (2, 6) else 6
                if fill_style in (4, 6):
                    fill_len = 8
                fill_start = t + max(0, num_eighths - fill_len // 2) * eighth
                toms = [NOTES["tom_hi"], NOTES["tom_mid"], NOTES["tom_low"], NOTES["floor"]]
                for f in range(fill_len):
                    ft = fill_start + f * (eighth / 2)
                    if fill_style == 1:
                        note = NOTES["snare"] if f % 2 == 0 else NOTES["snare_sidestick"]
                        vel = 92 if f % 2 == 0 else 42
                    elif fill_style == 3:
                        note = NOTES["kick"] if f % 2 == 0 else NOTES["snare"]
                        vel = 104
                    elif fill_style == 4:
                        note = NOTES["snare"]
                        vel = 68 + (f % 4) * 12
                    elif fill_style == 5:
                        note = NOTES["china"] if f % 3 == 0 else NOTES["snare"]
                        vel = 88
                    elif fill_style == 6:
                        note = toms[f % len(toms)]
                        vel = 70 + (f % 3) * 15
                    else:
                        note = toms[f % len(toms)]
                        vel = 72 + rng.randint(0, 25)
                    ht, hv = _humanize(ft, vel, rng)
                    events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.028})

        t += num_eighths * eighth

    # Ghost notes on snare (more realistic placement relative to main hits)
    if ghost_prob > 0:
        snare_times = [e["time"] for e in events if e["note"] in (NOTES["snare"], NOTES["snare_rim"])]
        for st in snare_times:
            if rng.random() < ghost_prob:
                gt = st - eighth * 0.20
                if gt > 0:
                    ht, hv = _humanize(gt, 22 + rng.randint(0, 28), rng, 0.005)
                    events.append({"time": ht, "note": NOTES["snare_sidestick"], "velocity": hv, "duration": 0.010})
            # Occasional flam
            if rng.random() < ghost_prob * 0.4:
                ft = st - 0.012
                if ft > 0:
                    ht, hv = _humanize(ft, 55, rng, 0.003)
                    events.append({"time": ht, "note": NOTES["snare"], "velocity": hv, "duration": 0.015})

    return sorted(events, key=lambda x: x["time"])

def generate_variations(meter: Dict, bpm: float, n: int = 5, bars: int = 8) -> List[List[Dict]]:
    styles = ["metal", "prog", "metal", "half", "blast", "djent", "prog", "metal"]
    takes = []
    for v in range(n):
        style = styles[v % len(styles)]
        takes.append(generate_pattern(meter, bpm, bars=bars, style=style, variation=v))
    return takes
