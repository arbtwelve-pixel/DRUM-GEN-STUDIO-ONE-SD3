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
    "meshuggah_chug_poly", "meshuggah_odd_lock", "tool_ghost_heavy", "tool_backbeat_odd", "tool_ride_ghost",
    "tool_odd_backbeat", "tool_polymetric", "tool_odd_ghost", "djent_chug", "djent_poly", "djent_syncopated",
    "djent_open", "periphery_ride", "periphery_china", "periphery_ghost", "periphery_poly",
    "blast_groove", "blast_half", "blast_to_groove", "blast_double", "double_bass_china", "double_bass_ride",
    "double_kick_poly", "double_bass_odd", "math_rock", "math_poly", "math_odd_fill", "cascade_ghost",
    "open_hat_poly", "ghost_tom_cascade", "ghost_cascade", "cascade_poly", "open_hat_ghost",
    "china_ride_blast", "fill_heavy", "polymetric_overlay", "ride_bell_prog", "ride_china_prog",
    "snare_ghost_odd", "kick_snare_lock", "open_close_hat", "floor_accent", "math_rock_fill",
    "cascade_open", "double_bass_poly", "meshuggah_13style", "tool_odd_fill", "djent_ghost_poly",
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
    grid_step = unit / (subdiv / max(1, den / 4.0))
    if grid_step < 0.012:
        grid_step = unit / 4.0

    def add(t_rel: float, note: int, vel: int, dur: float = 0.04):
        if 0 <= t_rel < bar_dur:
            events.append({"time": t_rel, "note": note, "velocity": max(1, min(127, int(vel))), "duration": dur})

    # Accent on group starts (core prog lock)
    for i, gs in enumerate(group_starts):
        accent = 118 + rng.randint(-6, 12)  # stronger group-locked accents
        if style.startswith("meshuggah") or style.startswith("djent"):
            add(gs, KICK, accent)
            if rng.random() < 0.85:
                add(gs + unit * 0.5, KICK, accent - 8)
            add(gs + unit * rng.choice([0.25, 0.5, 0.75]), SNARE if i % 2 else KICK, 98 + rng.randint(-10, 18))
        elif "tool" in style or "ghost" in style:
            add(gs, SNARE if i % 2 == 0 else KICK, accent - 6)
            for k in range(1, 7):
                if rng.random() < ghost_density * 0.75:
                    add(gs + unit * (k * 0.20), SIDESTICK, 26 + rng.randint(0, 30))
        elif "blast" in style:
            for j in range(int(density * 14)):
                t = gs + j * (unit / 5.0)
                add(t, KICK if j % 2 == 0 else SNARE, 104 + rng.randint(-10, 18), 0.014)
        elif "double" in style:
            add(gs, KICK, accent)
            add(gs + unit * 0.25, KICK, accent - 8)
            if i % 2 == 0:
                add(gs, CHINA if "china" in style else RIDE, 98 + rng.randint(-10, 14), 0.42)
        else:
            add(gs, KICK if i % 2 == 0 else SNARE, accent)

    # Style-specific fills and layers
    if "poly" in style or "meshuggah" in style or "4over3" in style or "13" in style:
        poly_period = bar_dur * (3.0 / 4.0) if (num % 3 == 0 or '4over3' in style or '13' in style) else bar_dur * 0.72
        for p in range(int(14 * density)):
            t = (p * poly_period / 8.0) % bar_dur
            if min(abs(t - gs) for gs in group_starts) > unit * 0.20:
                add(t, KICK, 88 + rng.randint(-12, 22))
                if rng.random() < 0.55:
                    add(t + 0.005, CHINA if rng.random() < 0.60 else CRASH, 72)

    if "ride" in style or "periphery" in style or "tool" in style or "bell" in style:
        for j in range(int(10 * density)):
            t = j * (bar_dur / 8.2)
            note = BELL if rng.random() < 0.45 else RIDE
            add(t, note, 80 + rng.randint(-14, 24), 0.24)

    if "china" in style or "double" in style:
        for gs in group_starts[::2]:
            add(gs, CHINA, 100 + rng.randint(-10, 18), 0.45)
            add(gs + unit * 0.5, KICK, 114)

    if "open_hat" in style or "cascade" in style or "hat" in style or "open" in style:
        for j in range(int(16 * density)):
            t = j * (unit * 0.42)
            note = OPENHAT if j % 3 == 0 else CLHAT
            add(t, note, 68 + rng.randint(-12, 26), 0.024)

    if "fill" in style or rng.random() < 0.28:
        fill_start = bar_dur - unit * 3.8
        for k, tom in enumerate([TOM_H, TOM_M, TOM_L, FLOOR, TOM_M, FLOOR, TOM_H]):
            add(fill_start + k * unit * 0.30, tom, 92 + rng.randint(-18, 22), 0.048)
        add(bar_dur - 0.010, CRASH, 118)

    # Extra ghosts and hats for density, more musical placement (avoid exact group starts)
    for j in range(int(18 * ghost_density)):
        t = rng.random() * bar_dur
        if min(abs(t - gs) for gs in group_starts) > unit * 0.15:  # avoid clashing with group accents
            add(t, SIDESTICK, 22 + rng.randint(0, 36), 0.008)
            if rng.random() < 0.55:
                add(t, CLHAT, 48 + rng.randint(-12, 22), 0.014)

    # Cull overlapping slightly for cleanliness
    events.sort(key=lambda e: e["time"])
    cleaned = []
    last_t = -1.0
    for e in events:
        if e["time"] - last_t > 0.005 or e["note"] not in (KICK, SNARE):
            cleaned.append(e)
            last_t = e["time"]
        elif rng.random() < 0.25:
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
    rng_base = random.Random(int(bpm * 1000) + num * 100 + den + n * 17)

    themes = [
        ("meshuggah_chug", 1.30, 0.16),
        ("tool_ghost_heavy", 0.70, 0.90),
        ("djent_poly", 1.20, 0.26),
        ("double_bass_china", 1.40, 0.10),
        ("math_rock", 0.80, 0.70),
        ("meshuggah_4over3", 1.25, 0.20),
        ("blast_to_groove", 1.15, 0.32),
        ("periphery_ride", 0.90, 0.50),
        ("open_hat_poly", 1.05, 0.40),
        ("ride_bell_prog", 0.82, 0.60),
        ("meshuggah_13style", 1.32, 0.14),
        ("tool_polymetric", 0.75, 0.85),
        ("double_bass_poly", 1.35, 0.12),
        ("cascade_open", 0.92, 0.50),
        ("math_rock_fill", 0.85, 0.65),
        ("periphery_ghost", 0.88, 0.58),
        ("meshuggah_chug_poly", 1.28, 0.18),
        ("tool_odd_ghost", 0.68, 0.92),
        ("djent_open", 1.18, 0.30),
        ("blast_double", 1.25, 0.22),
        ("cascade_poly", 0.95, 0.45),
        ("open_hat_ghost", 1.00, 0.55),
        ("math_odd_fill", 0.87, 0.63),
        ("double_bass_odd", 1.38, 0.11),
    ]

    for i in range(n):
        theme_style, base_dens, base_ghost = themes[i % len(themes)]
        dens = base_dens * rng_base.uniform(0.70, 1.35)
        ghost = base_ghost * rng_base.uniform(0.55, 1.45)
        style = theme_style if rng_base.random() < 0.82 else rng_base.choice(style_pool)
        take_rng = random.Random(rng_base.randint(0, 10**9))

        all_events = []
        for b in range(bars):
            bar_dens = dens * (0.60 + 0.65 * math.sin(b * 0.70 + i * 0.50))
            bar_ghost = ghost * (0.45 + 0.95 * take_rng.random())
            bar_style = style if take_rng.random() < 0.60 else take_rng.choice(style_pool)
            bar_events = _make_pattern(bar_style, groups, bar_dur, num, den, take_rng, bar_dens, bar_ghost)
            for e in bar_events:
                e["time"] += b * bar_dur
            all_events.extend(bar_events)

        all_events.sort(key=lambda e: e["time"])
        takes.append(all_events)

    return takes


__all__ = ["generate_variations"]
