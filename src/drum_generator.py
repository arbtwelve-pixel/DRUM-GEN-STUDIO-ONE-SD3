"""Drum pattern generator for odd-time prog/metal variations targeting SD3.

Produces five diverse takes per call. Patterns respect meter groupings so
accents lock to group starts (classic 2+2+3, 3+2+2, 4+3 etc.). Styles include
Meshuggah-style chugs and 4-over-3 / 13-style, Tool-like odd backbeats and ghost-heavy,
djent/polymetric, blasts-to-groove, periphery, double-bass odd, ride/china,
cascade fills, and polymetric overlays. Expanded diversity via per-take
density modulation, ghost/fill boosts, velocity scaling, style randomization,
and light secondary-hit culling. 50 styles for greater variation coverage.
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
    # Expanded
    "polymetric_7over5",
    "ghost_cascade",
    "china_blast",
    "ride_poly_odd",
    "meshuggah_ghost_poly",
    "tool_open_odd",
    "double_ride",
    "tom_ghost_fill",
    "open_china_prog",
    "four_over_three_ghost",
    # Further expanded diversity
    "polymetric_9over4",
    "meshuggah_ghost_china",
    "tool_cascade",
    "blast_ride",
    "double_china",
    "open_ghost_prog",
    "seven_over_four",
    "thirteen_chug_ghost",
    "ride_ghost_odd",
    "china_poly",
    # v11 expanded diversity
    "tool_poly_ghost",
    "meshuggah_open_chug",
    "blast_ghost_ride",
    "periphery_china",
    "odd_cascade_poly",
    "double_open_prog",
    "ghost_china_odd",
    "ride_bell_poly",
    "seven_chug_ghost",
    "eleven_poly",
    "tool_open_ride",
    "meshuggah_sidestick_poly",
    "blast_to_odd_groove",
    "tom_ride_fill",
    "open_ghost_china",
    "polymetric_11over4",
    # v11 new
    "math_rock_odd",
    "half_time_prog",
    "animals_as_leaders",
    "polymetric_13over8",
    "ghost_china_ride",
    "double_blast_odd",
    "ride_open_poly",
    "tom_cascade_odd",
    "meshuggah_half_chug",
    "tool_odd_fill",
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
            if is_group or (rng.random() < 0.35 and is_down):
                add(t, KICK, 114 + rng.randint(-5, 8), 0.007)
            if is_down or (bar_pos % 4 == 2 and rng.random() < 0.58):
                add(t, SNARE, 104 + rng.randint(-3, 10), 0.01)
            if rng.random() < 0.55:
                add(t, CLHAT, 70 + rng.randint(0, 16), 0.003)

        elif style == "tool_odd_backbeat":
            if is_group and rng.random() < 0.70:
                add(t, KICK, 96 + rng.randint(0, 12), 0.007)
            if (bar_pos == groups[1] if len(groups) > 1 else 2) or (rng.random() < 0.25):
                add(t, SNARE, 106 + rng.randint(-6, 8), 0.012)
            if rng.random() < 0.40:
                add(t, SIDESTICK, 54 + rng.randint(0, 12), 0.005)
            if rng.random() < 0.30:
                add(t, RIDE, 80, 0.05)

        elif style == "djent_poly":
            if i % 3 == 0 or is_group:
                add(t, KICK, 118, 0.006)
            if is_down or rng.random() < 0.20:
                add(t, SNARE, 109, 0.01)
            if rng.random() < 0.70:
                add(t, CLHAT, 66, 0.003)

        elif style == "blast_to_groove":
            phase = i / max(1, len(times))
            if phase < 0.40:
                if i % 2 == 0:
                    add(t, KICK, 124, 0.004)
                add(t, SNARE, 114, 0.005)
                add(t, CLHAT, 94, 0.002)
            else:
                if is_group:
                    add(t, KICK, 108, 0.008)
                if is_down or bar_pos in groups[1:]:
                    add(t, SNARE, 103, 0.01)

        elif style == "periphery_odd":
            if is_group:
                add(t, KICK, 115, 0.007)
            if is_down or (rng.random() < 0.35):
                add(t, SNARE, 105, 0.01)
            if rng.random() < 0.45:
                add(t, OPENHAT if rng.random() < 0.30 else CLHAT, 76, 0.004)

        elif style == "meshuggah_ghost":
            if is_group:
                add(t, KICK, 111, 0.007)
            if is_down:
                add(t, SNARE, 103, 0.01)
            if rng.random() < 0.52:
                add(t, SIDESTICK, 50 + rng.randint(0, 16), 0.004)

        elif style == "tool_ride":
            if is_group and rng.random() < 0.60:
                add(t, KICK, 91, 0.008)
            if is_down or bar_pos % 3 == 1:
                add(t, SNARE, 96, 0.012)
            add(t, RIDE if rng.random() < 0.80 else BELL, 78 + rng.randint(0, 12), 0.06)

        elif style == "double_bass_odd":
            if is_group or rng.random() < 0.55:
                add(t, KICK, 121, 0.005)
            if is_down or (bar_pos in groups and rng.random() < 0.40):
                add(t, SNARE, 113, 0.009)
            if rng.random() < 0.35:
                add(t, CLHAT, 60, 0.003)

        elif style == "polymetric_5over4":
            if i % 5 == 0 or is_group:
                add(t, KICK, 113, 0.007)
            if is_down or i % 4 == 2:
                add(t, SNARE, 103, 0.01)
            if rng.random() < 0.50:
                add(t, CLHAT, 71, 0.003)

        elif style == "cascade_fill":
            if is_group:
                add(t, KICK, 103, 0.008)
            if is_down:
                add(t, SNARE, 108, 0.01)
            if bar_pos > num - 4 and rng.random() < 0.62:
                tom = [TOM_H, TOM_M, TOM_L, TOM_F][rng.randint(0, 3)]
                add(t, tom, 90 + rng.randint(0, 16), 0.02)

        elif style == "china_ride_odd":
            if is_group:
                add(t, KICK, 108, 0.007)
            if is_down or rng.random() < 0.30:
                add(t, SNARE, 101, 0.01)
            if is_down or (rng.random() < 0.25):
                add(t, CHINA if rng.random() < 0.40 else RIDE, 103, 0.08)

        elif style == "ghost_heavy":
            if is_group and rng.random() < 0.65:
                add(t, KICK, 98, 0.007)
            if is_down:
                add(t, SNARE, 105, 0.01)
            if rng.random() < 0.65:
                add(t, SIDESTICK, 46 + rng.randint(0, 20), 0.004)

        elif style == "four_over_three":
            if i % 4 == 0 or is_group:
                add(t, KICK, 115, 0.006)
            if is_down or i % 3 == 1:
                add(t, SNARE, 108, 0.01)
            if rng.random() < 0.50:
                add(t, CLHAT, 69, 0.003)

        elif style == "open_hat_prog":
            if is_group:
                add(t, KICK, 103, 0.008)
            if is_down or bar_pos in groups:
                add(t, SNARE, 98, 0.01)
            if is_group or rng.random() < 0.40:
                add(t, OPENHAT if is_group else CLHAT, 81, 0.005)

        elif style == "tom_cascade":
            if is_group:
                add(t, KICK, 101, 0.008)
            if is_down:
                add(t, SNARE, 103, 0.01)
            if rng.random() < 0.35:
                tom = [TOM_H, TOM_M, TOM_L][rng.randint(0, 2)]
                add(t, tom, 86, 0.018)

        elif style == "meshuggah_4over3":
            if i % 4 == 0 or is_group:
                add(t, KICK, 117 + rng.randint(-4, 6), 0.006)
            if is_down or i % 3 == 0:
                add(t, SNARE, 109, 0.01)
            if rng.random() < 0.48:
                add(t, CLHAT, 69, 0.003)

        elif style == "tool_ghost_ride":
            if is_group and rng.random() < 0.55:
                add(t, KICK, 93, 0.008)
            if is_down or rng.random() < 0.20:
                add(t, SNARE, 99, 0.011)
            if rng.random() < 0.55:
                add(t, SIDESTICK, 48 + rng.randint(0, 14), 0.004)
            if rng.random() < 0.70:
                add(t, RIDE, 77 + rng.randint(0, 10), 0.055)

        elif style == "periphery_poly":
            if i % 5 == 0 or is_group:
                add(t, KICK, 113, 0.007)
            if is_down or (bar_pos % 3 == 1 and rng.random() < 0.50):
                add(t, SNARE, 106, 0.01)
            if rng.random() < 0.40:
                add(t, OPENHAT if rng.random() < 0.35 else CLHAT, 73, 0.004)

        elif style == "blast_odd":
            if i % 2 == 0:
                add(t, KICK, 121, 0.004)
            add(t, SNARE, 115, 0.005)
            if rng.random() < 0.60:
                add(t, CLHAT, 91, 0.002)

        elif style == "ride_bell_prog":
            if is_group:
                add(t, KICK, 97, 0.008)
            if is_down or bar_pos in groups[1:]:
                add(t, SNARE, 95, 0.01)
            add(t, BELL if rng.random() < 0.30 else RIDE, 83 + rng.randint(0, 14), 0.07)

        elif style == "meshuggah_polymetric":
            if i % 3 == 0 or is_group:
                add(t, KICK, 116 + rng.randint(-3, 5), 0.006)
            if is_down or (i % 5 == 2 and rng.random() < 0.42):
                add(t, SNARE, 107, 0.01)
            if rng.random() < 0.52:
                add(t, CLHAT, 68, 0.003)

        elif style == "tool_odd_ghosts":
            if is_group and rng.random() < 0.62:
                add(t, KICK, 94, 0.008)
            if is_down or rng.random() < 0.28:
                add(t, SNARE, 101, 0.011)
            if rng.random() < 0.60:
                add(t, SIDESTICK, 52 + rng.randint(0, 14), 0.004)
            if rng.random() < 0.38:
                add(t, RIDE, 79, 0.05)

        elif style == "periphery_djent":
            if is_group or i % 4 == 0:
                add(t, KICK, 114, 0.007)
            if is_down or (rng.random() < 0.32 and bar_pos in groups):
                add(t, SNARE, 106, 0.01)
            if rng.random() < 0.48:
                add(t, OPENHAT if rng.random() < 0.32 else CLHAT, 75, 0.004)

        elif style == "blast_odd_fills":
            if i % 2 == 0:
                add(t, KICK, 122, 0.004)
            add(t, SNARE, 116, 0.005)
            if bar_pos > num - 5 and rng.random() < 0.52:
                tom = [TOM_H, TOM_M, TOM_L][rng.randint(0, 2)]
                add(t, tom, 92, 0.015)
            if rng.random() < 0.58:
                add(t, CLHAT, 92, 0.002)

        elif style == "ride_china_prog":
            if is_group:
                add(t, KICK, 100, 0.008)
            if is_down or rng.random() < 0.28:
                add(t, SNARE, 98, 0.01)
            if is_down or rng.random() < 0.22:
                add(t, CHINA if rng.random() < 0.48 else RIDE, 104, 0.075)

        elif style == "tool_5_4_back":
            if is_group and rng.random() < 0.68:
                add(t, KICK, 95 + rng.randint(0, 10), 0.007)
            if bar_pos in (groups[1] if len(groups) > 1 else 2, num // 2) or rng.random() < 0.22:
                add(t, SNARE, 107 + rng.randint(-5, 7), 0.012)
            if rng.random() < 0.45:
                add(t, SIDESTICK, 52 + rng.randint(0, 13), 0.005)
            if rng.random() < 0.35:
                add(t, RIDE, 82, 0.05)

        elif style == "meshuggah_13chug":
            if is_group or (i % 4 == 0 and rng.random() < 0.42):
                add(t, KICK, 116 + rng.randint(-4, 7), 0.006)
            if is_down or (bar_pos % 3 == 1 and rng.random() < 0.52):
                add(t, SNARE, 110, 0.01)
            if rng.random() < 0.50:
                add(t, CLHAT, 68 + rng.randint(0, 10), 0.003)

        elif style == "blast_china":
            if i % 2 == 0:
                add(t, KICK, 123, 0.004)
            add(t, SNARE, 117, 0.005)
            if is_down or rng.random() < 0.20:
                add(t, CHINA, 110, 0.09)
            if rng.random() < 0.52:
                add(t, CLHAT, 90, 0.002)

        elif style == "ghost_ride_poly":
            if is_group and rng.random() < 0.58:
                add(t, KICK, 92, 0.008)
            if is_down or rng.random() < 0.25:
                add(t, SNARE, 100, 0.011)
            if rng.random() < 0.62:
                add(t, SIDESTICK, 49 + rng.randint(0, 16), 0.004)
            if rng.random() < 0.72:
                add(t, RIDE if rng.random() < 0.72 else BELL, 76 + rng.randint(0, 10), 0.06)

        elif style == "tom_odd_fill":
            if is_group:
                add(t, KICK, 102, 0.008)
            if is_down:
                add(t, SNARE, 106, 0.01)
            if bar_pos > num - 6 and rng.random() < 0.58:
                tom = [TOM_H, TOM_M, TOM_L, TOM_F][rng.randint(0, 3)]
                add(t, tom, 88 + rng.randint(0, 14), 0.02)

        elif style == "open_ride_odd":
            if is_group:
                add(t, KICK, 99, 0.008)
            if is_down or bar_pos in groups[1:]:
                add(t, SNARE, 97, 0.01)
            if is_group or rng.random() < 0.38:
                add(t, OPENHAT if rng.random() < 0.42 else RIDE, 80, 0.006)

        elif style == "double_ghost":
            if is_group or rng.random() < 0.50:
                add(t, KICK, 119, 0.005)
            if is_down:
                add(t, SNARE, 112, 0.009)
            if rng.random() < 0.58:
                add(t, SIDESTICK, 47 + rng.randint(0, 18), 0.004)

        # New styles
        elif style == "polymetric_7over5":
            if i % 7 == 0 or is_group:
                add(t, KICK, 112, 0.007)
            if is_down or i % 5 == 2:
                add(t, SNARE, 104, 0.01)
            if rng.random() < 0.48:
                add(t, CLHAT, 68, 0.003)

        elif style == "ghost_cascade":
            if is_group:
                add(t, KICK, 100, 0.008)
            if is_down:
                add(t, SNARE, 102, 0.01)
            if rng.random() < 0.45:
                add(t, SIDESTICK, 45 + rng.randint(0, 15), 0.004)
            if bar_pos > num - 5 and rng.random() < 0.4:
                tom = [TOM_H, TOM_M][rng.randint(0, 1)]
                add(t, tom, 85, 0.015)

        elif style == "china_blast":
            if i % 2 == 0:
                add(t, KICK, 120, 0.004)
            add(t, SNARE, 114, 0.005)
            if is_down or rng.random() < 0.25:
                add(t, CHINA, 106, 0.08)
            if rng.random() < 0.45:
                add(t, CLHAT, 85, 0.002)

        elif style == "ride_poly_odd":
            if is_group or i % 5 == 0:
                add(t, KICK, 98, 0.008)
            if is_down or bar_pos % 3 == 1:
                add(t, SNARE, 96, 0.01)
            if rng.random() < 0.75:
                add(t, RIDE if rng.random() < 0.6 else BELL, 78 + rng.randint(0, 12), 0.06)

        elif style == "meshuggah_ghost_poly":
            if i % 4 == 0 or is_group:
                add(t, KICK, 113 + rng.randint(-4, 6), 0.006)
            if is_down or (i % 3 == 1 and rng.random() < 0.4):
                add(t, SNARE, 106, 0.01)
            if rng.random() < 0.50:
                add(t, SIDESTICK, 48 + rng.randint(0, 14), 0.004)
            if rng.random() < 0.40:
                add(t, CLHAT, 65, 0.003)

        elif style == "tool_open_odd":
            if is_group and rng.random() < 0.65:
                add(t, KICK, 94, 0.008)
            if is_down or rng.random() < 0.22:
                add(t, SNARE, 100, 0.011)
            if is_group or rng.random() < 0.35:
                add(t, OPENHAT, 82, 0.006)
            if rng.random() < 0.30:
                add(t, RIDE, 76, 0.05)

        elif style == "double_ride":
            if is_group or rng.random() < 0.48:
                add(t, KICK, 118, 0.005)
            if is_down:
                add(t, SNARE, 110, 0.009)
            if rng.random() < 0.65:
                add(t, RIDE, 80 + rng.randint(0, 10), 0.055)

        elif style == "tom_ghost_fill":
            if is_group:
                add(t, KICK, 101, 0.008)
            if is_down:
                add(t, SNARE, 104, 0.01)
            if rng.random() < 0.40:
                add(t, SIDESTICK, 50, 0.004)
            if bar_pos > num - 4 and rng.random() < 0.5:
                tom = [TOM_H, TOM_M, TOM_L][rng.randint(0, 2)]
                add(t, tom, 87, 0.018)

        elif style == "open_china_prog":
            if is_group:
                add(t, KICK, 102, 0.008)
            if is_down or bar_pos in groups:
                add(t, SNARE, 99, 0.01)
            if is_down or rng.random() < 0.28:
                add(t, CHINA if rng.random() < 0.35 else OPENHAT, 100, 0.07)

        elif style == "four_over_three_ghost":
            if i % 4 == 0 or is_group:
                add(t, KICK, 114, 0.006)
            if is_down or i % 3 == 1:
                add(t, SNARE, 107, 0.01)
            if rng.random() < 0.55:
                add(t, SIDESTICK, 49 + rng.randint(0, 12), 0.004)
            if rng.random() < 0.40:
                add(t, CLHAT, 66, 0.003)

        # Further expanded styles
        elif style == "polymetric_9over4":
            if i % 9 == 0 or is_group:
                add(t, KICK, 111 + rng.randint(-3, 5), 0.007)
            if is_down or i % 4 == 2:
                add(t, SNARE, 105, 0.01)
            if rng.random() < 0.46:
                add(t, CLHAT, 67, 0.003)

        elif style == "meshuggah_ghost_china":
            if is_group or (i % 4 == 0 and rng.random() < 0.38):
                add(t, KICK, 115 + rng.randint(-4, 6), 0.006)
            if is_down:
                add(t, SNARE, 108, 0.01)
            if rng.random() < 0.48:
                add(t, SIDESTICK, 47 + rng.randint(0, 15), 0.004)
            if is_down or rng.random() < 0.18:
                add(t, CHINA, 104, 0.085)

        elif style == "tool_cascade":
            if is_group and rng.random() < 0.60:
                add(t, KICK, 95, 0.008)
            if is_down or rng.random() < 0.24:
                add(t, SNARE, 100, 0.011)
            if bar_pos > num - 5 and rng.random() < 0.48:
                tom = [TOM_H, TOM_M, TOM_L][rng.randint(0, 2)]
                add(t, tom, 86 + rng.randint(0, 10), 0.016)
            if rng.random() < 0.32:
                add(t, RIDE, 78, 0.05)

        elif style == "blast_ride":
            if i % 2 == 0:
                add(t, KICK, 120, 0.004)
            add(t, SNARE, 113, 0.005)
            if rng.random() < 0.55:
                add(t, RIDE if rng.random() < 0.6 else BELL, 82, 0.04)
            if rng.random() < 0.40:
                add(t, CLHAT, 88, 0.002)

        elif style == "double_china":
            if is_group or rng.random() < 0.52:
                add(t, KICK, 119, 0.005)
            if is_down:
                add(t, SNARE, 111, 0.009)
            if is_down or rng.random() < 0.22:
                add(t, CHINA, 107, 0.09)
            if rng.random() < 0.30:
                add(t, CLHAT, 62, 0.003)

        elif style == "open_ghost_prog":
            if is_group and rng.random() < 0.62:
                add(t, KICK, 97, 0.008)
            if is_down or rng.random() < 0.26:
                add(t, SNARE, 101, 0.01)
            if rng.random() < 0.58:
                add(t, SIDESTICK, 48 + rng.randint(0, 14), 0.004)
            if is_group or rng.random() < 0.36:
                add(t, OPENHAT, 80, 0.006)

        elif style == "seven_over_four":
            if i % 7 == 0 or is_group:
                add(t, KICK, 113, 0.007)
            if is_down or i % 4 == 1:
                add(t, SNARE, 106, 0.01)
            if rng.random() < 0.50:
                add(t, CLHAT, 69, 0.003)

        elif style == "thirteen_chug_ghost":
            if is_group or (i % 4 == 0 and rng.random() < 0.40):
                add(t, KICK, 116 + rng.randint(-3, 6), 0.006)
            if is_down or (bar_pos % 3 == 1 and rng.random() < 0.48):
                add(t, SNARE, 109, 0.01)
            if rng.random() < 0.52:
                add(t, SIDESTICK, 46 + rng.randint(0, 16), 0.004)
            if rng.random() < 0.42:
                add(t, CLHAT, 66, 0.003)

        elif style == "ride_ghost_odd":
            if is_group and rng.random() < 0.56:
                add(t, KICK, 94, 0.008)
            if is_down or rng.random() < 0.22:
                add(t, SNARE, 99, 0.011)
            if rng.random() < 0.60:
                add(t, SIDESTICK, 50 + rng.randint(0, 12), 0.004)
            if rng.random() < 0.68:
                add(t, RIDE, 77 + rng.randint(0, 11), 0.055)

        elif style == "china_poly":
            if i % 5 == 0 or is_group:
                add(t, KICK, 109, 0.007)
            if is_down or rng.random() < 0.28:
                add(t, SNARE, 102, 0.01)
            if is_down or rng.random() < 0.20:
                add(t, CHINA, 105, 0.08)
            if rng.random() < 0.44:
                add(t, CLHAT, 70, 0.003)

        elif style == "tool_poly_ghost":
            if is_group and rng.random() < 0.58:
                add(t, KICK, 94 + rng.randint(0, 10), 0.008)
            if is_down or (bar_pos % 3 == 1 and rng.random() < 0.30):
                add(t, SNARE, 100, 0.011)
            if rng.random() < 0.55:
                add(t, SIDESTICK, 50 + rng.randint(0, 14), 0.004)
            if rng.random() < 0.42:
                add(t, RIDE, 78, 0.05)
        elif style == "meshuggah_open_chug":
            if is_group or (i % 4 == 0 and rng.random() < 0.40):
                add(t, KICK, 116 + rng.randint(-4, 7), 0.006)
            if is_down:
                add(t, SNARE, 109, 0.01)
            if is_group or rng.random() < 0.28:
                add(t, OPENHAT if rng.random() < 0.45 else CLHAT, 78, 0.004)
        elif style == "blast_ghost_ride":
            if i % 2 == 0:
                add(t, KICK, 120, 0.004)
            add(t, SNARE, 112, 0.005)
            if rng.random() < 0.48:
                add(t, SIDESTICK, 46 + rng.randint(0, 12), 0.004)
            if rng.random() < 0.35:
                add(t, RIDE, 82, 0.05)
        elif style == "periphery_china":
            if is_group or i % 5 == 0:
                add(t, KICK, 112, 0.007)
            if is_down or rng.random() < 0.30:
                add(t, SNARE, 105, 0.01)
            if is_down or rng.random() < 0.22:
                add(t, CHINA, 103, 0.08)
            if rng.random() < 0.40:
                add(t, OPENHAT if rng.random() < 0.3 else CLHAT, 74, 0.004)
        elif style == "odd_cascade_poly":
            if is_group:
                add(t, KICK, 100, 0.008)
            if is_down or i % 3 == 1:
                add(t, SNARE, 104, 0.01)
            if bar_pos > num - 5 and rng.random() < 0.50:
                tom = [TOM_H, TOM_M, TOM_L][rng.randint(0, 2)]
                add(t, tom, 88 + rng.randint(0, 12), 0.018)
            if rng.random() < 0.30:
                add(t, RIDE, 76, 0.05)
        elif style == "double_open_prog":
            if is_group or rng.random() < 0.52:
                add(t, KICK, 119, 0.005)
            if is_down:
                add(t, SNARE, 111, 0.009)
            if is_group or rng.random() < 0.35:
                add(t, OPENHAT, 80, 0.005)
        elif style == "ghost_china_odd":
            if is_group and rng.random() < 0.62:
                add(t, KICK, 97, 0.008)
            if is_down:
                add(t, SNARE, 101, 0.01)
            if rng.random() < 0.60:
                add(t, SIDESTICK, 48 + rng.randint(0, 16), 0.004)
            if is_down or rng.random() < 0.18:
                add(t, CHINA, 102, 0.08)
        elif style == "ride_bell_poly":
            if is_group or i % 4 == 0:
                add(t, KICK, 96, 0.008)
            if is_down or bar_pos % 3 == 2:
                add(t, SNARE, 98, 0.01)
            add(t, BELL if rng.random() < 0.35 else RIDE, 80 + rng.randint(0, 12), 0.065)
        elif style == "seven_chug_ghost":
            if is_group or (i % 7 == 0 and rng.random() < 0.45):
                add(t, KICK, 114 + rng.randint(-3, 6), 0.006)
            if is_down or (bar_pos % 2 == 1 and rng.random() < 0.40):
                add(t, SNARE, 107, 0.01)
            if rng.random() < 0.50:
                add(t, SIDESTICK, 49 + rng.randint(0, 13), 0.004)
        elif style == "eleven_poly":
            if i % 11 == 0 or is_group:
                add(t, KICK, 110, 0.007)
            if is_down or i % 4 == 1:
                add(t, SNARE, 103, 0.01)
            if rng.random() < 0.48:
                add(t, CLHAT, 68, 0.003)
        elif style == "tool_open_ride":
            if is_group and rng.random() < 0.60:
                add(t, KICK, 93, 0.008)
            if is_down or rng.random() < 0.25:
                add(t, SNARE, 99, 0.011)
            if is_group or rng.random() < 0.32:
                add(t, OPENHAT, 81, 0.006)
            if rng.random() < 0.55:
                add(t, RIDE, 77, 0.05)
        elif style == "meshuggah_sidestick_poly":
            if i % 3 == 0 or is_group:
                add(t, KICK, 115 + rng.randint(-4, 5), 0.006)
            if is_down:
                add(t, SNARE, 108, 0.01)
            if rng.random() < 0.52:
                add(t, SIDESTICK, 51 + rng.randint(0, 14), 0.004)
            if rng.random() < 0.38:
                add(t, CLHAT, 66, 0.003)
        elif style == "blast_to_odd_groove":
            phase = i / max(1, len(times))
            if phase < 0.35:
                if i % 2 == 0:
                    add(t, KICK, 122, 0.004)
                add(t, SNARE, 113, 0.005)
            else:
                if is_group:
                    add(t, KICK, 106, 0.008)
                if is_down or bar_pos in groups[1:]:
                    add(t, SNARE, 102, 0.01)
            if rng.random() < 0.40:
                add(t, CLHAT, 70, 0.003)
        elif style == "tom_ride_fill":
            if is_group:
                add(t, KICK, 101, 0.008)
            if is_down:
                add(t, SNARE, 105, 0.01)
            if bar_pos > num - 4 and rng.random() < 0.55:
                tom = [TOM_H, TOM_M, TOM_L, TOM_F][rng.randint(0, 3)]
                add(t, tom, 89 + rng.randint(0, 10), 0.02)
            if rng.random() < 0.35:
                add(t, RIDE, 75, 0.05)
        elif style == "open_ghost_china":
            if is_group and rng.random() < 0.65:
                add(t, KICK, 98, 0.008)
            if is_down:
                add(t, SNARE, 100, 0.01)
            if rng.random() < 0.50:
                add(t, SIDESTICK, 47 + rng.randint(0, 15), 0.004)
            if is_down or rng.random() < 0.25:
                add(t, CHINA if rng.random() < 0.4 else OPENHAT, 99, 0.07)
        elif style == "polymetric_11over4":
            if i % 11 == 0 or is_group:
                add(t, KICK, 111 + rng.randint(-3, 5), 0.007)
            if is_down or i % 4 == 2:
                add(t, SNARE, 104, 0.01)
            if rng.random() < 0.45:
                add(t, CLHAT, 67, 0.003)

        # v11 new styles
        elif style == "math_rock_odd":
            if is_group or (i % 5 == 0 and rng.random() < 0.4):
                add(t, KICK, 108 + rng.randint(-4, 6), 0.007)
            if is_down or bar_pos % 3 == 2:
                add(t, SNARE, 102, 0.011)
            if rng.random() < 0.42:
                add(t, RIDE if rng.random() < 0.6 else BELL, 74 + rng.randint(0, 10), 0.055)
            if rng.random() < 0.25:
                add(t, SIDESTICK, 48 + rng.randint(0, 12), 0.004)

        elif style == "half_time_prog":
            if is_group and rng.random() < 0.55:
                add(t, KICK, 112, 0.009)
            if is_down or (bar_pos == num // 2 and rng.random() < 0.7):
                add(t, SNARE, 100, 0.012)
            if rng.random() < 0.35:
                add(t, OPENHAT if rng.random() < 0.3 else CLHAT, 72, 0.005)

        elif style == "animals_as_leaders":
            if is_group or i % 3 == 0:
                add(t, KICK, 116 + rng.randint(-5, 7), 0.006)
            if is_down or (rng.random() < 0.22 and bar_pos in groups):
                add(t, SNARE, 109, 0.01)
            if rng.random() < 0.38:
                add(t, RIDE, 81 + rng.randint(0, 8), 0.06)
            if rng.random() < 0.28:
                add(t, SIDESTICK, 50, 0.004)

        elif style == "polymetric_13over8":
            if i % 13 == 0 or is_group:
                add(t, KICK, 110, 0.007)
            if is_down or i % 8 == 3:
                add(t, SNARE, 103, 0.01)
            if rng.random() < 0.48:
                add(t, CLHAT, 69, 0.003)

        elif style == "ghost_china_ride":
            if is_group and rng.random() < 0.6:
                add(t, KICK, 96, 0.008)
            if is_down:
                add(t, SNARE, 101, 0.011)
            if rng.random() < 0.58:
                add(t, SIDESTICK, 46 + rng.randint(0, 16), 0.004)
            if is_down or rng.random() < 0.22:
                add(t, CHINA if rng.random() < 0.45 else RIDE, 102, 0.075)

        elif style == "double_blast_odd":
            if i % 2 == 0 or is_group:
                add(t, KICK, 120, 0.004)
            if is_down or i % 3 == 0:
                add(t, SNARE, 114, 0.005)
            if rng.random() < 0.5:
                add(t, CLHAT, 88, 0.002)

        elif style == "ride_open_poly":
            if is_group or i % 4 == 0:
                add(t, KICK, 99, 0.008)
            if is_down or bar_pos % 3 == 1:
                add(t, SNARE, 97, 0.01)
            if rng.random() < 0.65:
                add(t, OPENHAT if rng.random() < 0.4 else RIDE, 79, 0.006)

        elif style == "tom_cascade_odd":
            if is_group:
                add(t, KICK, 103, 0.008)
            if is_down:
                add(t, SNARE, 106, 0.01)
            if bar_pos > num - 5 and rng.random() < 0.6:
                tom = [TOM_H, TOM_M, TOM_L, TOM_F][rng.randint(0, 3)]
                add(t, tom, 90 + rng.randint(0, 12), 0.018)

        elif style == "meshuggah_half_chug":
            if is_group or (i % 4 == 0 and rng.random() < 0.35):
                add(t, KICK, 115 + rng.randint(-4, 6), 0.007)
            if is_down or (bar_pos % 2 == 1 and rng.random() < 0.45):
                add(t, SNARE, 108, 0.01)
            if rng.random() < 0.42:
                add(t, CLHAT, 68, 0.003)

        elif style == "tool_odd_fill":
            if is_group and rng.random() < 0.65:
                add(t, KICK, 94, 0.008)
            if is_down or rng.random() < 0.25:
                add(t, SNARE, 99, 0.011)
            if bar_pos > num - 4 and rng.random() < 0.5:
                tom = [TOM_H, TOM_M][rng.randint(0, 1)]
                add(t, tom, 86, 0.015)
            if rng.random() < 0.35:
                add(t, RIDE, 77, 0.05)

        else:
            if is_group:
                add(t, KICK, 102, 0.008)
            if is_down:
                add(t, SNARE, 97, 0.01)
            if rng.random() < 0.52:
                add(t, CLHAT, 72, 0.003)

    events.sort(key=lambda e: e["time"])
    return events


def generate_variations(meter: Dict, bpm: float, n: int = 5, bars: int = 8) -> List[List[Dict]]:
    """Generate n distinct variation takes with high diversity."""
    takes = []
    rng_global = random.Random(42 + int(bpm) % 100)
    used_styles = set()
    for i in range(n):
        # Prefer unused styles for the five takes
        available = [s for s in STYLES if s not in used_styles]
        if not available or rng_global.random() < 0.22:
            style = rng_global.choice(STYLES)
        else:
            style = rng_global.choice(available)
        used_styles.add(style)
        seed = 1000 + i * 73 + int(bpm * 17) % 2000 + hash(style) % 500
        pattern = _make_pattern(style, meter, bpm, bars, seed)
        local = random.Random(seed + 19)
        scale = 0.55 + 0.72 * local.random()  # wider range
        ghost_boost = local.random() < 0.72
        fill_boost = local.random() < 0.58
        hat_drop = local.random() < 0.48
        density_cull = local.random() < 0.58
        accent_boost = local.random() < 0.45
        china_boost = local.random() < 0.32
        # Bar-wise density modulation for more variation
        num = meter.get("numerator", 7)
        bar_dur = (num / float(meter.get("denominator", 8))) * 4.0 * (60.0 / bpm)
        for e in pattern:
            e["velocity"] = max(1, min(127, int(e["velocity"] * scale)))
            bar_idx = int(e["time"] / max(0.1, bar_dur))
            bar_mod = 0.85 + 0.3 * ((bar_idx % 3) / 2.0)  # subtle bar variation
            e["velocity"] = max(1, min(127, int(e["velocity"] * bar_mod)))
            if ghost_boost and e["note"] == SIDESTICK:
                e["velocity"] = min(127, int(e["velocity"] * 1.48))
            if accent_boost and e["note"] in (KICK, SNARE) and e["velocity"] > 95:
                e["velocity"] = min(127, int(e["velocity"] * 1.18))
            if fill_boost and e["note"] in (TOM_H, TOM_M, TOM_L, TOM_F, CRASH, CHINA):
                e["velocity"] = min(127, e["velocity"] + 28)
            if china_boost and e["note"] == CHINA:
                e["velocity"] = min(127, int(e["velocity"] * 1.20))
            if hat_drop and e["note"] in (CLHAT, OPENHAT) and local.random() < 0.22:
                e["velocity"] = max(1, int(e["velocity"] * 0.52))
            if density_cull and e["note"] in (CLHAT, OPENHAT, SIDESTICK) and local.random() < 0.16:
                e["velocity"] = 0
            # Occasional slight timing nudge for diversity
            if local.random() < 0.15:
                e["time"] = max(0.0, e["time"] + local.uniform(-0.012, 0.012))
        pattern = [e for e in pattern if e["velocity"] > 0]
        takes.append(pattern)
    return takes
