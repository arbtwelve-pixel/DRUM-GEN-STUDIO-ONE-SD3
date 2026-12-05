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
    "splash": 55,
}


def _humanize(t: float, vel: int, rng: random.Random, amount: float = 0.006) -> tuple:
    """Slight timing and velocity humanization, tighter for authenticity."""
    dt = rng.uniform(-amount, amount)
    dv = rng.randint(-6, 6)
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
    rng = random.Random(variation * 73 + 529)

    # Expanded variation parameters for more diversity
    ghost_prob = 0.02 + 0.50 * (variation % 17) / 16.0
    double_kick_prob = 0.02 + 0.65 * ((variation % 13) / 12.0)
    hat_styles = [
        "closed", "open", "ride", "pedal_mix", "china_mix", "open_ride", "sparse_hat",
        "bell_accent", "half_open", "ride_china", "crash_accent", "washes", "linear_hat",
        "quarter_ride", "sparse_china", "pedal_only", "open_sparse", "ride_bell_mix",
        "half_time_ride", "ghost_hat", "splash_mix", "open_pedal", "china_ride_bell"
    ]
    hat_style = hat_styles[variation % len(hat_styles)]
    fill_styles = [
        "toms", "snare_flams", "mixed", "kick_snare", "rolls", "china_fill", "tom_roll",
        "linear", "flam_toms", "snare_tom", "double_stop", "kick_tom", "blast_fill",
        "china_crash", "tom_flam_roll", "snare_roll", "linear_kick", "poly_fill",
        "tom_snare_flam", "odd_group_fill", "rim_roll", "china_tom", "kick_flam"
    ]
    fill_style = variation % len(fill_styles)
    density = 0.12 + 0.78 * ((variation % 18) / 17.0)
    syncopation = 0.0 + 0.62 * (variation % 13) / 12.0
    kick_patterns = [
        "group", "gallop", "straight", "sparse", "chug", "double_group", "syncopated",
        "djent", "prog_accent", "odd_group", "blast_kick", "polyrhythm", "chug_gallop",
        "triplet", "poly_hint", "odd_chug", "double_poly", "prog_chug", "half_gallop",
        "accent_sparse", "odd_poly"
    ]
    kick_pattern = kick_patterns[variation % len(kick_patterns)]
    blast_variant = variation % 12
    snare_style = [
        "backbeat", "syncopated", "rim_heavy", "ghost_rich", "linear", "prog_odd",
        "offbeat", "rim_ghost", "ghost_sync", "prog_rim", "odd_backbeat", "sparse_rim"
    ][variation % 12]
    swing = 0.0 if variation % 8 != 3 else 0.010  # occasional subtle swing

    num_eighths = sum(groupings) or int(num * 8 / den)

    # Style-specific adjustments
    is_blast = style in ("blast",) or variation % 13 == 5
    is_half = style == "half"
    is_djent = style == "djent" or kick_pattern in ("djent", "prog_chug")
    is_prog_odd = style == "prog_odd" or snare_style in ("prog_odd", "odd_backbeat")
    is_groove = style == "groove"

    for bar in range(bars):
        bar_start = t
        # Occasional crash / china / splash on bar or every other, varied
        if bar % 2 == 0 or (variation % 3 == 1 and bar == 0) or (variation % 4 == 2 and bar % 4 == 0) or (variation % 5 == 3 and bar % 3 == 0) or (variation % 6 == 4 and bar % 5 == 0) or (variation % 7 == 5 and bar % 6 == 0):
            cym = NOTES["china"] if (hat_style in ("china_mix", "ride_china", "china_ride_bell") or fill_style == 5) and rng.random() < 0.60 else (
                NOTES["splash"] if hat_style == "splash_mix" and rng.random() < 0.4 else (
                    NOTES["crash"] if variation % 2 == 0 else NOTES["crash2"]))
            ht, hv = _humanize(t, 98 + rng.randint(-5, 10), rng, 0.0012)
            events.append({"time": ht, "note": cym, "velocity": hv, "duration": 0.28})

        if is_blast:
            # Blast / double-time variants with more options
            steps = max(8, num_eighths * 2)
            for s in range(steps):
                st = t + s * (eighth / 2)
                if blast_variant == 0:
                    # Traditional alternating
                    if s % 2 == 0:
                        note = NOTES["kick_open"] if rng.random() < 0.25 else NOTES["kick"]
                        ht, hv = _humanize(st, 116, rng)
                        events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.015})
                    else:
                        sn = NOTES["snare_rim"] if rng.random() < 0.40 else NOTES["snare"]
                        ht, hv = _humanize(st, 108, rng)
                        events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.015})
                elif blast_variant == 1:
                    # Gravity / kick-heavy
                    if s % 4 != 3:
                        note = NOTES["kick"]
                        ht, hv = _humanize(st, 118 if s % 2 == 0 else 100, rng)
                        events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.014})
                    if s % 2 == 1:
                        sn = NOTES["snare"]
                        ht, hv = _humanize(st, 104, rng)
                        events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.014})
                elif blast_variant == 2:
                    # Snare-led
                    sn = NOTES["snare_rim"] if s % 2 == 0 else NOTES["snare"]
                    ht, hv = _humanize(st, 112, rng)
                    events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.014})
                    if s % 2 == 1:
                        note = NOTES["kick"]
                        ht, hv = _humanize(st, 104, rng)
                        events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.014})
                elif blast_variant == 3:
                    # Hybrid with open kicks
                    if s % 2 == 0:
                        note = NOTES["kick_open"] if rng.random() < 0.35 else NOTES["kick"]
                        ht, hv = _humanize(st, 114, rng)
                        events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.016})
                    if s % 3 != 2:
                        sn = NOTES["snare"]
                        ht, hv = _humanize(st, 100, rng)
                        events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.016})
                elif blast_variant == 4:
                    # Sparse blast / prog blast
                    if s % 3 == 0:
                        note = NOTES["kick"]
                        ht, hv = _humanize(st, 112, rng)
                        events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.017})
                    if s % 2 == 1:
                        sn = NOTES["snare_rim"]
                        ht, hv = _humanize(st, 104, rng)
                        events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.017})
                elif blast_variant == 5:
                    # Extreme / 32nd-ish
                    if s % 2 == 0:
                        note = NOTES["kick"]
                        ht, hv = _humanize(st, 110, rng)
                        events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.010})
                    sn = NOTES["snare"] if s % 4 != 3 else NOTES["snare_rim"]
                    ht, hv = _humanize(st, 97, rng)
                    events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.010})
                elif blast_variant == 6:
                    # Double-bass blast
                    note = NOTES["kick"] if s % 2 == 0 else NOTES["kick_open"]
                    ht, hv = _humanize(st, 114, rng)
                    events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.013})
                    if s % 2 == 1:
                        sn = NOTES["snare"]
                        ht, hv = _humanize(st, 106, rng)
                        events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.013})
                elif blast_variant == 7:
                    # Hybrid sparse extreme
                    if s % 4 == 0 or s % 4 == 1:
                        note = NOTES["kick"]
                        ht, hv = _humanize(st, 108, rng)
                        events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.012})
                    if s % 2 == 1:
                        sn = NOTES["snare_rim"]
                        ht, hv = _humanize(st, 100, rng)
                        events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.012})
                else:
                    # Prog-ish blast with group accents
                    if s % 2 == 0:
                        note = NOTES["kick"]
                        ht, hv = _humanize(st, 115 if (s // 2) % num_eighths == 0 else 100, rng)
                        events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.014})
                    if s % 2 == 1:
                        sn = NOTES["snare"]
                        ht, hv = _humanize(st, 105, rng)
                        events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.014})
                # Hats / ride
                if rng.random() < 0.55:
                    hnote = NOTES["hat_closed"] if hat_style not in ("ride", "bell_accent", "ride_china", "ride_bell_mix") else NOTES["ride"]
                    ht, hv = _humanize(st, 28 + rng.randint(0, 40), rng, 0.003)
                    events.append({"time": ht, "note": hnote, "velocity": hv, "duration": 0.008})
        else:
            # Standard metal / prog / djent / half / groove with expanded patterns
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
                    elif kick_pattern == "syncopated" and (sub == 0 or (sub > 0 and rng.random() < 0.42)):
                        do_kick = True
                    elif kick_pattern == "djent" and (sub == 0 or (g >= 3 and sub == 2 and rng.random() < 0.70)):
                        do_kick = True
                    elif kick_pattern == "prog_accent" and (sub == 0 or (g_idx % 2 == 0 and sub == g // 2)):
                        do_kick = True
                    elif kick_pattern == "odd_group" and (sub == 0 or (g >= 3 and sub == g - 2)):
                        do_kick = True
                    elif kick_pattern == "blast_kick" and sub % 2 == 0:
                        do_kick = True
                    elif kick_pattern == "polyrhythm" and (sub == 0 or (pos % 3 == 0)):
                        do_kick = True
                    elif kick_pattern == "chug_gallop" and (sub == 0 or sub == 1 or (g >= 4 and sub == g-1)):
                        do_kick = True
                    elif kick_pattern == "triplet" and (sub % 3 == 0 or (g >= 3 and sub == g-1)):
                        do_kick = True
                    elif kick_pattern == "poly_hint" and (sub == 0 or pos % 3 == 1):
                        do_kick = True
                    elif kick_pattern == "odd_chug" and (sub == 0 or (sub == 1 and g % 2 == 1)):
                        do_kick = True
                    elif kick_pattern == "double_poly" and (sub == 0 or sub == 1 or pos % 5 == 0):
                        do_kick = True
                    elif kick_pattern == "prog_chug" and (sub == 0 or (sub == 1 and rng.random() < 0.6) or (g >= 3 and sub == g//2)):
                        do_kick = True
                    elif kick_pattern == "half_gallop" and (sub == 0 or (g >= 3 and sub == 1)):
                        do_kick = True
                    elif kick_pattern == "accent_sparse" and (sub == 0 and g_idx % 3 != 1):
                        do_kick = True
                    elif kick_pattern == "odd_poly" and (sub == 0 or (pos % 4 == 2)):
                        do_kick = True
                    if rng.random() < double_kick_prob and sub == g - 1:
                        do_kick = True
                    if do_kick or (rng.random() < syncopation and sub > 0):
                        note = NOTES["kick_open"] if (variation % 5 == 1 and sub == 0) else NOTES["kick"]
                        ht, hv = _humanize(st + (swing if pos % 2 else 0), 122 if sub == 0 else 86, rng)
                        events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.030})
                    # Snare: classic backbeat adapted to odd meter + style variants
                    backbeat_like = (pos % 4 == 2) or (num in (5, 7) and pos in (3, 4, 6)) or (
                        g_idx == len(groupings) // 2 and sub == g // 2)
                    if is_prog_odd:
                        backbeat_like = backbeat_like or (g_idx == 0 and sub == 0) or (pos % 5 == 2) or (g_idx == len(groupings)-1 and sub == 0)
                    if is_groove:
                        backbeat_like = (pos % 4 == 2) or (pos % 3 == 1)
                    if snare_style == "backbeat":
                        do_snare = backbeat_like
                    elif snare_style == "syncopated":
                        do_snare = backbeat_like or (rng.random() < syncopation * 0.65)
                    elif snare_style == "rim_heavy":
                        do_snare = backbeat_like
                    elif snare_style == "ghost_rich":
                        do_snare = backbeat_like or (rng.random() < 0.22)
                    elif snare_style == "linear":
                        do_snare = (pos % 3 == 1) or backbeat_like
                    elif snare_style == "offbeat":
                        do_snare = (pos % 4 == 1) or backbeat_like
                    elif snare_style == "rim_ghost":
                        do_snare = backbeat_like or (rng.random() < 0.14)
                    elif snare_style == "odd_backbeat":
                        do_snare = backbeat_like or (g_idx % 2 == 1 and sub == 0)
                    elif snare_style == "sparse_rim":
                        do_snare = backbeat_like and rng.random() < 0.7
                    else:  # prog_odd / ghost_sync etc.
                        do_snare = backbeat_like or (sub == 0 and g_idx % 2 == 1)
                    if do_snare and not is_half:
                        sn = NOTES["snare_rim"] if (snare_style in ("rim_heavy", "rim_ghost", "sparse_rim") or rng.random() < 0.32) else NOTES["snare"]
                        ht, hv = _humanize(st, 114, rng)
                        events.append({"time": ht, "note": sn, "velocity": hv, "duration": 0.030})
                    # Hats / ride / pedal / open / sparse / bell / half-open / more
                    if rng.random() < density and not is_half:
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
                        elif hat_style == "half_open":
                            hnote = NOTES["hat_open"] if pos % 4 == 2 else NOTES["hat_closed"]
                        elif hat_style == "ride_china":
                            hnote = NOTES["china"] if pos % 8 == 0 else NOTES["ride"]
                        elif hat_style == "crash_accent" and pos % 16 == 0:
                            hnote = NOTES["crash"]
                        elif hat_style == "washes":
                            hnote = NOTES["hat_open"] if pos % 2 == 0 else NOTES["hat_closed"]
                        elif hat_style == "linear_hat":
                            hnote = NOTES["hat_closed"] if pos % 3 != 0 else NOTES["ride"]
                        elif hat_style == "quarter_ride":
                            hnote = NOTES["ride"] if pos % 4 == 0 else NOTES["hat_closed"]
                        elif hat_style == "sparse_china":
                            hnote = NOTES["china"] if pos % 8 == 0 else None
                        elif hat_style == "pedal_only":
                            hnote = NOTES["hat_pedal"]
                        elif hat_style == "open_sparse":
                            hnote = NOTES["hat_open"] if pos % 4 == 0 else None
                        elif hat_style == "ride_bell_mix":
                            hnote = NOTES["ride_bell"] if pos % 4 == 0 else NOTES["ride"]
                        elif hat_style == "half_time_ride":
                            hnote = NOTES["ride"] if pos % 2 == 0 else None
                        elif hat_style == "ghost_hat":
                            hnote = NOTES["hat_closed"] if rng.random() < 0.4 else None
                        elif hat_style == "splash_mix" and pos % 8 == 0:
                            hnote = NOTES["splash"]
                        elif hat_style == "open_pedal":
                            hnote = NOTES["hat_pedal"] if pos % 4 == 3 else NOTES["hat_open"]
                        elif hat_style == "china_ride_bell":
                            hnote = NOTES["china"] if pos % 12 == 0 else (NOTES["ride_bell"] if pos % 4 == 0 else NOTES["ride"])
                        else:
                            hnote = NOTES["hat_closed"]
                        if hnote is not None:
                            ht, hv = _humanize(st, 28 + rng.randint(0, 55), rng, 0.005)
                            events.append({"time": ht, "note": hnote, "velocity": hv, "duration": 0.012})
                    pos += 1

            # Fill near end of bar or on selected variations
            if bar == bars - 1 or (variation % 5 == 3 and bar % 4 == 3) or (variation % 6 == 2 and bar % 3 == 2) or (variation % 7 == 4 and bar % 5 == 4) or (variation % 8 == 5 and bar % 2 == 1) or (variation % 9 == 6 and bar % 4 == 2) or (variation % 11 == 7 and bar % 3 == 1):
                fill_len = 4 if fill_style not in (2, 6, 7) else 6
                if fill_style in (4, 6, 8, 10, 14, 15):
                    fill_len = 8
                if fill_style in (19, 20):
                    fill_len = max(4, num_eighths // 2)
                fill_start = t + max(0, num_eighths - fill_len // 2) * eighth
                toms = [NOTES["tom_hi"], NOTES["tom_mid"], NOTES["tom_low"], NOTES["floor"]]
                for f in range(fill_len):
                    ft = fill_start + f * (eighth / 2)
                    if fill_style == 1:
                        note = NOTES["snare"] if f % 2 == 0 else NOTES["snare_sidestick"]
                        vel = 98 if f % 2 == 0 else 38
                    elif fill_style == 3:
                        note = NOTES["kick"] if f % 2 == 0 else NOTES["snare"]
                        vel = 110
                    elif fill_style == 4:
                        note = NOTES["snare"]
                        vel = 68 + (f % 4) * 14
                    elif fill_style == 5:
                        note = NOTES["china"] if f % 3 == 0 else NOTES["snare"]
                        vel = 94
                    elif fill_style == 6:
                        note = toms[f % len(toms)]
                        vel = 70 + (f % 3) * 16
                    elif fill_style == 7:
                        # Linear style fill
                        note = toms[f % len(toms)] if f % 2 == 0 else NOTES["snare"]
                        vel = 80 + rng.randint(0, 18)
                    elif fill_style == 8:
                        # Flam toms
                        note = toms[f % len(toms)]
                        vel = 78 + (f % 2) * 20
                    elif fill_style == 9:
                        note = NOTES["snare"] if f % 2 == 0 else toms[f % len(toms)]
                        vel = 84 + rng.randint(0, 12)
                    elif fill_style == 10:
                        # Double stop
                        note = toms[f % len(toms)]
                        vel = 85
                    elif fill_style == 11:
                        note = NOTES["kick"] if f % 3 == 0 else toms[f % len(toms)]
                        vel = 90
                    elif fill_style == 12:
                        # blast_fill
                        note = NOTES["snare"] if f % 2 == 0 else NOTES["kick"]
                        vel = 105
                    elif fill_style == 13:
                        # china_crash
                        note = NOTES["china"] if f % 4 == 0 else NOTES["crash"]
                        vel = 100
                    elif fill_style == 14:
                        # tom_flam_roll
                        note = toms[f % len(toms)]
                        vel = 72 + (f % 3) * 12
                    elif fill_style == 15:
                        # snare_roll
                        note = NOTES["snare"]
                        vel = 62 + (f % 5) * 10
                    elif fill_style == 16:
                        note = NOTES["kick"] if f % 2 == 0 else NOTES["snare"]
                        vel = 95
                    elif fill_style == 17:
                        # poly_fill
                        note = toms[f % len(toms)] if f % 3 != 0 else NOTES["snare"]
                        vel = 80
                    elif fill_style == 18:
                        note = NOTES["snare"] if f % 2 == 0 else toms[(f//2) % len(toms)]
                        vel = 88
                    elif fill_style == 19:
                        # odd_group_fill
                        note = toms[f % len(toms)] if f % 3 != 1 else NOTES["snare_rim"]
                        vel = 76 + (f % 4) * 8
                    elif fill_style == 20:
                        # rim_roll
                        note = NOTES["snare_rim"]
                        vel = 70 + (f % 4) * 12
                    elif fill_style == 21:
                        # china_tom
                        note = NOTES["china"] if f % 4 == 0 else toms[f % len(toms)]
                        vel = 82
                    elif fill_style == 22:
                        # kick_flam
                        note = NOTES["kick"] if f % 2 == 0 else NOTES["snare"]
                        vel = 100
                    else:
                        note = toms[f % len(toms)]
                        vel = 76 + rng.randint(0, 20)
                    ht, hv = _humanize(ft, vel, rng)
                    events.append({"time": ht, "note": note, "velocity": hv, "duration": 0.020})
                    # Occasional flam on fill
                    if fill_style in (1, 8, 14, 22) and f % 2 == 0 and rng.random() < 0.65:
                        ft_flam = ft - 0.010
                        if ft_flam > 0:
                            ht2, hv2 = _humanize(ft_flam, vel - 18, rng, 0.001)
                            events.append({"time": ht2, "note": note, "velocity": hv2, "duration": 0.008})
                    # Double stop extra note
                    if fill_style == 10 and f % 2 == 0:
                        extra = toms[(f + 1) % len(toms)]
                        ht3, hv3 = _humanize(ft + 0.002, vel - 10, rng, 0.001)
                        events.append({"time": ht3, "note": extra, "velocity": hv3, "duration": 0.018})

        t += num_eighths * eighth

    # Ghost notes on snare (more realistic placement relative to main hits)
    if ghost_prob > 0:
        snare_times = [e["time"] for e in events if e["note"] in (NOTES["snare"], NOTES["snare_rim"])]
        for st in snare_times:
            if rng.random() < ghost_prob:
                gt = st - eighth * 0.16
                if gt > 0:
                    ht, hv = _humanize(gt, 14 + rng.randint(0, 28), rng, 0.002)
                    events.append({"time": ht, "note": NOTES["snare_sidestick"], "velocity": hv, "duration": 0.006})
            # Occasional flam
            if rng.random() < ghost_prob * 0.40:
                ft = st - 0.008
                if ft > 0:
                    ht, hv = _humanize(ft, 55, rng, 0.001)
                    events.append({"time": ht, "note": NOTES["snare"], "velocity": hv, "duration": 0.010})

    return sorted(events, key=lambda x: x["time"])


def generate_variations(meter: Dict, bpm: float, n: int = 5, bars: int = 8) -> List[List[Dict]]:
    styles = [
        "metal", "prog", "metal", "half", "blast", "djent", "prog", "metal",
        "prog_odd", "metal", "groove", "djent", "blast", "prog_odd", "groove", "metal"
    ]
    takes = []
    for v in range(n):
        style = styles[v % len(styles)]
        takes.append(generate_pattern(meter, bpm, bars=bars, style=style, variation=v))
    return takes
