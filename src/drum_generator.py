"""Drum pattern generator for odd-time prog/metal variations targeting SD3.

Produces five diverse takes per call. Patterns respect meter groupings so
accents lock to group starts (classic 2+2+3, 3+2+2, 4+3 etc.). Styles include
Meshuggah-style chugs and 4-over-3 / 13-style, Tool-like odd backbeats and ghost-heavy,
djent/polymetric, blasts-to-groove, periphery, double-bass odd, ride/china,
cascade fills, and polymetric overlays. Expanded diversity via per-take
density, ghost, fill modulation, velocity scaling, and light timing nudges.
32 styles for greater variation coverage.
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
    "meshuggah_polymetric",
    "tool_odd_ghosts",
    "periphery_djent",
    "blast_odd_fills",
    "ride_china_prog",
    "tool_5_4_back",
    "meshuggah_13chug",
    "blast_china",
    "ghost_ride_poly",
    "tom_odd_fill",
    "open_ride_odd",
    "double_ghost",
]


def _subdivision_times(meter: Dict, bpm: float, bars: int) -> np.ndarray:
    """Return absolute times of every subdivision unit across the phrase."""
    num = meter["numerator"]
    den = meter["denominator"]
    bar_dur = (num / float(den)) * 4.0 * (60.0 / bpm)
    units_per_bar = num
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

    def add(t: float, note: int, vel: int, dur: float = 0.04):
        events.append({"time": float(t), "note": note, "velocity": max(1, min(127, vel)), "duration": dur})

    for i, t in enumerate(times):
        bar_pos = i % max(1, num)
        is_group = bar_pos in groups
        is_down = bar_pos == 0

        if style == "meshuggah_chug":
            if is_group or (rng.random() < 0.32 and is_down):
                add(t, KICK, 112 + rng.randint(-6, 10), 0.007)
            if is_down or (bar_pos % 4 == 2 and rng.random() < 0.55):
                add(t, SNARE, 102 + rng.randint(-4, 12), 0.01)
            if rng.random() < 0.52:
                add(t, CLHAT, 68 + rng.randint(0, 18), 0.003)

        elif style == "tool_odd_backbeat":
            if is_group and rng.random() < 0.68:
                add(t, KICK, 94 + rng.randint(0, 14), 0.007)
            if (bar_pos == groups[1] if len(groups) > 1 else 2) or (rng.random() < 0.22):
                add(t, SNARE, 104 + rng.randint(-8, 10), 0.012)
            if rng.random() < 0.38:
                add(t, SIDESTICK, 52 + rng.randint(0, 14), 0.005)
            if rng.random() < 0.28:
                add(t, RIDE, 78, 0.05)

        elif style == "djent_poly":
            if i % 3 == 0 or is_group:
                add(t, KICK, 116, 0.006)
            if is_down or rng.random() < 0.18:
                add(t, SNARE, 107, 0.01)
            if rng.random() < 0.68:
                add(t, CLHAT, 64, 0.003)

        elif style == "blast_to_groove":
            phase = i / max(1, len(times))
            if phase < 0.38:
                if i % 2 == 0:
                    add(t, KICK, 122, 0.004)
                add(t, SNARE, 112, 0.005)
                add(t, CLHAT, 92, 0.002)
            else:
                if is_group:
                    add(t, KICK, 106, 0.008)
                if is_down or bar_pos in groups[1:]:
                    add(t, SNARE, 101, 0.01)

        elif style == "periphery_odd":
            if is_group:
                add(t, KICK, 113, 0.007)
            if is_down or (rng.random() < 0.32):
                add(t, SNARE, 103, 0.01)
            if rng.random() < 0.42:
                add(t, OPENHAT if rng.random() < 0.28 else CLHAT, 74, 0.004)

        elif style == "meshuggah_ghost":
            if is_group:
                add(t, KICK, 109, 0.007)
            if is_down:
                add(t, SNARE, 101, 0.01)
            if rng.random() < 0.48:
                add(t, SIDESTICK, 48 + rng.randint(0, 18), 0.004)

        elif style == "tool_ride":
            if is_group and rng.random() < 0.58:
                add(t, KICK, 89, 0.008)
            if is_down or bar_pos % 3 == 1:
                add(t, SNARE, 94, 0.012)
            add(t, RIDE if rng.random() < 0.78 else BELL, 76 + rng.randint(0, 14), 0.06)

        elif style == "double_bass_odd":
            if is_group or rng.random() < 0.52:
                add(t, KICK, 119, 0.005)
            if is_down or (bar_pos in groups and rng.random() < 0.38):
                add(t, SNARE, 111, 0.009)
            if rng.random() < 0.32:
                add(t, CLHAT, 58, 0.003)

        elif style == "polymetric_5over4":
            if i % 5 == 0 or is_group:
                add(t, KICK, 111, 0.007)
            if is_down or i % 4 == 2:
                add(t, SNARE, 101, 0.01)
            if rng.random() < 0.48:
                add(t, CLHAT, 69, 0.003)

        elif style == "cascade_fill":
            if is_group:
                add(t, KICK, 101, 0.008)
            if is_down:
                add(t, SNARE, 106, 0.01)
            if bar_pos > num - 4 and rng.random() < 0.58:
                tom = [TOM_H, TOM_M, TOM_L, TOM_F][rng.randint(0, 3)]
                add(t, tom, 88 + rng.randint(0, 18), 0.02)

        elif style == "china_ride_odd":
            if is_group:
                add(t, KICK, 106, 0.007)
            if is_down or rng.random() < 0.28:
                add(t, SNARE, 99, 0.01)
            if is_down or (rng.random() < 0.22):
                add(t, CHINA if rng.random() < 0.38 else RIDE, 101, 0.08)

        elif style == "ghost_heavy":
            if is_group and rng.random() < 0.62:
                add(t, KICK, 96, 0.007)
            if is_down:
                add(t, SNARE, 103, 0.01)
            if rng.random() < 0.62:
                add(t, SIDESTICK, 44 + rng.randint(0, 22), 0.004)

        elif style == "four_over_three":
            if i % 4 == 0 or is_group:
                add(t, KICK, 113, 0.006)
            if is_down or i % 3 == 1:
                add(t, SNARE, 106, 0.01)
            if rng.random() < 0.48:
                add(t, CLHAT, 67, 0.003)

        elif style == "open_hat_prog":
            if is_group:
                add(t, KICK, 101, 0.008)
            if is_down or bar_pos in groups:
                add(t, SNARE, 96, 0.01)
            if is_group or rng.random() < 0.38:
                add(t, OPENHAT if is_group else CLHAT, 79, 0.005)

        elif style == "tom_cascade":
            if is_group:
                add(t, KICK, 99, 0.008)
            if is_down:
                add(t, SNARE, 101, 0.01)
            if rng.random() < 0.32:
                tom = [TOM_H, TOM_M, TOM_L][rng.randint(0, 2)]
                add(t, tom, 84, 0.018)

        elif style == "meshuggah_4over3":
            if i % 4 == 0 or is_group:
                add(t, KICK, 115 + rng.randint(-5, 7), 0.006)
            if is_down or i % 3 == 0:
                add(t, SNARE, 107, 0.01)
            if rng.random() < 0.46:
                add(t, CLHAT, 67, 0.003)

        elif style == "tool_ghost_ride":
            if is_group and rng.random() < 0.52:
                add(t, KICK, 91, 0.008)
            if is_down or rng.random() < 0.18:
                add(t, SNARE, 97, 0.011)
            if rng.random() < 0.52:
                add(t, SIDESTICK, 46 + rng.randint(0, 16), 0.004)
            if rng.random() < 0.68:
                add(t, RIDE, 75 + rng.randint(0, 11), 0.055)

        elif style == "periphery_poly":
            if i % 5 == 0 or is_group:
                add(t, KICK, 111, 0.007)
            if is_down or (bar_pos % 3 == 1 and rng.random() < 0.48):
                add(t, SNARE, 104, 0.01)
            if rng.random() < 0.38:
                add(t, OPENHAT if rng.random() < 0.32 else CLHAT, 71, 0.004)

        elif style == "blast_odd":
            if i % 2 == 0:
                add(t, KICK, 119, 0.004)
            add(t, SNARE, 113, 0.005)
            if rng.random() < 0.58:
                add(t, CLHAT, 89, 0.002)

        elif style == "ride_bell_prog":
            if is_group:
                add(t, KICK, 95, 0.008)
            if is_down or bar_pos in groups[1:]:
                add(t, SNARE, 93, 0.01)
            add(t, BELL if rng.random() < 0.28 else RIDE, 81 + rng.randint(0, 15), 0.07)

        elif style == "meshuggah_polymetric":
            if i % 3 == 0 or is_group:
                add(t, KICK, 114 + rng.randint(-4, 6), 0.006)
            if is_down or (i % 5 == 2 and rng.random() < 0.4):
                add(t, SNARE, 105, 0.01)
            if rng.random() < 0.5:
                add(t, CLHAT, 66, 0.003)

        elif style == "tool_odd_ghosts":
            if is_group and rng.random() < 0.6:
                add(t, KICK, 92, 0.008)
            if is_down or rng.random() < 0.25:
                add(t, SNARE, 99, 0.011)
            if rng.random() < 0.58:
                add(t, SIDESTICK, 50 + rng.randint(0, 16), 0.004)
            if rng.random() < 0.35:
                add(t, RIDE, 77, 0.05)

        elif style == "periphery_djent":
            if is_group or i % 4 == 0:
                add(t, KICK, 112, 0.007)
            if is_down or (rng.random() < 0.3 and bar_pos in groups):
                add(t, SNARE, 104, 0.01)
            if rng.random() < 0.45:
                add(t, OPENHAT if rng.random() < 0.3 else CLHAT, 73, 0.004)

        elif style == "blast_odd_fills":
            if i % 2 == 0:
                add(t, KICK, 120, 0.004)
            add(t, SNARE, 114, 0.005)
            if bar_pos > num - 5 and rng.random() < 0.5:
                tom = [TOM_H, TOM_M, TOM_L][rng.randint(0, 2)]
                add(t, tom, 90, 0.015)
            if rng.random() < 0.55:
                add(t, CLHAT, 90, 0.002)

        elif style == "ride_china_prog":
            if is_group:
                add(t, KICK, 98, 0.008)
            if is_down or rng.random() < 0.25:
                add(t, SNARE, 96, 0.01)
            if is_down or rng.random() < 0.2:
                add(t, CHINA if rng.random() < 0.45 else RIDE, 102, 0.075)

        elif style == "tool_5_4_back":
            if is_group and rng.random() < 0.65:
                add(t, KICK, 93 + rng.randint(0, 12), 0.007)
            if bar_pos in (groups[1] if len(groups) > 1 else 2, num // 2) or rng.random() < 0.2:
                add(t, SNARE, 105 + rng.randint(-6, 8), 0.012)
            if rng.random() < 0.42:
                add(t, SIDESTICK, 50 + rng.randint(0, 15), 0.005)
            if rng.random() < 0.32:
                add(t, RIDE, 80, 0.05)

        elif style == "meshuggah_13chug":
            if is_group or (i % 4 == 0 and rng.random() < 0.4):
                add(t, KICK, 114 + rng.randint(-5, 8), 0.006)
            if is_down or (bar_pos % 3 == 1 and rng.random() < 0.5):
                add(t, SNARE, 108, 0.01)
            if rng.random() < 0.48:
                add(t, CLHAT, 66 + rng.randint(0, 12), 0.003)

        elif style == "blast_china":
            if i % 2 == 0:
                add(t, KICK, 121, 0.004)
            add(t, SNARE, 115, 0.005)
            if is_down or rng.random() < 0.18:
                add(t, CHINA, 108, 0.09)
            if rng.random() < 0.5:
                add(t, CLHAT, 88, 0.002)

        elif style == "ghost_ride_poly":
            if is_group and rng.random() < 0.55:
                add(t, KICK, 90, 0.008)
            if is_down or rng.random() < 0.22:
                add(t, SNARE, 98, 0.011)
            if rng.random() < 0.6:
                add(t, SIDESTICK, 47 + rng.randint(0, 18), 0.004)
            if rng.random() < 0.7:
                add(t, RIDE if rng.random() < 0.7 else BELL, 74 + rng.randint(0, 12), 0.06)

        elif style == "tom_odd_fill":
            if is_group:
                add(t, KICK, 100, 0.008)
            if is_down:
                add(t, SNARE, 104, 0.01)
            if bar_pos > num - 6 and rng.random() < 0.55:
                tom = [TOM_H, TOM_M, TOM_L, TOM_F][rng.randint(0, 3)]
                add(t, tom, 86 + rng.randint(0, 16), 0.02)

        elif style == "open_ride_odd":
            if is_group:
                add(t, KICK, 97, 0.008)
            if is_down or bar_pos in groups[1:]:
                add(t, SNARE, 95, 0.01)
            if is_group or rng.random() < 0.35:
                add(t, OPENHAT if rng.random() < 0.4 else RIDE, 78, 0.006)

        elif style == "double_ghost":
            if is_group or rng.random() < 0.48:
                add(t, KICK, 117, 0.005)
            if is_down:
                add(t, SNARE, 110, 0.009)
            if rng.random() < 0.55:
                add(t, SIDESTICK, 45 + rng.randint(0, 20), 0.004)

        else:
            if is_group:
                add(t, KICK, 100, 0.008)
            if is_down:
                add(t, SNARE, 95, 0.01)
            if rng.random() < 0.5:
                add(t, CLHAT, 70, 0.003)

    events.sort(key=lambda e: e["time"])
    return events


def generate_variations(meter: Dict, bpm: float, n: int = 5, bars: int = 8) -> List[List[Dict]]:
    """Generate n distinct variation takes with high diversity."""
    takes = []
    rng_global = random.Random(42)
    for i in range(n):
        style = STYLES[i % len(STYLES)]
        if i >= len(STYLES) or rng_global.random() < 0.22:
            style = rng_global.choice(STYLES)
        seed = 1000 + i * 41 + int(bpm * 10) % 1000
        pattern = _make_pattern(style, meter, bpm, bars, seed)
        local = random.Random(seed + 7)
        scale = 0.70 + 0.50 * local.random()
        ghost_boost = local.random() < 0.50
        fill_boost = local.random() < 0.40
        hat_drop = local.random() < 0.30
        for e in pattern:
            e["velocity"] = max(1, min(127, int(e["velocity"] * scale)))
            if ghost_boost and e["note"] == SIDESTICK:
                e["velocity"] = min(127, int(e["velocity"] * 1.35))
            if fill_boost and e["note"] in (TOM_H, TOM_M, TOM_L, TOM_F, CRASH, CHINA):
                e["velocity"] = min(127, e["velocity"] + 20)
            if hat_drop and e["note"] in (CLHAT, OPENHAT) and local.random() < 0.15:
                e["velocity"] = max(1, int(e["velocity"] * 0.65))
            # Occasional slight timing nudge for diversity (MIDI will refine further)
            if local.random() < 0.08:
                e["time"] = max(0.0, e["time"] + local.uniform(-0.008, 0.008))
        takes.append(pattern)
    return takes
