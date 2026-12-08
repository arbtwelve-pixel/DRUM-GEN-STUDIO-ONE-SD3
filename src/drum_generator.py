"""Odd-time prog/metal drum pattern generator for SD3.

Group-aware, accent-locked patterns supporting Meshuggah chugs, Tool ghosts,
djent polymetrics, blasts-to-groove, double-bass, ride/china, fills, and expanded style variants.
Five highly diverse takes per call with thematic consistency and bar-wise evolution.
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
    "meshuggah_chug", "meshuggah_polymetric", "meshuggah_13", "meshuggah_open_poly",
    "tool_ghost_heavy", "tool_backbeat_odd", "tool_ride_ghost",
    "djent_chug", "djent_poly", "periphery_ride", "periphery_china",
    "blast_groove", "blast_half", "double_bass_china", "double_bass_ride",
    "math_rock", "cascade_ghost", "open_hat_poly", "ghost_tom_cascade",
    "china_ride_blast", "fill_heavy", "polymetric_overlay", "ride_bell_prog",
    "snare_ghost_odd", "kick_snare_lock", "open_close_hat", "floor_accent",
    "meshuggah_4over3", "tool_odd_backbeat", "djent_syncopated", "blast_to_groove",
    "double_kick_poly", "ride_china_prog", "ghost_cascade", "math_poly",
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
        accent = 110 + rng.randint(-8, 10)
        if style.startswith("meshuggah") or style.startswith("djent"):
            add(gs, KICK, accent)
            if rng.random() < 0.70:
                add(gs + unit * 0.5, KICK, accent - 10)
            add(gs + unit * rng.choice([0.25, 0.5, 0.75]), SNARE if i % 2 else KICK, 92 + rng.randint(-12, 16))
        elif "tool" in style or "ghost" in style:
            add(gs, SNARE if i % 2 == 0 else KICK, accent - 2)
            for k in range(1, 5):
                if rng.random() < ghost_density * 0.65:
                    add(gs + unit * (k * 0.25), SIDESTICK, 30 + rng.randint(0, 25))
        elif "blast" in style:
            for j in range(int(density * 10)):
                t = gs + j * (unit / 4.0)
                add(t, KICK if j % 2 == 0 else SNARE, 102 + rng.randint(-10, 14), 0.018)
        else:
            add(gs, KICK if i % 2 == 0 else SNARE, accent)

    # Style-specific fills and layers
    if "poly" in style or "meshuggah" in style or "4over3" in style:
        poly_period = bar_dur * (3.0 / 4.0) if num % 3 else bar_dur * 0.75
        for p in range(int(10 * density)):
            t = (p * poly_period / 8.0) % bar_dur
            if min(abs(t - gs) for gs in group_starts) > unit * 0.25:
                add(t, KICK, 88 + rng.randint(-12, 18))
                if rng.random() < 0.45:
                    add(t + 0.008, CHINA if rng.random() < 0.5 else CRASH, 72)

    if "ride" in style or "periphery" in style or "tool" in style or "bell" in style:
        for j in range(int(8 * density)):
            t = j * (bar_dur / 8.0)
            note = BELL if rng.random() < 0.35 else RIDE
            add(t, note, 80 + rng.randint(-14, 20), 0.20)

    if "china" in style or "double" in style:
        for gs in group_starts[::2]:
            add(gs, CHINA, 98 + rng.randint(-10, 14), 0.38)
            add(gs + unit, KICK, 112)

    if "open_hat" in style or "cascade" in style or "hat" in style:
        for j in range(int(12 * density)):
            t = j * (unit * 0.5)
            note = OPENHAT if j % 3 == 0 else CLHAT
            add(t, note, 68 + rng.randint(-12, 22), 0.028)

    if "fill" in style or rng.random() < 0.28:
        fill_start = bar_dur - unit * 3.0
        for k, tom in enumerate([TOM_H, TOM_M, TOM_L, FLOOR, TOM_M]):
            add(fill_start + k * unit * 0.35, tom, 92 + rng.randint(-18, 18), 0.055)
        add(bar_dur - 0.015, CRASH, 115)

    # Extra ghosts and hats for density
    for j in range(int(14 * ghost_density)):
        t = rng.random() * bar_dur
        if min(abs(t - gs) for gs in group_starts) > unit * 0.12:
            add(t, SIDESTICK, 26 + rng.randint(0, 32), 0.012)
            if rng.random() < 0.55:
                add(t, CLHAT, 52 + rng.randint(-12, 18), 0.018)

    # Cull overlapping slightly for cleanliness
    events.sort(key=lambda e: e["time"])
    cleaned = []
    last_t = -1.0
    for e in events:
        if e["time"] - last_t > 0.007 or e["note"] not in (KICK, SNARE):
            cleaned.append(e)
            last_t = e["time"]
        elif rng.random() < 0.25:
            cleaned.append(e)
    return cleaned


def generate_variations(meter: Dict, bpm: float, n: int = 5, bars: int = 8) -> List[List[Dict]]:
    """Generate n distinct variation takes.

    Each take uses a different primary style family, density, ghost rate, and bar-wise modulation.
    Expanded themes for higher diversity while keeping thematic identity.
    """
    num = int(meter.get("numerator", 7))
    den = int(meter.get("denominator", 8))
    groups = meter.get("groupings") or [num]
    if not isinstance(groups, list) or sum(groups) != num:
        groups = [num]

    bar_dur = _bar_duration(num, den, bpm)
    takes = []
    style_pool = STYLES[:]
    rng_base = random.Random(int(bpm * 1000) + num * 100 + den)

    themes = [
        ("meshuggah_chug", 1.20, 0.22),
        ("tool_ghost_heavy", 0.80, 0.80),
        ("djent_poly", 1.10, 0.32),
        ("double_bass_china", 1.30, 0.18),
        ("math_rock", 0.90, 0.60),
        ("meshuggah_4over3", 1.15, 0.28),
        ("blast_to_groove", 1.05, 0.40),
    ]

    for i in range(n):
        theme_style, base_dens, base_ghost = themes[i % len(themes)]
        dens = base_dens * rng_base.uniform(0.80, 1.25)
        ghost = base_ghost * rng_base.uniform(0.65, 1.35)
        style = theme_style if rng_base.random() < 0.75 else rng_base.choice(style_pool)
        take_rng = random.Random(rng_base.randint(0, 10**9))

        all_events = []
        for b in range(bars):
            bar_dens = dens * (0.70 + 0.55 * math.sin(b * 0.7 + i * 0.4))
            bar_ghost = ghost * (0.55 + 0.85 * take_rng.random())
            bar_style = style if take_rng.random() < 0.70 else take_rng.choice(style_pool)
            bar_events = _make_pattern(bar_style, groups, bar_dur, num, den, take_rng, bar_dens, bar_ghost)
            for e in bar_events:
                e["time"] += b * bar_dur
            all_events.extend(bar_events)

        all_events.sort(key=lambda e: e["time"])
        takes.append(all_events)

    return takes


__all__ = ["generate_variations"]
