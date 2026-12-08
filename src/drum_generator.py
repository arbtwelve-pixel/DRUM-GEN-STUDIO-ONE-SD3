"""Odd-time prog/metal drum pattern generator for SD3.

Group-aware, accent-locked patterns supporting Meshuggah chugs (4-over-3, clockworks, rational, 13-style),
Tool ghosts and odd backbeats, djent/polymetric, blasts-to-groove, double-bass, ride/china/bell,
fills, periphery/tesseract/animals, and expanded style variants.
Five highly diverse takes per call with thematic consistency, bar-wise density/ghost evolution,
style cycling, and phrase-aware fills.
"""
from __future__ import annotations
from typing import Dict, List, Tuple
import random
import math

# GM drum map (SD3-compatible)
KICK = 36
SNARE = 38
SIDESTICK = 37
CLHAT = 42
OPENHAT = 46
PEDALHAT = 44
CRASH = 49
CHINA = 52
RIDE = 51
BELL = 53
FLOOR = 41
TOM_H = 50
TOM_M = 48
TOM_L = 45
RIDE2 = 59

STYLES = [
    "meshuggah_chug", "meshuggah_polymetric", "meshuggah_13", "meshuggah_open_poly", "meshuggah_4over3",
    "meshuggah_chug_poly", "meshuggah_odd_lock", "meshuggah_heavy_poly", "meshuggah_13style", "meshuggah_nyquist",
    "meshuggah_bleed", "meshuggah_clockworks", "meshuggah_rational", "meshuggah_obzen", "meshuggah_catch33",
    "tool_ghost_heavy", "tool_backbeat_odd", "tool_ride_ghost", "tool_odd_backbeat", "tool_polymetric",
    "tool_odd_ghost", "tool_ghost_cascade", "tool_odd_fill", "tool_lateralus", "tool_schism", "tool_fear",
    "djent_chug", "djent_poly", "djent_syncopated", "djent_open", "djent_13", "djent_ghost_poly",
    "djent_periphery", "periphery_ride", "periphery_china", "periphery_ghost", "periphery_poly",
    "periphery_odd", "periphery_tesseract", "periphery_reptile", "blast_groove", "blast_half",
    "blast_to_groove", "blast_double", "blast_odd", "double_bass_china", "double_bass_ride",
    "double_kick_poly", "double_bass_odd", "double_bass_poly", "math_rock", "math_poly",
    "math_odd_fill", "math_rock_fill", "math_rock_odd", "cascade_ghost", "open_hat_poly",
    "ghost_tom_cascade", "ghost_cascade", "cascade_poly", "open_hat_ghost", "open_hat_prog",
    "china_ride_blast", "fill_heavy", "polymetric_overlay", "ride_bell_prog", "ride_china_prog",
    "snare_ghost_odd", "kick_snare_lock", "open_close_hat", "floor_accent", "cascade_open",
    "math_odd_prog", "animals_poly", "animals_as_leaders", "tesseract_odd", "tesseract_one",
    "polyphia_odd", "plini_prog", "intervals_odd", "car_bomb_poly", "the_dillinger_escape_plan",
    "meshuggah_rational_lock", "tool_fear_inoculum", "periphery_marigold", "blast_china_odd",
]


def _bar_duration(num: int, den: int, bpm: float) -> float:
    """Seconds per bar for any numerator/denominator."""
    return (num / float(den)) * 4.0 * (60.0 / bpm)


def _group_positions(groups: List[int], bar_dur: float, num: int) -> Tuple[List[float], float]:
    """Absolute times (within bar) of group starts + unit grid."""
    unit = bar_dur / float(num)
    positions = []
    pos = 0.0
    for g in groups:
        positions.append(pos)
        pos += g * unit
    return positions, unit


def _make_pattern(style: str, groups: List[int], bar_dur: float, num: int, den: int,
                  rng: random.Random, density: float = 1.0, ghost_density: float = 0.4) -> List[Dict]:
    """Generate one bar of events for a style, locked to groups."""
    group_starts, unit = _group_positions(groups, bar_dur, num)
    events = []
    subdiv = max(2, den // 2)
    grid_step = unit / max(2.0, float(subdiv) / 1.8)
    if grid_step < 0.008:
        grid_step = unit / 4.0

    def add(t_rel: float, note: int, vel: int, dur: float = 0.04):
        if 0 <= t_rel < bar_dur:
            events.append({"time": t_rel, "note": note, "velocity": max(1, min(127, int(vel))), "duration": dur})

    # Strong group-start accents (prog lock)
    for i, gs in enumerate(group_starts):
        accent = 118 + rng.randint(-4, 9)
        if style.startswith("meshuggah") or style.startswith("djent"):
            add(gs, KICK, accent)
            if rng.random() < 0.78:
                add(gs + unit * 0.5, KICK, accent - 8)
            # Secondary lock
            off = unit * rng.choice([0.25, 0.5, 0.75])
            add(gs + off, SNARE if i % 2 else KICK, 94 + rng.randint(-10, 18))
        elif "tool" in style or "ghost" in style:
            add(gs, SNARE if i % 2 == 0 else KICK, accent - 6)
            for k in range(1, 9):
                if rng.random() < ghost_density * 0.82:
                    add(gs + unit * (k * 0.16), SIDESTICK, 22 + rng.randint(0, 36))
        elif "blast" in style:
            n_hits = int(density * 16)
            for j in range(n_hits):
                t = gs + j * (unit / 5.5)
                add(t, KICK if j % 2 == 0 else SNARE, 100 + rng.randint(-10, 18), 0.011)
        elif "double" in style:
            add(gs, KICK, accent)
            add(gs + unit * 0.25, KICK, accent - 5)
            if i % 2 == 0:
                add(gs, CHINA if "china" in style else RIDE, 94 + rng.randint(-10, 14), 0.38)
        else:
            add(gs, KICK if i % 2 == 0 else SNARE, accent)

    # Style-specific layers for authenticity and diversity
    if "clockworks" in style or "rational" in style or "nyquist" in style:
        for j in range(int(20 * density)):
            t = (j * unit * 0.25) % bar_dur
            if min(abs(t - gs) for gs in group_starts) > unit * 0.06:
                add(t, KICK, 84 + rng.randint(-12, 22))
                if j % 5 == 0:
                    add(t, SNARE, 76 + rng.randint(-10, 16))
    elif "car_bomb" in style or "dillinger" in style or "polymetric" in style:
        poly_period = bar_dur * rng.choice([0.62, 0.68, 0.75])
        for p in range(int(18 * density)):
            t = (p * poly_period / 8.5) % bar_dur
            if min(abs(t - gs) for gs in group_starts) > unit * 0.12:
                add(t, KICK, 82 + rng.randint(-12, 26))
                if rng.random() < 0.48:
                    add(t + 0.003, CHINA, 68 + rng.randint(0, 22))
    elif "4over3" in style or "13" in style or "poly" in style:
        poly_period = bar_dur * (3.0 / 4.0) if (num % 3 == 0 or "4over3" in style or "13" in style) else bar_dur * 0.68
        for p in range(int(14 * density)):
            t = (p * poly_period / 7.0) % bar_dur
            if min(abs(t - gs) for gs in group_starts) > unit * 0.15:
                add(t, KICK, 85 + rng.randint(-12, 22))
                if rng.random() < 0.52:
                    add(t + 0.003, CHINA if rng.random() < 0.6 else CRASH, 68 + rng.randint(0, 14))

    if "ride" in style or "periphery" in style or "tool" in style or "bell" in style:
        for j in range(int(10 * density)):
            t = j * (bar_dur / 8.5)
            note = BELL if rng.random() < 0.45 else RIDE
            add(t, note, 76 + rng.randint(-14, 24), 0.20)

    if "china" in style or "double" in style:
        for gs in group_starts[::2]:
            add(gs, CHINA, 96 + rng.randint(-10, 18), 0.40)
            add(gs + unit * 0.5, KICK, 110)

    if "open_hat" in style or "cascade" in style or "hat" in style or "open" in style:
        for j in range(int(16 * density)):
            t = j * (unit * 0.38)
            note = OPENHAT if j % 3 == 0 else CLHAT
            add(t, note, 64 + rng.randint(-12, 26), 0.020)

    # Phrase-aware fills (more likely near bar ends or every few bars handled upstream)
    if "fill" in style or rng.random() < 0.28:
        fill_start = bar_dur - unit * 3.2
        toms = [TOM_H, TOM_M, TOM_L, FLOOR, TOM_M, FLOOR, TOM_H, TOM_L, TOM_M]
        for k, tom in enumerate(toms):
            add(fill_start + k * unit * 0.26, tom, 88 + rng.randint(-18, 22), 0.042)
        add(bar_dur - 0.006, CRASH, 114)

    # Musical ghosts and hats (off-group preference)
    for j in range(int(22 * ghost_density)):
        base_gs = rng.choice(group_starts)
        offset = unit * rng.choice([0.20, 0.30, 0.45, 0.62, 0.72, 0.85, 0.92])
        t = (base_gs + offset) % bar_dur
        if min(abs(t - gs) for gs in group_starts) > unit * 0.08:
            add(t, SIDESTICK, 14 + rng.randint(0, 42), 0.005)
            if rng.random() < 0.58:
                add(t + 0.0012, CLHAT, 38 + rng.randint(-10, 28), 0.009)

    # Cull near-overlaps for cleanliness (preserve diversity)
    events.sort(key=lambda e: e["time"])
    cleaned = []
    last_t = -1.0
    last_note = -1
    for e in events:
        if e["time"] - last_t > 0.0035 or e["note"] not in (KICK, SNARE) or e["note"] != last_note:
            cleaned.append(e)
            last_t = e["time"]
            last_note = e["note"]
        elif rng.random() < 0.18:
            cleaned.append(e)
    return cleaned


def generate_variations(meter: Dict, bpm: float, n: int = 5, bars: int = 8) -> List[List[Dict]]:
    """Generate n distinct variation takes.

    Each take uses a different primary style family, density, ghost rate, and strong bar-wise modulation.
    Higher diversity via style cycling, density envelopes, phrase fills, and unique seeds.
    """
    num = int(meter.get("numerator", 7))
    den = int(meter.get("denominator", 8))
    groups = meter.get("groupings") or [num]
    if not isinstance(groups, list) or sum(groups) != num:
        groups = [num]

    bar_dur = _bar_duration(num, den, bpm)
    takes = []
    style_pool = STYLES[:]
    rng_base = random.Random(int(bpm * 1000) + num * 100 + den + n * 23 + 42)

    themes = [
        ("meshuggah_chug", 1.32, 0.13),
        ("tool_ghost_heavy", 0.64, 0.95),
        ("djent_poly", 1.22, 0.23),
        ("double_bass_china", 1.42, 0.07),
        ("math_rock", 0.74, 0.72),
        ("meshuggah_4over3", 1.28, 0.16),
        ("blast_to_groove", 1.18, 0.27),
        ("periphery_ride", 0.84, 0.52),
        ("open_hat_poly", 1.08, 0.35),
        ("ride_bell_prog", 0.76, 0.62),
        ("meshuggah_13style", 1.34, 0.11),
        ("tool_polymetric", 0.68, 0.91),
        ("double_bass_poly", 1.38, 0.09),
        ("cascade_open", 0.86, 0.52),
        ("math_rock_fill", 0.79, 0.67),
        ("periphery_ghost", 0.82, 0.60),
        ("meshuggah_chug_poly", 1.30, 0.15),
        ("tool_odd_ghost", 0.61, 0.97),
        ("djent_open", 1.20, 0.25),
        ("blast_double", 1.28, 0.17),
        ("cascade_poly", 0.89, 0.47),
        ("open_hat_ghost", 1.02, 0.50),
        ("math_odd_fill", 0.81, 0.65),
        ("double_bass_odd", 1.40, 0.08),
        ("meshuggah_heavy_poly", 1.36, 0.12),
        ("tool_ghost_cascade", 0.62, 0.96),
        ("djent_13", 1.24, 0.21),
        ("periphery_odd", 0.87, 0.48),
        ("blast_odd", 1.22, 0.23),
        ("open_hat_prog", 1.06, 0.39),
        ("math_rock_odd", 0.78, 0.68),
        ("cascade_ghost", 0.85, 0.55),
        ("meshuggah_nyquist", 1.38, 0.10),
        ("tool_lateralus", 0.66, 0.93),
        ("animals_poly", 1.14, 0.32),
        ("tesseract_odd", 0.91, 0.55),
        ("meshuggah_obzen", 1.40, 0.09),
        ("periphery_tesseract", 0.83, 0.58),
        ("djent_periphery", 1.18, 0.29),
        ("meshuggah_bleed", 1.33, 0.14),
        ("meshuggah_clockworks", 1.44, 0.08),
        ("meshuggah_rational", 1.36, 0.12),
        ("tool_schism", 0.60, 0.98),
        ("periphery_reptile", 0.88, 0.50),
        ("tesseract_one", 0.84, 0.58),
        ("animals_as_leaders", 1.12, 0.35),
        ("car_bomb_poly", 1.40, 0.10),
        ("the_dillinger_escape_plan", 1.24, 0.19),
        ("polyphia_odd", 0.71, 0.70),
        ("plini_prog", 0.66, 0.65),
        ("intervals_odd", 0.78, 0.60),
        ("meshuggah_rational_lock", 1.42, 0.09),
        ("tool_fear_inoculum", 0.63, 0.96),
        ("periphery_marigold", 0.86, 0.54),
        ("blast_china_odd", 1.26, 0.20),
    ]

    for i in range(n):
        theme_style, base_dens, base_ghost = themes[i % len(themes)]
        dens = base_dens * rng_base.uniform(0.55, 1.50)
        ghost = base_ghost * rng_base.uniform(0.40, 1.60)
        style = theme_style if rng_base.random() < 0.68 else rng_base.choice(style_pool)
        take_rng = random.Random(rng_base.randint(0, 10**9))

        all_events = []
        for b in range(bars):
            # Stronger density envelope and ghost modulation for diversity
            bar_dens = dens * (0.45 + 0.80 * math.sin(b * 0.65 + i * 0.55))
            bar_ghost = ghost * (0.30 + 1.15 * take_rng.random())
            # Higher style cycling chance for diversity while preserving theme
            bar_style = style if take_rng.random() < 0.38 else take_rng.choice(style_pool)
            # Occasional fill emphasis every 4 bars or randomly
            if b % 4 == 3 or take_rng.random() < 0.12:
                bar_style = bar_style + "_fill" if "fill" not in bar_style else bar_style
            bar_events = _make_pattern(bar_style, groups, bar_dur, num, den, take_rng, bar_dens, bar_ghost)
            for e in bar_events:
                e["time"] += b * bar_dur
            all_events.extend(bar_events)

        all_events.sort(key=lambda e: e["time"])
        takes.append(all_events)

    return takes


__all__ = ["generate_variations"]
