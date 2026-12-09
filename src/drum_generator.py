"""Odd-time prog/metal drum pattern generator for SD3.

Group-aware, accent-locked patterns supporting Meshuggah chugs (4-over-3, clockworks, rational, 13-style),
Tool ghosts and odd backbeats, djent/polymetric, blasts-to-groove, double-bass, ride/china/bell,
fills, periphery/tesseract/animals, and expanded style variants.
Five highly diverse takes per call with thematic consistency, bar-wise density/ghost evolution,
style cycling, and phrase-aware fills. Expanded diversity with more polymetric layers, style families (gojira, btbam_colors, vildhjarta_masstaden etc.), stronger modulation, and higher cycling rate.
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
    "meshuggah_obzen_lock", "tool_aenima", "periphery_marigold_odd", "djent_clock", "math_rational",
    "cascade_poly_odd", "open_hat_china", "blast_ghost_poly", "double_bass_nyquist", "ride_poly_odd",
    "vildhjarta_thall", "hlb_poly", "monuments_odd", "after_the_burial_poly", "car_bomb_clock",
    "dillinger_poly_odd", "polyphia_prog", "tesseract_alters", "animals_weightless", "meshuggah_immutable",
    "btbam_odd", "protest_the_hero", "the_contortionist", "veil_of_maya", "chimp_spanner",
    "cloudkicker_poly", "scale_the_summit", "between_the_buried", "the_faceless", "born_of_osiris",
    "periphery_reptile_odd", "animals_weightless_poly", "meshuggah_catch33_lock", "tool_lateralus_odd",
    "gojira_odd", "meshuggah_immutable_poly", "tool_lateralus_ghost", "periphery_marigold_fill",
    "animals_cascade", "btbam_colors", "protest_fortress", "contortionist_language", "veil_the_common",
    "chimp_all_roads", "cloudkicker_let_yourself", "scale_summit_prog", "faceless_planetary",
    "osiris_the_discovery", "vildhjarta_masstaden", "monuments_gnosis", "hlb_the_great",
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
    grid_step = unit / max(2.0, float(subdiv) / 1.7)
    if grid_step < 0.007:
        grid_step = unit / 4.0

    def add(t_rel: float, note: int, vel: int, dur: float = 0.04):
        if 0 <= t_rel < bar_dur:
            events.append({"time": t_rel, "note": note, "velocity": max(1, min(127, int(vel))), "duration": dur})

    # Strong group-start accents (prog lock)
    for i, gs in enumerate(group_starts):
        accent = 120 + rng.randint(-5, 7)
        if style.startswith("meshuggah") or style.startswith("djent"):
            add(gs, KICK, accent)
            if rng.random() < 0.82:
                add(gs + unit * 0.48, KICK, accent - 6)
            # Secondary lock
            off = unit * rng.choice([0.22, 0.48, 0.72])
            add(gs + off, SNARE if i % 2 else KICK, 96 + rng.randint(-12, 16))
        elif "tool" in style or "ghost" in style:
            add(gs, SNARE if i % 2 == 0 else KICK, accent - 4)
            for k in range(1, 11):
                if rng.random() < ghost_density * 0.85:
                    add(gs + unit * (k * 0.14), SIDESTICK, 20 + rng.randint(0, 38))
        elif "blast" in style:
            n_hits = int(density * 18)
            for j in range(n_hits):
                t = gs + j * (unit / 5.2)
                add(t, KICK if j % 2 == 0 else SNARE, 102 + rng.randint(-12, 16), 0.010)
        elif "double" in style:
            add(gs, KICK, accent)
            add(gs + unit * 0.24, KICK, accent - 4)
            if i % 2 == 0:
                add(gs, CHINA if "china" in style else RIDE, 96 + rng.randint(-8, 12), 0.36)
        else:
            add(gs, KICK if i % 2 == 0 else SNARE, accent)

    # Style-specific layers for authenticity and diversity
    if "clockworks" in style or "rational" in style or "nyquist" in style:
        for j in range(int(22 * density)):
            t = (j * unit * 0.23) % bar_dur
            if min(abs(t - gs) for gs in group_starts) > unit * 0.05:
                add(t, KICK, 86 + rng.randint(-14, 20))
                if j % 4 == 0:
                    add(t, SNARE, 78 + rng.randint(-12, 14))
    elif "car_bomb" in style or "dillinger" in style or "polymetric" in style:
        poly_period = bar_dur * rng.choice([0.58, 0.65, 0.72])
        for p in range(int(20 * density)):
            t = (p * poly_period / 8.0) % bar_dur
            if min(abs(t - gs) for gs in group_starts) > unit * 0.10:
                add(t, KICK, 84 + rng.randint(-14, 24))
                if rng.random() < 0.52:
                    add(t + 0.002, CHINA, 70 + rng.randint(0, 20))
    elif "4over3" in style or "13" in style or "poly" in style:
        poly_period = bar_dur * (3.0 / 4.0) if (num % 3 == 0 or "4over3" in style or "13" in style) else bar_dur * 0.65
        for p in range(int(16 * density)):
            t = (p * poly_period / 6.5) % bar_dur
            if min(abs(t - gs) for gs in group_starts) > unit * 0.12:
                add(t, KICK, 87 + rng.randint(-14, 20))
                if rng.random() < 0.55:
                    add(t + 0.002, CHINA if rng.random() < 0.55 else CRASH, 70 + rng.randint(0, 16))

    if "ride" in style or "periphery" in style or "tool" in style or "bell" in style:
        for j in range(int(12 * density)):
            t = j * (bar_dur / 8.2)
            note = BELL if rng.random() < 0.48 else RIDE
            add(t, note, 78 + rng.randint(-16, 22), 0.18)

    if "china" in style or "double" in style:
        for gs in group_starts[::2]:
            add(gs, CHINA, 98 + rng.randint(-8, 16), 0.38)
            add(gs + unit * 0.48, KICK, 112)

    if "open_hat" in style or "cascade" in style or "hat" in style or "open" in style:
        for j in range(int(18 * density)):
            t = j * (unit * 0.35)
            note = OPENHAT if j % 3 == 0 else CLHAT
            add(t, note, 66 + rng.randint(-14, 24), 0.018)

    # Phrase-aware fills
    if "fill" in style or rng.random() < 0.32:
        fill_start = bar_dur - unit * 3.5
        toms = [TOM_H, TOM_M, TOM_L, FLOOR, TOM_M, FLOOR, TOM_H, TOM_L, TOM_M, FLOOR]
        for k, tom in enumerate(toms):
            add(fill_start + k * unit * 0.24, tom, 90 + rng.randint(-20, 20), 0.040)
        add(bar_dur - 0.005, CRASH, 116)

    # Musical ghosts and hats (off-group preference)
    for j in range(int(24 * ghost_density)):
        base_gs = rng.choice(group_starts)
        offset = unit * rng.choice([0.18, 0.28, 0.42, 0.58, 0.68, 0.82, 0.90])
        t = (base_gs + offset) % bar_dur
        if min(abs(t - gs) for gs in group_starts) > unit * 0.07:
            add(t, SIDESTICK, 12 + rng.randint(0, 40), 0.004)
            if rng.random() < 0.62:
                add(t + 0.001, CLHAT, 36 + rng.randint(-12, 26), 0.008)

    # Cull near-overlaps for cleanliness (preserve diversity)
    events.sort(key=lambda e: e["time"])
    cleaned = []
    last_t = -1.0
    last_note = -1
    for e in events:
        if e["time"] - last_t > 0.003 or e["note"] not in (KICK, SNARE) or e["note"] != last_note:
            cleaned.append(e)
            last_t = e["time"]
            last_note = e["note"]
        elif rng.random() < 0.15:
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
        ("meshuggah_chug", 1.35, 0.12),
        ("tool_ghost_heavy", 0.62, 0.97),
        ("djent_poly", 1.25, 0.22),
        ("double_bass_china", 1.45, 0.06),
        ("math_rock", 0.72, 0.75),
        ("meshuggah_4over3", 1.30, 0.15),
        ("blast_to_groove", 1.20, 0.25),
        ("periphery_ride", 0.82, 0.55),
        ("open_hat_poly", 1.10, 0.33),
        ("ride_bell_prog", 0.74, 0.65),
        ("meshuggah_13style", 1.36, 0.10),
        ("tool_polymetric", 0.66, 0.93),
        ("double_bass_poly", 1.40, 0.08),
        ("cascade_open", 0.84, 0.55),
        ("math_rock_fill", 0.77, 0.70),
        ("periphery_ghost", 0.80, 0.62),
        ("meshuggah_chug_poly", 1.32, 0.14),
        ("tool_odd_ghost", 0.60, 0.98),
        ("djent_open", 1.22, 0.24),
        ("blast_double", 1.30, 0.16),
        ("cascade_poly", 0.87, 0.50),
        ("open_hat_ghost", 1.00, 0.52),
        ("math_odd_fill", 0.79, 0.68),
        ("double_bass_odd", 1.42, 0.07),
        ("meshuggah_heavy_poly", 1.38, 0.11),
        ("tool_ghost_cascade", 0.61, 0.96),
        ("djent_13", 1.26, 0.20),
        ("periphery_odd", 0.85, 0.50),
        ("blast_odd", 1.24, 0.22),
        ("open_hat_prog", 1.08, 0.38),
        ("math_rock_odd", 0.76, 0.70),
        ("cascade_ghost", 0.83, 0.58),
        ("meshuggah_nyquist", 1.40, 0.09),
        ("tool_lateralus", 0.64, 0.94),
        ("animals_poly", 1.16, 0.30),
        ("tesseract_odd", 0.89, 0.57),
        ("meshuggah_obzen", 1.42, 0.08),
        ("periphery_tesseract", 0.81, 0.60),
        ("djent_periphery", 1.20, 0.28),
        ("meshuggah_bleed", 1.35, 0.13),
        ("meshuggah_clockworks", 1.46, 0.07),
        ("meshuggah_rational", 1.38, 0.11),
        ("tool_schism", 0.58, 0.99),
        ("periphery_reptile", 0.86, 0.52),
        ("tesseract_one", 0.82, 0.60),
        ("animals_as_leaders", 1.14, 0.33),
        ("car_bomb_poly", 1.42, 0.09),
        ("the_dillinger_escape_plan", 1.26, 0.18),
        ("polyphia_odd", 0.70, 0.72),
        ("plini_prog", 0.65, 0.68),
        ("intervals_odd", 0.76, 0.62),
        ("meshuggah_rational_lock", 1.44, 0.08),
        ("tool_fear_inoculum", 0.62, 0.97),
        ("periphery_marigold", 0.84, 0.56),
        ("blast_china_odd", 1.28, 0.19),
        ("meshuggah_obzen_lock", 1.41, 0.09),
        ("tool_aenima", 0.63, 0.95),
        ("periphery_marigold_odd", 0.83, 0.57),
        ("djent_clock", 1.23, 0.26),
        ("math_rational", 0.75, 0.71),
        ("cascade_poly_odd", 0.86, 0.53),
        ("open_hat_china", 1.05, 0.40),
        ("blast_ghost_poly", 1.19, 0.24),
        ("double_bass_nyquist", 1.39, 0.10),
        ("ride_poly_odd", 0.78, 0.64),
        ("vildhjarta_thall", 1.28, 0.18),
        ("hlb_poly", 1.22, 0.25),
        ("monuments_odd", 1.15, 0.32),
        ("after_the_burial_poly", 1.30, 0.15),
        ("car_bomb_clock", 1.45, 0.08),
        ("dillinger_poly_odd", 1.24, 0.20),
        ("polyphia_prog", 0.68, 0.75),
        ("tesseract_alters", 0.80, 0.58),
        ("animals_weightless", 1.12, 0.35),
        ("meshuggah_immutable", 1.48, 0.06),
        ("btbam_odd", 1.18, 0.28),
        ("protest_the_hero", 0.85, 0.48),
        ("the_contortionist", 0.78, 0.55),
        ("veil_of_maya", 1.25, 0.22),
        ("chimp_spanner", 0.92, 0.40),
        ("cloudkicker_poly", 1.10, 0.35),
        ("scale_the_summit", 0.70, 0.65),
        ("between_the_buried", 1.32, 0.16),
        ("the_faceless", 1.20, 0.24),
        ("born_of_osiris", 1.15, 0.30),
        ("periphery_reptile_odd", 0.88, 0.52),
        ("animals_weightless_poly", 1.05, 0.38),
        ("meshuggah_catch33_lock", 1.42, 0.09),
        ("tool_lateralus_odd", 0.66, 0.92),
        ("gojira_odd", 1.22, 0.20),
        ("meshuggah_immutable_poly", 1.50, 0.05),
        ("tool_lateralus_ghost", 0.58, 0.99),
        ("periphery_marigold_fill", 0.90, 0.48),
        ("animals_cascade", 1.08, 0.40),
        ("btbam_colors", 1.16, 0.30),
        ("protest_fortress", 0.82, 0.52),
        ("contortionist_language", 0.75, 0.58),
        ("veil_the_common", 1.28, 0.18),
        ("chimp_all_roads", 0.95, 0.38),
        ("cloudkicker_let_yourself", 1.05, 0.42),
        ("scale_summit_prog", 0.68, 0.68),
        ("faceless_planetary", 1.24, 0.22),
        ("osiris_the_discovery", 1.18, 0.28),
        ("vildhjarta_masstaden", 1.32, 0.14),
        ("monuments_gnosis", 1.12, 0.35),
        ("hlb_the_great", 1.26, 0.16),
    ]

    for i in range(n):
        theme_style, base_dens, base_ghost = themes[i % len(themes)]
        dens = base_dens * rng_base.uniform(0.45, 1.65)
        ghost = base_ghost * rng_base.uniform(0.30, 1.80)
        style = theme_style if rng_base.random() < 0.58 else rng_base.choice(style_pool)
        take_rng = random.Random(rng_base.randint(0, 10**9))

        all_events = []
        for b in range(bars):
            # Stronger density envelope and ghost modulation for higher diversity
            bar_dens = dens * (0.25 + 1.20 * math.sin(b * 0.68 + i * 0.62))
            bar_ghost = ghost * (0.10 + 1.55 * take_rng.random())
            # Higher style cycling chance for diversity while preserving theme
            bar_style = style if take_rng.random() < 0.18 else take_rng.choice(style_pool)
            # Occasional fill emphasis every 4 bars or randomly
            if b % 4 == 3 or take_rng.random() < 0.22:
                bar_style = bar_style + "_fill" if "fill" not in bar_style else bar_style
            bar_events = _make_pattern(bar_style, groups, bar_dur, num, den, take_rng, bar_dens, bar_ghost)
            for e in bar_events:
                e["time"] += b * bar_dur
            all_events.extend(bar_events)

        all_events.sort(key=lambda e: e["time"])
        takes.append(all_events)

    return takes


__all__ = ["generate_variations"]
