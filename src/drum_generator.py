"""Odd-time prog/metal drum pattern generator for SD3.

Group-aware, accent-locked patterns supporting Meshuggah chugs, Tool ghosts,
djent polymetrics, blasts-to-groove, double-bass, ride/china, fills, and expanded style variants.
Five highly diverse takes per call with thematic consistency and bar-wise evolution.
Expanded style pool, more unique handlers, stronger group-locked accents, higher diversity themes.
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
RIDE2 = 59  # alternate ride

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
    # Base grid: 16th-ish relative to denominator
    subdiv = max(2, den // 2)
    # Fixed grid step relative to unit for cleaner placement
    grid_step = unit / max(2.0, float(subdiv) / 2.0)
    if grid_step < 0.010:
        grid_step = unit / 4.0

    def add(t_rel: float, note: int, vel: int, dur: float = 0.04):
        if 0 <= t_rel < bar_dur:
            events.append({"time": t_rel, "note": note, "velocity": max(1, min(127, int(vel))), "duration": dur})

    # Accent on group starts (core prog lock)
    for i, gs in enumerate(group_starts):
        accent = 120 + rng.randint(-3, 10)  # strong group-locked accents for metal punch
        if style.startswith("meshuggah") or style.startswith("djent"):
            add(gs, KICK, accent)
            if rng.random() < 0.82:
                add(gs + unit * 0.5, KICK, accent - 6)
            add(gs + unit * rng.choice([0.25, 0.5, 0.75]), SNARE if i % 2 else KICK, 96 + rng.randint(-8, 16))
        elif "tool" in style or "ghost" in style:
            add(gs, SNARE if i % 2 == 0 else KICK, accent - 4)
            for k in range(1, 8):
                if rng.random() < ghost_density * 0.78:
                    add(gs + unit * (k * 0.18), SIDESTICK, 24 + rng.randint(0, 32))
        elif "blast" in style:
            for j in range(int(density * 15)):
                t = gs + j * (unit / 5.2)
                add(t, KICK if j % 2 == 0 else SNARE, 102 + rng.randint(-8, 16), 0.012)
        elif "double" in style:
            add(gs, KICK, accent)
            add(gs + unit * 0.25, KICK, accent - 6)
            if i % 2 == 0:
                add(gs, CHINA if "china" in style else RIDE, 96 + rng.randint(-8, 12), 0.40)
        else:
            add(gs, KICK if i % 2 == 0 else SNARE, accent)

    # Style-specific fills and layers
    if "clockworks" in style or "rational" in style:
        # Tight 16th-style locks with occasional poly
        for j in range(int(18 * density)):
            t = (j * unit * 0.25) % bar_dur
            if min(abs(t - gs) for gs in group_starts) > unit * 0.08:
                add(t, KICK, 86 + rng.randint(-10, 20))
                if j % 4 == 0:
                    add(t, SNARE, 78 + rng.randint(-8, 14))
    elif "car_bomb" in style or "dillinger" in style:
        # Extreme polymetric overlay
        poly_period = bar_dur * 0.68
        for p in range(int(16 * density)):
            t = (p * poly_period / 9.0) % bar_dur
            if min(abs(t - gs) for gs in group_starts) > unit * 0.15:
                add(t, KICK, 84 + rng.randint(-10, 24))
                if rng.random() < 0.45:
                    add(t + 0.004, CHINA, 70 + rng.randint(0, 20))
    elif "poly" in style or "meshuggah" in style or "4over3" in style or "13" in style:
        poly_period = bar_dur * (3.0 / 4.0) if (num % 3 == 0 or '4over3' in style or '13' in style) else bar_dur * 0.70
        for p in range(int(13 * density)):
            t = (p * poly_period / 7.5) % bar_dur
            if min(abs(t - gs) for gs in group_starts) > unit * 0.18:
                add(t, KICK, 86 + rng.randint(-10, 20))
                if rng.random() < 0.50:
                    add(t + 0.004, CHINA if rng.random() < 0.55 else CRASH, 70)

    if "ride" in style or "periphery" in style or "tool" in style or "bell" in style:
        for j in range(int(9 * density)):
            t = j * (bar_dur / 8.0)
            note = BELL if rng.random() < 0.42 else RIDE
            add(t, note, 78 + rng.randint(-12, 22), 0.22)

    if "china" in style or "double" in style:
        for gs in group_starts[::2]:
            add(gs, CHINA, 98 + rng.randint(-8, 16), 0.42)
            add(gs + unit * 0.5, KICK, 112)

    if "open_hat" in style or "cascade" in style or "hat" in style or "open" in style:
        for j in range(int(15 * density)):
            t = j * (unit * 0.40)
            note = OPENHAT if j % 3 == 0 else CLHAT
            add(t, note, 66 + rng.randint(-10, 24), 0.022)

    if "fill" in style or rng.random() < 0.32:
        fill_start = bar_dur - unit * 3.5
        toms = [TOM_H, TOM_M, TOM_L, FLOOR, TOM_M, FLOOR, TOM_H, TOM_L]
        for k, tom in enumerate(toms):
            add(fill_start + k * unit * 0.28, tom, 90 + rng.randint(-16, 20), 0.045)
        add(bar_dur - 0.008, CRASH, 116)

    # Extra ghosts and hats for density, more musical placement (prefer off-beats, avoid group starts)
    for j in range(int(20 * ghost_density)):
        # Prefer positions near mid-group or off-group
        base_gs = rng.choice(group_starts)
        offset = unit * rng.choice([0.22, 0.33, 0.48, 0.66, 0.75, 0.88])
        t = (base_gs + offset) % bar_dur
        if min(abs(t - gs) for gs in group_starts) > unit * 0.10:
            add(t, SIDESTICK, 16 + rng.randint(0, 40), 0.006)
            if rng.random() < 0.55:
                add(t + 0.0015, CLHAT, 40 + rng.randint(-8, 26), 0.010)

    # Cull overlapping slightly for cleanliness
    events.sort(key=lambda e: e["time"])
    cleaned = []
    last_t = -1.0
    for e in events:
        if e["time"] - last_t > 0.004 or e["note"] not in (KICK, SNARE):
            cleaned.append(e)
            last_t = e["time"]
        elif rng.random() < 0.22:
            cleaned.append(e)
    return cleaned


def generate_variations(meter: Dict, bpm: float, n: int = 5, bars: int = 8) -> List[List[Dict]]:
    """Generate n distinct variation takes.

    Each take uses a different primary style family, density, ghost rate, and bar-wise modulation.
    Expanded themes for higher diversity while keeping thematic identity. More style cycling and unique seeds.
    """
    num = int(meter.get("numerator", 7))
    den = int(meter.get("denominator", 8))
    groups = meter.get("groupings") or [num]
    if not isinstance(groups, list) or sum(groups) != num:
        groups = [num]

    bar_dur = _bar_duration(num, den, bpm)
    takes = []
    style_pool = STYLES[:]
    rng_base = random.Random(int(bpm * 1000) + num * 100 + den + n * 19)

    themes = [
        ("meshuggah_chug", 1.30, 0.14),
        ("tool_ghost_heavy", 0.66, 0.94),
        ("djent_poly", 1.20, 0.24),
        ("double_bass_china", 1.40, 0.08),
        ("math_rock", 0.76, 0.70),
        ("meshuggah_4over3", 1.26, 0.17),
        ("blast_to_groove", 1.16, 0.28),
        ("periphery_ride", 0.86, 0.50),
        ("open_hat_poly", 1.06, 0.36),
        ("ride_bell_prog", 0.78, 0.60),
        ("meshuggah_13style", 1.32, 0.12),
        ("tool_polymetric", 0.70, 0.90),
        ("double_bass_poly", 1.36, 0.10),
        ("cascade_open", 0.88, 0.50),
        ("math_rock_fill", 0.81, 0.65),
        ("periphery_ghost", 0.84, 0.58),
        ("meshuggah_chug_poly", 1.28, 0.16),
        ("tool_odd_ghost", 0.63, 0.96),
        ("djent_open", 1.18, 0.26),
        ("blast_double", 1.26, 0.18),
        ("cascade_poly", 0.91, 0.45),
        ("open_hat_ghost", 1.00, 0.51),
        ("math_odd_fill", 0.83, 0.63),
        ("double_bass_odd", 1.38, 0.09),
        ("meshuggah_heavy_poly", 1.34, 0.13),
        ("tool_ghost_cascade", 0.64, 0.95),
        ("djent_13", 1.22, 0.22),
        ("periphery_odd", 0.89, 0.46),
        ("blast_odd", 1.20, 0.24),
        ("open_hat_prog", 1.04, 0.40),
        ("math_rock_odd", 0.80, 0.66),
        ("cascade_ghost", 0.87, 0.53),
        ("meshuggah_nyquist", 1.36, 0.11),
        ("tool_lateralus", 0.68, 0.92),
        ("animals_poly", 1.12, 0.33),
        ("tesseract_odd", 0.93, 0.53),
        ("meshuggah_obzen", 1.38, 0.10),
        ("periphery_tesseract", 0.85, 0.56),
        ("djent_periphery", 1.16, 0.30),
        ("meshuggah_bleed", 1.31, 0.15),
        ("meshuggah_clockworks", 1.42, 0.09),
        ("meshuggah_rational", 1.34, 0.13),
        ("tool_schism", 0.62, 0.97),
        ("periphery_reptile", 0.90, 0.48),
        ("tesseract_one", 0.86, 0.56),
        ("animals_as_leaders", 1.10, 0.36),
        ("car_bomb_poly", 1.38, 0.11),
        ("the_dillinger_escape_plan", 1.22, 0.20),
        ("polyphia_odd", 0.73, 0.68),
        ("plini_prog", 0.68, 0.63),
        ("intervals_odd", 0.80, 0.58),
    ]

    for i in range(n):
        theme_style, base_dens, base_ghost = themes[i % len(themes)]
        dens = base_dens * rng_base.uniform(0.60, 1.45)
        ghost = base_ghost * rng_base.uniform(0.45, 1.55)
        style = theme_style if rng_base.random() < 0.72 else rng_base.choice(style_pool)
        take_rng = random.Random(rng_base.randint(0, 10**9))

        all_events = []
        for b in range(bars):
            bar_dens = dens * (0.50 + 0.75 * math.sin(b * 0.70 + i * 0.60))
            bar_ghost = ghost * (0.35 + 1.05 * take_rng.random())
            # Higher chance of style cycling within take for diversity
            bar_style = style if take_rng.random() < 0.42 else take_rng.choice(style_pool)
            bar_events = _make_pattern(bar_style, groups, bar_dur, num, den, take_rng, bar_dens, bar_ghost)
            for e in bar_events:
                e["time"] += b * bar_dur
            all_events.extend(bar_events)

        all_events.sort(key=lambda e: e["time"])
        takes.append(all_events)

    return takes


__all__ = ["generate_variations"]
