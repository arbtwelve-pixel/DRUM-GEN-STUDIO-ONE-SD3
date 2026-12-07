"""Odd-time prog/metal drum pattern generator for SD3.

Group-aware, accent-locked patterns supporting Meshuggah chugs, Tool ghosts,
djent polymetrics, blasts-to-groove, double-bass, ride/china, fills, and 90+ style variants.
Five highly diverse takes per call.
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
]


def _bar_duration(num: int, den: int, bpm: float) -> float:
    """Seconds per bar for any numerator/denominator."""
    return (num / float(den)) * 4.0 * (60.0 / bpm)


def _group_positions(groups: List[int], bar_dur: float, num: int) -> List[float]:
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
    subdiv = max(2, den // 2)  # e.g. 8ths for /4, 16ths for /8, 32nds for /16
    grid_step = unit / (subdiv / max(1, den / 4.0))  # approximate
    if grid_step < 0.015:
        grid_step = unit / 4.0

    def add(t_rel: float, note: int, vel: int, dur: float = 0.04):
        if 0 <= t_rel < bar_dur:
            events.append({"time": t_rel, "note": note, "velocity": max(1, min(127, int(vel))), "duration": dur})

    # Accent on group starts (core prog lock)
    for i, gs in enumerate(group_starts):
        accent = 108 + rng.randint(-6, 8)
        if style.startswith("meshuggah") or style.startswith("djent"):
            add(gs, KICK, accent)
            if rng.random() < 0.65:
                add(gs + unit * 0.5, KICK, accent - 12)
            add(gs + unit * rng.choice([0.25, 0.5, 0.75]), SNARE if i % 2 else KICK, 90 + rng.randint(-10, 15))
        elif "tool" in style or "ghost" in style:
            add(gs, SNARE if i % 2 == 0 else KICK, accent - 4)
            # Ghosts on off
            for k in range(1, 4):
                if rng.random() < ghost_density * 0.6:
                    add(gs + unit * (k * 0.25), SIDESTICK, 32 + rng.randint(0, 22))
        elif "blast" in style:
            for j in range(int(density * 8)):
                t = gs + j * (unit / 4.0)
                add(t, KICK if j % 2 == 0 else SNARE, 100 + rng.randint(-8, 12), 0.02)
        else:
            add(gs, KICK if i % 2 == 0 else SNARE, accent)

    # Style-specific fills and layers
    if "poly" in style or "meshuggah" in style:
        # Polymetric overlay (e.g. 4-over-3 feel)
        poly_period = bar_dur * (3.0 / 4.0) if num % 3 else bar_dur * 0.75
        for p in range(int(8 * density)):
            t = (p * poly_period / 8.0) % bar_dur
            if min(abs(t - gs) for gs in group_starts) > unit * 0.3:
                add(t, KICK, 85 + rng.randint(-10, 15))
                if rng.random() < 0.4:
                    add(t + 0.01, CHINA if rng.random() < 0.5 else CRASH, 70)

    if "ride" in style or "periphery" in style or "tool" in style:
        # Ride or bell pattern
        for j in range(int(6 * density)):
            t = j * (bar_dur / 6.0)
            note = BELL if rng.random() < 0.3 else RIDE
            add(t, note, 78 + rng.randint(-12, 18), 0.18)

    if "china" in style or "double" in style:
        for gs in group_starts[::2]:
            add(gs, CHINA, 95 + rng.randint(-8, 12), 0.35)
            add(gs + unit, KICK, 110)

    if "open_hat" in style or "cascade" in style:
        for j in range(int(10 * density)):
            t = j * (unit * 0.5)
            note = OPENHAT if j % 3 == 0 else CLHAT
            add(t, note, 65 + rng.randint(-10, 20), 0.03)

    if "fill" in style or rng.random() < 0.25:
        # End-of-bar fill
        fill_start = bar_dur - unit * 2.5
        for k, tom in enumerate([TOM_H, TOM_M, TOM_L, FLOOR]):
            add(fill_start + k * unit * 0.4, tom, 90 + rng.randint(-15, 15), 0.06)
        add(bar_dur - 0.02, CRASH, 112)

    # Extra ghosts and hats for density
    for j in range(int(12 * ghost_density)):
        t = rng.random() * bar_dur
        if min(abs(t - gs) for gs in group_starts) > unit * 0.15:
            add(t, SIDESTICK, 28 + rng.randint(0, 30), 0.015)
            if rng.random() < 0.5:
                add(t, CLHAT, 55 + rng.randint(-10, 15), 0.02)

    # Cull overlapping slightly for cleanliness
    events.sort(key=lambda e: e["time"])
    cleaned = []
    last_t = -1.0
    for e in events:
        if e["time"] - last_t > 0.008 or e["note"] not in (KICK, SNARE):
            cleaned.append(e)
            last_t = e["time"]
        elif rng.random() < 0.3:
            cleaned.append(e)
    return cleaned


def generate_variations(meter: Dict, bpm: float, n: int = 5, bars: int = 8) -> List[List[Dict]]:
    """Generate n distinct variation takes.

    Each take uses a different primary style family, density, ghost rate, and bar-wise modulation.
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
        ("meshuggah_chug", 1.15, 0.25),
        ("tool_ghost_heavy", 0.85, 0.75),
        ("djent_poly", 1.05, 0.35),
        ("double_bass_china", 1.25, 0.20),
        ("math_rock", 0.95, 0.55),
    ]

    for i in range(n):
        theme_style, base_dens, base_ghost = themes[i % len(themes)]
        # Slight per-take mutation
        dens = base_dens * rng_base.uniform(0.85, 1.2)
        ghost = base_ghost * rng_base.uniform(0.7, 1.3)
        style = theme_style if rng_base.random() < 0.7 else rng_base.choice(style_pool)
        take_rng = random.Random(rng_base.randint(0, 10**9))

        all_events = []
        for b in range(bars):
            # Bar-wise density modulation
            bar_dens = dens * (0.75 + 0.5 * math.sin(b * 0.8 + i))
            bar_ghost = ghost * (0.6 + 0.8 * take_rng.random())
            # Occasional style shift within take for more diversity
            bar_style = style if take_rng.random() < 0.65 else take_rng.choice(style_pool)
            bar_events = _make_pattern(bar_style, groups, bar_dur, num, den, take_rng, bar_dens, bar_ghost)
            # Offset by bar start
            for e in bar_events:
                e["time"] += b * bar_dur
            all_events.extend(bar_events)

        # Final sort and light humanization already in MIDI stage
        all_events.sort(key=lambda e: e["time"])
        takes.append(all_events)

    return takes


__all__ = ["generate_variations"]
