"""Odd-time prog/metal drum pattern generator for SD3.

Group-aware, accent-locked patterns supporting Meshuggah chugs (4-over-3, clockworks, rational, 13-style, immutable, nyquist),
Tool ghosts and odd backbeats, djent/polymetric, blasts-to-groove, double-bass, ride/china/bell,
fills, periphery/tesseract/animals, and expanded style variants.
Five highly diverse takes per call with thematic consistency, bar-wise density/ghost evolution,
style cycling, and phrase-aware fills. Expanded diversity with more polymetric layers, style families, stronger positive modulation, higher cycling rate, and distinct take personalities (chug-lock, ghost-cascade, poly-overlay, double-blast, math-fill, thall-cascade). Forced contrasting themes for the five variations with wider density contrast (0.28-2.35), higher theme preference (0.94), denser polymetric/clockworks layers (42/38/34 hits), more aggressive style cycling and density envelopes, and additional extreme/thall/clockworks variants for greater diversity while preserving take personalities. v47.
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
    "meshuggah_immutable", "meshuggah_immutable_poly", "meshuggah_clockworks_poly", "meshuggah_rational_extreme",
    "meshuggah_immutable_extreme", "meshuggah_clockworks_extreme", "meshuggah_nyquist_extreme",
    "meshuggah_catch33_extreme", "meshuggah_obzen_extreme", "meshuggah_bleed_extreme",
    "tool_ghost_heavy", "tool_backbeat_odd", "tool_ride_ghost", "tool_odd_backbeat", "tool_polymetric",
    "tool_odd_ghost", "tool_ghost_cascade", "tool_odd_fill", "tool_lateralus", "tool_schism", "tool_fear",
    "tool_lateralus_ghost", "tool_schism_ghost", "tool_aenima_odd", "tool_fear_extreme_ghost",
    "tool_lateralus_extreme_ghost", "tool_schism_extreme_poly",
    "djent_chug", "djent_poly", "djent_syncopated", "djent_open", "djent_13", "djent_ghost_poly",
    "djent_periphery", "djent_clock", "djent_extreme_poly", "djent_nyquist_lock", "djent_thall_lock",
    "periphery_ride", "periphery_china", "periphery_ghost", "periphery_poly",
    "periphery_odd", "periphery_tesseract", "periphery_reptile", "periphery_marigold", "periphery_marigold_fill",
    "periphery_thall", "periphery_thall_extreme", "periphery_thall_lock", "periphery_thall_nyquist",
    "blast_groove", "blast_half", "blast_to_groove", "blast_double", "blast_odd", "blast_china_odd",
    "double_bass_china", "double_bass_ride", "double_kick_poly", "double_bass_odd", "double_bass_poly",
    "double_bass_nyquist", "double_bass_extreme", "math_rock", "math_poly", "math_odd_fill", "math_rock_fill", "math_rock_odd",
    "cascade_ghost", "open_hat_poly", "ghost_tom_cascade", "ghost_cascade", "cascade_poly",
    "open_hat_ghost", "open_hat_prog", "china_ride_blast", "fill_heavy", "polymetric_overlay",
    "ride_bell_prog", "ride_china_prog", "snare_ghost_odd", "kick_snare_lock", "open_close_hat",
    "floor_accent", "cascade_open", "math_odd_prog", "animals_poly", "animals_as_leaders",
    "tesseract_odd", "tesseract_one", "polyphia_odd", "plini_prog", "intervals_odd",
    "car_bomb_poly", "the_dillinger_escape_plan", "car_bomb_clock", "dillinger_poly_odd", "car_bomb_extreme",
    "meshuggah_rational_lock", "tool_fear_inoculum", "vildhjarta_thall", "hlb_poly",
    "monuments_odd", "after_the_burial_poly", "polyphia_prog", "tesseract_alters",
    "animals_weightless", "btbam_odd", "protest_the_hero", "the_contortionist", "veil_of_maya",
    "chimp_spanner", "cloudkicker_poly", "scale_the_summit", "between_the_buried", "the_faceless",
    "born_of_osiris", "periphery_reptile_odd", "animals_weightless_poly", "meshuggah_catch33_lock",
    "tool_lateralus_odd", "gojira_odd", "animals_cascade", "btbam_colors", "protest_fortress",
    "contortionist_language", "veil_the_common", "chimp_all_roads", "cloudkicker_let_yourself",
    "scale_summit_prog", "faceless_planetary", "osiris_the_discovery", "vildhjarta_masstaden",
    "monuments_gnosis", "hlb_the_great", "meshuggah_nyquist_clock", "tool_fear_ghost", "tool_schism_poly",
    "periphery_extreme_fill", "djent_rational", "blast_immutable", "math_extreme_odd", "cascade_nyquist", "cascade_extreme",
    "open_hat_extreme", "ride_poly_extreme", "vildhjarta_extreme", "cascade_extreme_poly", "open_hat_thall",
    "ride_extreme_poly", "vildhjarta_masstaden_extreme", "cascade_immutable_poly", "djent_clockworks_poly",
    "meshuggah_polymetric_extreme", "tool_ghost_extreme_poly", "periphery_thall_poly", "car_bomb_nyquist",
    "meshuggah_clockworks_4over3", "tool_lateralus_odd_back", "periphery_reptile_poly", "djent_thall_poly",
    "vildhjarta_clockworks", "car_bomb_rational", "math_poly_extreme", "cascade_thall", "open_hat_poly_extreme",
    "meshuggah_4over3_extreme", "tool_schism_poly_ghost", "periphery_thall_cascade", "djent_clockworks_4over3",
    "vildhjarta_thall_poly", "car_bomb_immutable", "math_odd_poly", "cascade_open_extreme", "open_hat_poly_thall",
    "meshuggah_clockworks_4over3_extreme", "tool_schism_ghost_cascade", "djent_thall_nyquist_lock",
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
            if rng.random() < 0.88:
                add(gs + unit * 0.46, KICK, accent - 4)
            # Secondary lock
            off = unit * rng.choice([0.20, 0.46, 0.70, 0.88])
            add(gs + off, SNARE if i % 2 else KICK, 96 + rng.randint(-12, 16))
        elif "tool" in style or "ghost" in style:
            add(gs, SNARE if i % 2 == 0 else KICK, accent - 4)
            for k in range(1, 14):
                if rng.random() < ghost_density * 0.90:
                    add(gs + unit * (k * 0.12), SIDESTICK, 16 + rng.randint(0, 44))
        elif "blast" in style:
            n_hits = int(density * 22)
            for j in range(n_hits):
                t = gs + j * (unit / 5.2)
                add(t, KICK if j % 2 == 0 else SNARE, 102 + rng.randint(-12, 16), 0.008)
        elif "double" in style:
            add(gs, KICK, accent)
            add(gs + unit * 0.22, KICK, accent - 4)
            if i % 2 == 0:
                add(gs, CHINA if "china" in style else RIDE, 96 + rng.randint(-8, 12), 0.36)
        else:
            add(gs, KICK if i % 2 == 0 else SNARE, accent)

    # Style-specific layers for authenticity and diversity
    if "clockworks" in style or "rational" in style or "nyquist" in style or "immutable" in style:
        for j in range(int(42 * density)):
            t = (j * unit * 0.16) % bar_dur
            if min(abs(t - gs) for gs in group_starts) > unit * 0.025:
                add(t, KICK, 90 + rng.randint(-10, 20))
                if j % 3 == 0 or rng.random() < 0.38:
                    add(t, SNARE, 82 + rng.randint(-8, 14))
    elif "car_bomb" in style or "dillinger" in style or "polymetric" in style or "extreme" in style:
        poly_period = bar_dur * rng.choice([0.45, 0.55, 0.62, 0.70])
        for p in range(int(38 * density)):
            t = (p * poly_period / 8.0) % bar_dur
            if min(abs(t - gs) for gs in group_starts) > unit * 0.05:
                add(t, KICK, 88 + rng.randint(-10, 24))
                if rng.random() < 0.68:
                    add(t + 0.002, CHINA, 74 + rng.randint(0, 20))
    elif "4over3" in style or "13" in style or "poly" in style or "clockworks" in style:
        poly_period = bar_dur * (3.0 / 4.0) if (num % 3 == 0 or "4over3" in style or "13" in style) else bar_dur * 0.55
        for p in range(int(34 * density)):
            t = (p * poly_period / 6.0) % bar_dur
            if min(abs(t - gs) for gs in group_starts) > unit * 0.07:
                add(t, KICK, 91 + rng.randint(-10, 20))
                if rng.random() < 0.70:
                    add(t + 0.002, CHINA if rng.random() < 0.65 else CRASH, 74 + rng.randint(0, 16))

    if "ride" in style or "periphery" in style or "tool" in style or "bell" in style:
        for j in range(int(16 * density)):
            t = j * (bar_dur / 8.2)
            note = BELL if rng.random() < 0.55 else RIDE
            add(t, note, 78 + rng.randint(-16, 22), 0.18)

    if "china" in style or "double" in style:
        for gs in group_starts[::2]:
            add(gs, CHINA, 98 + rng.randint(-8, 16), 0.38)
            add(gs + unit * 0.46, KICK, 112)

    if "open_hat" in style or "cascade" in style or "hat" in style or "open" in style:
        for j in range(int(22 * density)):
            t = j * (unit * 0.30)
            note = OPENHAT if j % 3 == 0 else CLHAT
            add(t, note, 66 + rng.randint(-14, 24), 0.014)

    # Phrase-aware fills
    if "fill" in style or rng.random() < 0.40:
        fill_start = bar_dur - unit * 3.6
        toms = [TOM_H, TOM_M, TOM_L, FLOOR, TOM_M, FLOOR, TOM_H, TOM_L, TOM_M, FLOOR, TOM_H, TOM_L]
        for k, tom in enumerate(toms):
            add(fill_start + k * unit * 0.20, tom, 90 + rng.randint(-20, 20), 0.036)
        add(bar_dur - 0.003, CRASH, 116)

    # Musical ghosts and hats (off-group preference)
    for j in range(int(32 * ghost_density)):
        base_gs = rng.choice(group_starts)
        offset = unit * rng.choice([0.14, 0.24, 0.38, 0.54, 0.64, 0.78, 0.86, 0.92])
        t = (base_gs + offset) % bar_dur
        if min(abs(t - gs) for gs in group_starts) > unit * 0.05:
            add(t, SIDESTICK, 8 + rng.randint(0, 46), 0.0032)
            if rng.random() < 0.68:
                add(t + 0.001, CLHAT, 32 + rng.randint(-12, 26), 0.006)

    # Cull near-overlaps for cleanliness (preserve diversity)
    events.sort(key=lambda e: e["time"])
    cleaned = []
    last_t = -1.0
    last_note = -1
    for e in events:
        if e["time"] - last_t > 0.0022 or e["note"] not in (KICK, SNARE) or e["note"] != last_note:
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
        ("meshuggah_chug", 1.38, 0.11),
        ("tool_ghost_heavy", 0.58, 0.99),
        ("djent_poly", 1.28, 0.20),
        ("double_bass_china", 1.48, 0.05),
        ("math_rock", 0.68, 0.78),
        ("meshuggah_4over3", 1.32, 0.14),
        ("blast_to_groove", 1.22, 0.24),
        ("periphery_ride", 0.78, 0.58),
        ("open_hat_poly", 1.12, 0.32),
        ("ride_bell_prog", 0.70, 0.68),
        ("meshuggah_13style", 1.40, 0.09),
        ("tool_polymetric", 0.62, 0.95),
        ("double_bass_poly", 1.42, 0.07),
        ("cascade_open", 0.80, 0.58),
        ("math_rock_fill", 0.74, 0.72),
        ("periphery_ghost", 0.76, 0.64),
        ("meshuggah_chug_poly", 1.36, 0.12),
        ("tool_odd_ghost", 0.56, 0.99),
        ("djent_open", 1.24, 0.22),
        ("blast_double", 1.32, 0.15),
        ("cascade_poly", 0.84, 0.52),
        ("open_hat_ghost", 0.98, 0.55),
        ("math_odd_fill", 0.76, 0.70),
        ("double_bass_odd", 1.45, 0.06),
        ("meshuggah_heavy_poly", 1.40, 0.10),
        ("tool_ghost_cascade", 0.58, 0.97),
        ("djent_13", 1.28, 0.18),
        ("periphery_odd", 0.82, 0.52),
        ("blast_odd", 1.26, 0.20),
        ("open_hat_prog", 1.10, 0.36),
        ("math_rock_odd", 0.72, 0.72),
        ("cascade_ghost", 0.80, 0.60),
        ("meshuggah_nyquist", 1.42, 0.08),
        ("tool_lateralus", 0.60, 0.96),
        ("animals_poly", 1.18, 0.28),
        ("tesseract_odd", 0.86, 0.58),
        ("meshuggah_obzen", 1.44, 0.07),
        ("periphery_tesseract", 0.78, 0.62),
        ("djent_periphery", 1.22, 0.26),
        ("meshuggah_bleed", 1.38, 0.12),
        ("meshuggah_clockworks", 1.48, 0.06),
        ("meshuggah_rational", 1.40, 0.10),
        ("tool_schism", 0.54, 0.99),
        ("periphery_reptile", 0.84, 0.54),
        ("tesseract_one", 0.80, 0.62),
        ("animals_as_leaders", 1.16, 0.32),
        ("car_bomb_poly", 1.44, 0.08),
        ("the_dillinger_escape_plan", 1.28, 0.16),
        ("polyphia_odd", 0.66, 0.74),
        ("plini_prog", 0.62, 0.70),
        ("intervals_odd", 0.74, 0.64),
        ("meshuggah_rational_lock", 1.46, 0.07),
        ("tool_fear_inoculum", 0.58, 0.98),
        ("periphery_marigold", 0.80, 0.58),
        ("blast_china_odd", 1.30, 0.18),
        ("meshuggah_obzen_lock", 1.43, 0.08),
        ("tool_aenima", 0.60, 0.96),
        ("periphery_marigold_odd", 0.80, 0.58),
        ("djent_clock", 1.25, 0.24),
        ("math_rational", 0.72, 0.72),
        ("cascade_poly_odd", 0.82, 0.55),
        ("open_hat_china", 1.08, 0.38),
        ("blast_ghost_poly", 1.21, 0.22),
        ("double_bass_nyquist", 1.41, 0.09),
        ("ride_poly_odd", 0.74, 0.66),
        ("vildhjarta_thall", 1.30, 0.16),
        ("hlb_poly", 1.24, 0.23),
        ("monuments_odd", 1.16, 0.30),
        ("after_the_burial_poly", 1.32, 0.14),
        ("car_bomb_clock", 1.47, 0.07),
        ("dillinger_poly_odd", 1.26, 0.18),
        ("polyphia_prog", 0.64, 0.76),
        ("tesseract_alters", 0.76, 0.60),
        ("animals_weightless", 1.14, 0.34),
        ("meshuggah_immutable", 1.50, 0.05),
        ("btbam_odd", 1.20, 0.26),
        ("protest_the_hero", 0.82, 0.50),
        ("the_contortionist", 0.74, 0.56),
        ("veil_of_maya", 1.26, 0.20),
        ("chimp_spanner", 0.90, 0.42),
        ("cloudkicker_poly", 1.12, 0.34),
        ("scale_the_summit", 0.66, 0.66),
        ("between_the_buried", 1.34, 0.15),
        ("the_faceless", 1.22, 0.22),
        ("born_of_osiris", 1.16, 0.28),
        ("periphery_reptile_odd", 0.86, 0.54),
        ("animals_weightless_poly", 1.06, 0.36),
        ("meshuggah_catch33_lock", 1.44, 0.08),
        ("tool_lateralus_odd", 0.62, 0.94),
        ("gojira_odd", 1.24, 0.18),
        ("meshuggah_immutable_poly", 1.52, 0.04),
        ("tool_lateralus_ghost", 0.54, 0.99),
        ("periphery_marigold_fill", 0.88, 0.50),
        ("animals_cascade", 1.10, 0.38),
        ("btbam_colors", 1.18, 0.28),
        ("protest_fortress", 0.78, 0.54),
        ("contortionist_language", 0.72, 0.60),
        ("veil_the_common", 1.30, 0.16),
        ("chimp_all_roads", 0.92, 0.40),
        ("cloudkicker_let_yourself", 1.06, 0.40),
        ("scale_summit_prog", 0.64, 0.70),
        ("faceless_planetary", 1.26, 0.20),
        ("osiris_the_discovery", 1.20, 0.26),
        ("vildhjarta_masstaden", 1.34, 0.12),
        ("monuments_gnosis", 1.14, 0.33),
        ("hlb_the_great", 1.28, 0.14),
        ("meshuggah_nyquist_extreme", 1.46, 0.06),
        ("tool_fear_ghost", 0.56, 0.98),
        ("periphery_extreme_fill", 0.92, 0.46),
        ("djent_rational", 1.30, 0.18),
        ("blast_immutable", 1.36, 0.12),
        ("double_bass_extreme", 1.48, 0.05),
        ("math_extreme_odd", 0.70, 0.74),
        ("cascade_nyquist", 0.86, 0.50),
        ("open_hat_extreme", 1.14, 0.30),
        ("ride_poly_extreme", 0.76, 0.62),
        ("meshuggah_immutable_extreme", 1.54, 0.04),
        ("tool_schism_extreme_ghost", 0.52, 1.05),
        ("periphery_thall_lock", 0.90, 0.48),
        ("djent_clockworks_poly", 1.38, 0.14),
        ("cascade_extreme_poly", 0.88, 0.55),
        ("open_hat_thall", 1.18, 0.28),
        ("ride_extreme_poly", 0.74, 0.64),
        ("vildhjarta_masstaden_extreme", 1.40, 0.10),
        ("meshuggah_clockworks_extreme", 1.56, 0.03),
        ("tool_fear_extreme_ghost", 0.50, 1.08),
        ("periphery_thall_extreme", 0.94, 0.42),
        ("djent_nyquist_lock", 1.42, 0.12),
        ("cascade_immutable_poly", 0.92, 0.48),
        ("meshuggah_clockworks_extreme", 1.58, 0.02),
        ("tool_fear_extreme_ghost", 0.48, 1.10),
        ("meshuggah_catch33_extreme", 1.60, 0.03),
        ("tool_lateralus_extreme_ghost", 0.46, 1.12),
        ("periphery_thall_nyquist", 0.96, 0.40),
        ("car_bomb_extreme", 1.52, 0.06),
        ("djent_thall_lock", 1.44, 0.10),
        ("meshuggah_polymetric_extreme", 1.50, 0.05),
        ("tool_ghost_extreme_poly", 0.50, 1.05),
        ("periphery_thall_poly", 0.88, 0.46),
        ("car_bomb_nyquist", 1.48, 0.07),
        ("meshuggah_clockworks_4over3", 1.55, 0.04),
        ("cascade_thall", 0.90, 0.52),
        ("open_hat_poly_extreme", 1.20, 0.26),
    ]

    # Distinct take personalities: force maximally contrasting themes for the five variations
    distinct_indices = [0, 1, 3, 4, 6, 11, 40, 68, 72, 85]  # chug-lock, ghost-cascade, double-blast, math-fill, blast-to-groove, plus more extreme for diversity
    for i in range(n):
        theme_idx = distinct_indices[i % len(distinct_indices)] + (i // len(distinct_indices)) * 19
        theme_style, base_dens, base_ghost = themes[theme_idx % len(themes)]
        dens = base_dens * rng_base.uniform(0.28, 2.35)  # wider range (0.28-2.35) for stronger take contrast
        ghost = base_ghost * rng_base.uniform(0.18, 1.85)
        # Stronger theme preference for take identity, limited cycling
        style = theme_style if rng_base.random() < 0.94 else rng_base.choice(style_pool)
        take_rng = random.Random(rng_base.randint(0, 10**9) + i * 997 + int(bpm) * 13 + theme_idx * 17)

        all_events = []
        for b in range(bars):
            # Positive density envelope with phrase-aware variation
            phase = b * 0.55 + i * 1.8
            dens_mod = 0.42 + 1.12 * (math.sin(phase) + 1.0) / 2.0  # 0.42 to 1.54
            # Occasional controlled drops/peaks for musical arc
            if take_rng.random() < 0.12:
                dens_mod *= 0.62
            elif take_rng.random() < 0.08:
                dens_mod *= 1.25
            bar_dens = max(0.20, min(2.4, dens * dens_mod))
            bar_ghost = max(0.03, min(1.6, ghost * (0.25 + 1.35 * take_rng.random())))
            # Moderate style cycling while preserving theme personality
            bar_style = style if take_rng.random() < 0.48 else take_rng.choice(style_pool)
            # Phrase-aware fills (more frequent at phrase ends)
            if b % 4 == 3 or take_rng.random() < 0.22:
                bar_style = bar_style + "_fill" if "fill" not in bar_style else bar_style
            # Occasional polymetric overlay for diversity
            if take_rng.random() < 0.14 and "poly" not in bar_style and "tool" not in bar_style:
                bar_style += "_poly"
            bar_events = _make_pattern(bar_style, groups, bar_dur, num, den, take_rng, bar_dens, bar_ghost)
            for e in bar_events:
                e["time"] += b * bar_dur
            all_events.extend(bar_events)

        all_events.sort(key=lambda e: e["time"])
        takes.append(all_events)

    return takes


__all__ = ["generate_variations"]
