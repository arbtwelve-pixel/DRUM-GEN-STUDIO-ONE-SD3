"""Drum pattern generator for odd-time prog/metal variations targeting SD3.

Produces five diverse takes per call. Patterns respect meter groupings so
accents lock to group starts (classic 2+2+3, 3+2+2, 4+3 etc.). Styles include
Meshuggah-style chugs and 4-over-3, Tool-like odd backbeats and ghost-heavy,
djent/polymetric, blasts-to-groove, periphery, double-bass odd, ride/china,
cascade fills, and polymetric overlays.
"""
from __future__ import annotations
from typing import Dict, List
import random
import numpy as np

# GM drum map (SD3-compatible)
KICK = 36
SNARE = 38
SIDESTICK = 37
CLHAT = 42
OPENHAT = 46
RIDE = 51
BELL = 53
CRASH = 49
CHINA = 52
TOM_H = 50
TOM_M = 47
TOM_L = 45
TOM_F = 41

STYLES = [
    "meshuggah_chug",
    "tool_odd_backbeat",
    "djent_poly",
    "blast_to_groove",
    "periphery_odd",
    "meshuggah_ghost",
    "tool_ride",
    "double_bass_odd",
    "polymetric_5over4",
    "cascade_fill",
    "china_ride_odd",
    "ghost_heavy",
    "four_over_three",
    "open_hat_prog",
    "tom_cascade",
    "meshuggah_4over3",
    "tool_ghost_ride",
    "periphery_poly",
    "blast_odd",
    "ride_bell_prog",
]


def _subdivision_times(meter: Dict, bpm: float, bars: int) -> np.ndarray:
    """Return absolute times of every subdivision unit across the phrase."""
    num = meter["numerator"]
    den = meter["denominator"]
    bar_dur = (num / float(den)) * 4.0 * (60.0 / bpm)
    # Subdiv unit: eighth for /8 & /4, sixteenth for /16
    if den == 16:
        units_per_bar = num
        unit_dur = bar_dur / num
    else:
        units_per_bar = num  # eighths
        unit_dur = bar_dur / num
    total_units = units_per_bar * bars
    return np.arange(total_units) * unit_dur


def _group_starts(meter: Dict) -> List[int]:
    """Indices of group-start positions within one bar (in subdiv units)."""
    groups = meter.get("groupings", [2, 2, 3])
    starts = []
    pos = 0
    for g in groups:
        starts.append(pos)
        pos += g
    return starts


def _make_pattern(style: str, meter: Dict, bpm: float, bars: int, seed: int) -> List[Dict]:
    rng = random.Random(seed)
    times = _subdivision_times(meter, bpm, bars)
    groups = _group_starts(meter)
    num = meter["numerator"]
    events: List[Dict] = []
    bar_units = num if meter["denominator"] != 4 else num * 2  # simplify: treat as eighths-ish

    def add(t: float, note: int, vel: int, dur: float = 0.04):
        events.append({"time": float(t), "note": note, "velocity": max(1, min(127, vel)), "duration": dur})

    for i, t in enumerate(times):
        bar_pos = i % max(1, num)
        is_group = bar_pos in groups
        is_down = bar_pos == 0
        # Base density modulation
        density = 0.45 + 0.3 * rng.random()

        if style == "meshuggah_chug":
            if is_group or (rng.random() < 0.35 and is_down):
                add(t, KICK, 110 + rng.randint(-8, 12), 0.008)
            if is_down or (bar_pos % 4 == 2 and rng.random() < 0.6):
                add(t, SNARE, 100 + rng.randint(-5, 15), 0.01)
            if rng.random() < 0.55:
                add(t, CLHAT, 70 + rng.randint(0, 20), 0.003)

        elif style == "tool_odd_backbeat":
            # Shifted backbeat + ghosts
            if is_group and rng.random() < 0.7:
                add(t, KICK, 95 + rng.randint(0, 15), 0.007)
            if (bar_pos == groups[1] if len(groups) > 1 else 2) or (rng.random() < 0.25):
                add(t, SNARE, 105 + rng.randint(-10, 10), 0.012)
            if rng.random() < 0.4:
                add(t, SIDESTICK, 55 + rng.randint(0, 15), 0.005)  # ghosts
            if rng.random() < 0.3:
                add(t, RIDE, 80, 0.05)

        elif style == "djent_poly":
            # Polymetric kicks
            if i % 3 == 0 or is_group:
                add(t, KICK, 115, 0.006)
            if is_down or rng.random() < 0.2:
                add(t, SNARE, 108, 0.01)
            if rng.random() < 0.7:
                add(t, CLHAT, 65, 0.003)

        elif style == "blast_to_groove":
            phase = (i / max(1, len(times))) 
            if phase < 0.4:  # blast
                if i % 2 == 0:
                    add(t, KICK, 120, 0.004)
                add(t, SNARE, 110, 0.005)
                add(t, CLHAT, 90, 0.002)
            else:
                if is_group:
                    add(t, KICK, 105, 0.008)
                if is_down or bar_pos in groups[1:]:
                    add(t, SNARE, 100, 0.01)

        elif style == "periphery_odd":
            if is_group:
                add(t, KICK, 112, 0.007)
            if is_down or (rng.random() < 0.35):
                add(t, SNARE, 102, 0.01)
            if rng.random() < 0.45:
                add(t, OPENHAT if rng.random() < 0.3 else CLHAT, 75, 0.004)

        elif style == "meshuggah_ghost":
            if is_group:
                add(t, KICK, 108, 0.007)
            if is_down:
                add(t, SNARE, 100, 0.01)
            if rng.random() < 0.5:
                add(t, SIDESTICK, 50 + rng.randint(0, 20), 0.004)

        elif style == "tool_ride":
            if is_group and rng.random() < 0.6:
                add(t, KICK, 90, 0.008)
            if is_down or bar_pos % 3 == 1:
                add(t, SNARE, 95, 0.012)
            add(t, RIDE if rng.random() < 0.8 else BELL, 78 + rng.randint(0, 15), 0.06)

        elif style == "double_bass_odd":
            if is_group or rng.random() < 0.55:
                add(t, KICK, 118, 0.005)
            if is_down or (bar_pos in groups and rng.random() < 0.4):
                add(t, SNARE, 110, 0.009)
            if rng.random() < 0.35:
                add(t, CLHAT, 60, 0.003)

        elif style == "polymetric_5over4":
            # 5-over-4 overlay
            if i % 5 == 0 or is_group:
                add(t, KICK, 110, 0.007)
            if is_down or i % 4 == 2:
                add(t, SNARE, 100, 0.01)
            if rng.random() < 0.5:
                add(t, CLHAT, 70, 0.003)

        elif style == "cascade_fill":
            if is_group:
                add(t, KICK, 100, 0.008)
            if is_down:
                add(t, SNARE, 105, 0.01)
            # Occasional tom cascade near bar ends
            if bar_pos > num - 4 and rng.random() < 0.6:
                tom = [TOM_H, TOM_M, TOM_L, TOM_F][rng.randint(0, 3)]
                add(t, tom, 90 + rng.randint(0, 20), 0.02)

        elif style == "china_ride_odd":
            if is_group:
                add(t, KICK, 105, 0.007)
            if is_down or rng.random() < 0.3:
                add(t, SNARE, 98, 0.01)
            if is_down or (rng.random() < 0.25):
                add(t, CHINA if rng.random() < 0.4 else RIDE, 100, 0.08)

        elif style == "ghost_heavy":
            if is_group and rng.random() < 0.65:
                add(t, KICK, 95, 0.007)
            if is_down:
                add(t, SNARE, 102, 0.01)
            if rng.random() < 0.65:
                add(t, SIDESTICK, 45 + rng.randint(0, 25), 0.004)

        elif style == "four_over_three":
            if i % 4 == 0 or is_group:
                add(t, KICK, 112, 0.006)
            if is_down or i % 3 == 1:
                add(t, SNARE, 105, 0.01)
            if rng.random() < 0.5:
                add(t, CLHAT, 68, 0.003)

        elif style == "open_hat_prog":
            if is_group:
                add(t, KICK, 100, 0.008)
            if is_down or bar_pos in groups:
                add(t, SNARE, 95, 0.01)
            if is_group or rng.random() < 0.4:
                add(t, OPENHAT if is_group else CLHAT, 80, 0.005)

        elif style == "tom_cascade":
            if is_group:
                add(t, KICK, 98, 0.008)
            if is_down:
                add(t, SNARE, 100, 0.01)
            if rng.random() < 0.35:
                tom = [TOM_H, TOM_M, TOM_L][rng.randint(0, 2)]
                add(t, tom, 85, 0.018)


        elif style == "meshuggah_4over3":
            if i % 4 == 0 or is_group:
                add(t, KICK, 114 + rng.randint(-6, 8), 0.006)
            if is_down or i % 3 == 0:
                add(t, SNARE, 106, 0.01)
            if rng.random() < 0.48:
                add(t, CLHAT, 68, 0.003)

        elif style == "tool_ghost_ride":
            if is_group and rng.random() < 0.55:
                add(t, KICK, 92, 0.008)
            if is_down or rng.random() < 0.2:
                add(t, SNARE, 98, 0.011)
            if rng.random() < 0.55:
                add(t, SIDESTICK, 48 + rng.randint(0, 18), 0.004)
            if rng.random() < 0.7:
                add(t, RIDE, 76 + rng.randint(0, 12), 0.055)

        elif style == "periphery_poly":
            if i % 5 == 0 or is_group:
                add(t, KICK, 110, 0.007)
            if is_down or (bar_pos % 3 == 1 and rng.random() < 0.5):
                add(t, SNARE, 103, 0.01)
            if rng.random() < 0.4:
                add(t, OPENHAT if rng.random() < 0.35 else CLHAT, 72, 0.004)

        elif style == "blast_odd":
            if i % 2 == 0:
                add(t, KICK, 118, 0.004)
            add(t, SNARE, 112, 0.005)
            if rng.random() < 0.6:
                add(t, CLHAT, 88, 0.002)

        elif style == "ride_bell_prog":
            if is_group:
                add(t, KICK, 96, 0.008)
            if is_down or bar_pos in groups[1:]:
                add(t, SNARE, 94, 0.01)
            add(t, BELL if rng.random() < 0.3 else RIDE, 82 + rng.randint(0, 16), 0.07)

        else:
            # fallback
            if is_group:
                add(t, KICK, 100, 0.008)
            if is_down:
                add(t, SNARE, 95, 0.01)
            if rng.random() < 0.5:
                add(t, CLHAT, 70, 0.003)

    # Sort and lightly humanize times slightly (further done in MIDI writer)
    events.sort(key=lambda e: e["time"])
    return events


def generate_variations(meter: Dict, bpm: float, n: int = 5, bars: int = 8) -> List[List[Dict]]:
    """Generate n distinct variation takes with high diversity."""
    takes = []
    rng_global = random.Random(42)
    for i in range(n):
        # Cycle + occasional random style for extra diversity
        style = STYLES[i % len(STYLES)]
        if i >= len(STYLES) or rng_global.random() < 0.15:
            style = rng_global.choice(STYLES)
        seed = 1000 + i * 31 + int(bpm * 10) % 1000
        pattern = _make_pattern(style, meter, bpm, bars, seed)
        # Per-take diversity: velocity scale, ghost density proxy, slight time stretch feel via velocity
        local = random.Random(seed)
        scale = 0.78 + 0.40 * local.random()
        ghost_boost = local.random() < 0.4
        for e in pattern:
            e["velocity"] = max(1, min(127, int(e["velocity"] * scale)))
            if ghost_boost and e["note"] == SIDESTICK:
                e["velocity"] = min(127, int(e["velocity"] * 1.25))
            # Occasional fill emphasis
            if local.random() < 0.08 and e["note"] in (TOM_H, TOM_M, TOM_L, TOM_F, CRASH, CHINA):
                e["velocity"] = min(127, e["velocity"] + 15)
        takes.append(pattern)
    return takes
