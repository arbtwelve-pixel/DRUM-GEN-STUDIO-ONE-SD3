"""Pattern synthesis for prog/metal drums with high variation diversity.

Generates authentic-feeling MIDI events for Superior Drummer 3 from meter/groupings.
Supports odd meters via correct bar length + eighth/sixteenth groupings, multiple
kick/snare/hat styles, ghosts, flams, fills, blasts, double-bass, humanization,
and five distinct takes.

Bar duration is always computed from numerator/denominator so /16 meters are correct.
Positions are generated relative to the bar using the supplied groupings.
"""
from __future__ import annotations
from typing import Dict, List, Optional
import random
import numpy as np


# SD3 / GM drum map (channel 10)
KICK = 36
KICK_ALT = 35
SNARE = 38
SNARE_RIM = 40
SNARE_SIDE = 37
HAT_CLOSED = 42
HAT_PEDAL = 44
HAT_OPEN = 46
RIDE = 51
RIDE_BELL = 53
CRASH = 49
CRASH_ALT = 57
CHINA = 52
SPLASH = 55
TOM_HI = 48
TOM_MID = 47
TOM_LOW = 45
TOM_FLOOR = 43
TOM_FLOOR2 = 41


def _bar_duration(bpm: float, numerator: int, denominator: int) -> float:
    """Correct bar length in seconds. BPM is quarter-note tempo."""
    quarters_per_bar = (numerator / float(denominator)) * 4.0
    return quarters_per_bar * (60.0 / bpm)


def _humanize(t: float, amount: float = 0.006) -> float:
    return t + random.uniform(-amount, amount)


def _vel(base: int, accent: bool = False, ghost: bool = False) -> int:
    v = base
    if accent:
        v = min(127, base + random.randint(12, 22))
    if ghost:
        v = random.randint(28, 58)
    v += random.randint(-4, 4)
    return max(1, min(127, v))


def _add_event(events: List[Dict], t: float, note: int, vel: int, dur: float = 0.025):
    # Slightly tighter humanization on hats
    h_amt = 0.0020 if note in (42, 44, 46) else 0.0055
    events.append({
        "time": max(0.0, _humanize(t, h_amt)),
        "note": note,
        "velocity": vel,
        "duration": dur,
    })


def _generate_kick_pattern(groupings: List[int], style: str, bar_units: int) -> List[int]:
    """Return unit positions (0-based, matching groupings sum) for kicks in one bar."""
    positions = []
    pos = 0
    for g in groupings:
        if style == "group":
            positions.append(pos)
        elif style == "gallop":
            positions.extend([pos, pos + 1] if g >= 2 else [pos])
        elif style == "straight":
            if pos % 2 == 0:
                positions.append(pos)
        elif style == "sparse":
            if random.random() < 0.38:
                positions.append(pos)
        elif style == "syncopated":
            positions.append(pos)
            if g >= 3 and random.random() < 0.60:
                positions.append(pos + g - 1)
        elif style == "djent":
            positions.extend([pos, pos + g // 2] if g >= 2 else [pos])
        elif style == "double_group":
            positions.append(pos)
            if g >= 2:
                positions.append(pos + 1)
        elif style == "chug":
            for i in range(g):
                if i % 2 == 0 or random.random() < 0.30:
                    positions.append(pos + i)
        elif style == "prog_accent":
            positions.append(pos)
            if g >= 4 and random.random() < 0.45:
                positions.append(pos + 2)
        elif style == "odd_group":
            positions.append(pos)
            if g % 2 == 1 and g >= 3:
                positions.append(pos + g // 2)
        elif style == "blast_kick":
            for i in range(0, g, 1):
                if random.random() < 0.65:
                    positions.append(pos + i)
        elif style == "polyrhythm":
            positions.append(pos)
            if g >= 3:
                positions.append(pos + max(1, g * 2 // 3))
        elif style == "chug_gallop":
            positions.extend([pos, pos + 1] if g >= 2 else [pos])
            if g >= 4 and random.random() < 0.35:
                positions.append(pos + 2)
        elif style == "half_time":
            if pos == 0 or (len(groupings) > 2 and pos == sum(groupings[:2])):
                positions.append(pos)
        elif style == "triplet_gallop":
            positions.append(pos)
            if g >= 3:
                positions.append(pos + 1)
                positions.append(pos + 2)
        elif style == "prog_chug":
            positions.append(pos)
            for i in range(1, g, 2):
                if random.random() < 0.40:
                    positions.append(pos + i)
        elif style == "odd_poly":
            positions.append(pos)
            if g >= 3:
                positions.append(pos + 1)
                if random.random() < 0.5:
                    positions.append(pos + g - 1)
        elif style == "group_gallop":
            positions.append(pos)
            if g >= 2:
                positions.append(pos + 1)
            if g >= 4 and random.random() < 0.4:
                positions.append(pos + 2)
        elif style == "djent_odd":
            positions.append(pos)
            if g >= 3:
                positions.append(pos + g // 2)
                if random.random() < 0.55:
                    positions.append(pos + g - 1)
        elif style == "poly_group":
            positions.append(pos)
            if g >= 2 and random.random() < 0.7:
                positions.append(pos + max(1, g * 2 // 3))
        elif style == "accent_sparse":
            if pos == 0 or random.random() < 0.25:
                positions.append(pos)
        elif style == "odd_chug":
            positions.append(pos)
            for i in range(1, g, 1):
                if (i % 2 == 0 or (g % 2 and i == g // 2)) and random.random() < 0.5:
                    positions.append(pos + i)
        elif style == "double_poly":
            positions.append(pos)
            if g >= 2:
                positions.append(pos + 1)
            if g >= 4:
                positions.append(pos + g // 2)
        elif style == "half_gallop":
            if pos == 0 or random.random() < 0.3:
                positions.append(pos)
                if g >= 2:
                    positions.append(pos + 1)
        elif style == "meshuggah":
            # Dense, off-kilter 16th-style chugs common in Meshuggah-inspired prog
            for i in range(g):
                if i % 3 != 1 or random.random() < 0.55:
                    positions.append(pos + i)
        elif style == "ghost_gallop":
            positions.append(pos)
            if g >= 2:
                positions.append(pos + 1)
            if random.random() < 0.4:
                positions.append(pos + max(0, g - 1))
        elif style == "poly_blast":
            for i in range(0, g, 1):
                if random.random() < 0.72:
                    positions.append(pos + i)
        elif style == "tool_odd":
            positions.append(pos)
            if g >= 3 and random.random() < 0.65:
                positions.append(pos + g // 2)
            if g >= 5:
                positions.append(pos + 1)
        elif style == "blast_gallop":
            positions.extend([pos, pos + 1] if g >= 2 else [pos])
            if random.random() < 0.45:
                positions.append(pos + max(0, g - 1))
        elif style == "meshuggah_poly":
            for i in range(g):
                if (i % 4 != 2 or random.random() < 0.6):
                    positions.append(pos + i)
        elif style == "odd_poly":
            positions.append(pos)
            if g >= 3:
                positions.append(pos + 1)
                if random.random() < 0.55:
                    positions.append(pos + g - 1)

        elif style == "linear_kick":
            if random.random() < 0.45:
                positions.append(pos + g // 3)
        elif style == "sparse_double":
            if random.random() < 0.35:
                positions.append(pos)
                if g >= 2 and random.random() < 0.5:
                    positions.append(pos + 1)
        elif style == "china_kick":
            positions.append(pos)
            if random.random() < 0.4:
                positions.append(pos + max(0, g - 1))
        elif style == "odd_mesh":
            for i in range(g):
                if i % 3 != 0 or random.random() < 0.7:
                    positions.append(pos + i)
        else:
            positions.append(pos)
        pos += g
    return sorted(set(max(0, min(bar_units - 1, p)) for p in positions))


def _generate_snare_pattern(groupings: List[int], style: str, bar_units: int) -> List[int]:
    positions = []
    pos = 0
    for idx, g in enumerate(groupings):
        if style == "backbeat":
            if idx % 2 == 1:
                positions.append(pos)
        elif style == "syncopated":
            if random.random() < 0.55:
                positions.append(pos + g // 2)
        elif style == "prog_odd":
            if idx == 0 or idx == len(groupings) - 1:
                positions.append(pos)
            elif random.random() < 0.38:
                positions.append(pos + 1)
        elif style == "rim":
            if idx % 2 == 1:
                positions.append(pos)
        elif style == "sparse":
            if random.random() < 0.28:
                positions.append(pos)
        elif style == "ghost_sync":
            if idx % 2 == 1:
                positions.append(pos)
            if random.random() < 0.45:
                positions.append(pos + max(0, g // 2))
        elif style == "offbeat":
            if g >= 2:
                positions.append(pos + 1)
        elif style == "odd_backbeat":
            if idx % 3 == 1 or idx % 3 == 2:
                positions.append(pos)
        elif style == "flam_backbeat":
            if idx % 2 == 1:
                positions.append(pos)
        elif style == "linear":
            if random.random() < 0.5:
                positions.append(pos + g // 3)
        elif style == "prog_rim":
            if idx % 2 == 1 or random.random() < 0.3:
                positions.append(pos)
        elif style == "odd_sync":
            if g >= 3 and random.random() < 0.6:
                positions.append(pos + g // 2)
        elif style == "rim_ghost":
            if idx % 2 == 1:
                positions.append(pos)
            if random.random() < 0.4:
                positions.append(pos + max(0, g // 2))
        elif style == "ghost_only":
            if random.random() < 0.35:
                positions.append(pos + g // 2)
        elif style == "double_snare":
            if idx % 2 == 1:
                positions.append(pos)
                if g >= 2:
                    positions.append(pos + 1)
        elif style == "off_prog":
            if g >= 2 and random.random() < 0.55:
                positions.append(pos + 1)
        elif style == "sparse_rim":
            if random.random() < 0.3:
                positions.append(pos)
        elif style == "accent_off":
            if idx % 3 == 1:
                positions.append(pos)
        elif style == "poly_snare":
            if g >= 3 and random.random() < 0.5:
                positions.append(pos + g // 2)
                positions.append(pos + g - 1)
        elif style == "tool_rim":
            if idx % 2 == 1 or random.random() < 0.35:
                positions.append(pos)
            if g >= 3 and random.random() < 0.4:
                positions.append(pos + g // 2)
        elif style == "blast_snare":
            if random.random() < 0.6:
                positions.append(pos)
                if g >= 2:
                    positions.append(pos + 1)
        elif style == "tom_snare":
            if random.random() < 0.4:
                positions.append(pos + g // 2)
        elif style == "china_snare":
            if idx % 2 == 1 or random.random() < 0.25:
                positions.append(pos)
        else:
            if idx % 2 == 1:
                positions.append(pos)
        pos += g
    return sorted(set(max(0, min(bar_units - 1, p)) for p in positions))


def _generate_hat_positions(bar_units: int, style: str, density: float) -> List[int]:
    positions = []
    step = 1 if density > 0.60 else (2 if density > 0.32 else 3)
    for i in range(0, bar_units, step):
        if style in ("ride", "bell", "china", "open", "half_open", "ride_china", "crash_accent") or random.random() < density:
            positions.append(i)
    return positions


def _add_fill(events: List[Dict], start_t: float, unit_dur: float, style: str, bpm: float):
    """Append a short fill at the end of a phrase."""
    toms = [TOM_HI, TOM_MID, TOM_LOW, TOM_FLOOR]
    if style == "tom_roll":
        for i in range(6):
            _add_event(events, start_t + i * unit_dur * 0.40, random.choice(toms), _vel(104, accent=True), 0.045)
    elif style == "snare_flam":
        for i in range(4):
            _add_event(events, start_t + i * unit_dur * 0.50, SNARE, _vel(114), 0.026)
            _add_event(events, start_t + i * unit_dur * 0.50 + 0.010, SNARE_RIM, _vel(65, ghost=True), 0.016)
    elif style == "kick_snare":
        _add_event(events, start_t, KICK, _vel(120), 0.026)
        _add_event(events, start_t + unit_dur * 0.45, SNARE, _vel(124, accent=True), 0.026)
        _add_event(events, start_t + unit_dur * 0.9, KICK, _vel(105), 0.026)
    elif style == "china_crash":
        _add_event(events, start_t, CHINA, _vel(114, accent=True), 0.40)
        _add_event(events, start_t + unit_dur * 0.45, CRASH, _vel(110), 0.35)
    elif style == "linear":
        notes = [KICK, SNARE, TOM_MID, HAT_OPEN, TOM_LOW]
        for i, n in enumerate(notes):
            _add_event(events, start_t + i * unit_dur * 0.38, n, _vel(104), 0.026)
    elif style == "blast_fill":
        for i in range(8):
            _add_event(events, start_t + i * (unit_dur * 0.20), KICK if i % 2 == 0 else SNARE, _vel(110), 0.016)
    elif style == "tom_flam":
        for i in range(5):
            t = start_t + i * unit_dur * 0.45
            _add_event(events, t, random.choice(toms), _vel(102), 0.038)
            _add_event(events, t + 0.009, random.choice(toms), _vel(68, ghost=True), 0.018)
    elif style == "snare_roll":
        for i in range(10):
            _add_event(events, start_t + i * unit_dur * 0.22, SNARE, _vel(92 + i * 3), 0.018)
    elif style == "odd_group_fill":
        notes = [TOM_HI, TOM_MID, SNARE, TOM_LOW, KICK]
        for i, n in enumerate(notes):
            _add_event(events, start_t + i * unit_dur * 0.42, n, _vel(107), 0.032)
    elif style == "poly_fill":
        for i in range(6):
            _add_event(events, start_t + i * unit_dur * 0.35, KICK if i % 2 == 0 else random.choice(toms), _vel(102), 0.028)
    elif style == "china_tom":
        _add_event(events, start_t, CHINA, _vel(112), 0.32)
        for i in range(4):
            _add_event(events, start_t + (i + 1) * unit_dur * 0.35, random.choice(toms), _vel(100), 0.038)
    elif style == "rim_roll":
        for i in range(7):
            _add_event(events, start_t + i * unit_dur * 0.28, SNARE_RIM, _vel(98 + i * 2), 0.020)
    elif style == "kick_flam":
        for i in range(3):
            t = start_t + i * unit_dur * 0.55
            _add_event(events, t, KICK, _vel(115), 0.024)
            _add_event(events, t + 0.011, KICK_ALT, _vel(70, ghost=True), 0.016)
    elif style == "tom_china_roll":
        _add_event(events, start_t, CHINA, _vel(108), 0.30)
        for i in range(5):
            _add_event(events, start_t + (i + 0.5) * unit_dur * 0.32, random.choice(toms), _vel(96), 0.035)
    elif style == "flam_toms":
        for i in range(5):
            t = start_t + i * unit_dur * 0.42
            tom = random.choice(toms)
            _add_event(events, t, tom, _vel(105), 0.036)
            _add_event(events, t + 0.008, tom, _vel(62, ghost=True), 0.015)
    elif style == "snare_tom":
        for i in range(6):
            n = SNARE if i % 2 == 0 else random.choice(toms)
            _add_event(events, start_t + i * unit_dur * 0.36, n, _vel(100), 0.030)
    elif style == "double_stop":
        _add_event(events, start_t, KICK, _vel(118), 0.024)
        _add_event(events, start_t + 0.012, SNARE, _vel(110), 0.024)
        _add_event(events, start_t + unit_dur * 0.5, TOM_FLOOR, _vel(105), 0.040)
    elif style == "kick_tom":
        for i in range(5):
            n = KICK if i % 2 == 0 else random.choice(toms)
            _add_event(events, start_t + i * unit_dur * 0.38, n, _vel(108), 0.028)
    elif style == "odd_tom_roll":
        for i in range(7):
            _add_event(events, start_t + i * unit_dur * 0.30, random.choice(toms), _vel(98 + i * 2), 0.032)
    elif style == "poly_snare":
        for i in range(6):
            _add_event(events, start_t + i * unit_dur * 0.33, SNARE if i % 2 else KICK, _vel(102), 0.026)
    elif style == "kick_china":
        _add_event(events, start_t, CHINA, _vel(115), 0.35)
        _add_event(events, start_t + unit_dur * 0.4, KICK, _vel(112), 0.022)
        _add_event(events, start_t + unit_dur * 0.8, SNARE, _vel(108), 0.024)
    elif style == "flam_kick":
        for i in range(4):
            t = start_t + i * unit_dur * 0.48
            _add_event(events, t, KICK, _vel(114), 0.022)
            _add_event(events, t + 0.010, KICK_ALT, _vel(68, ghost=True), 0.014)
    elif style == "sparse_tom":
        for i in range(3):
            _add_event(events, start_t + i * unit_dur * 0.6, random.choice(toms), _vel(95), 0.040)
    elif style == "double_kick_fill":
        for i in range(6):
            _add_event(events, start_t + i * unit_dur * 0.28, KICK if i % 2 == 0 else KICK_ALT, _vel(110), 0.018)
    elif style == "prog_odd_fill":
        notes = [TOM_HI, SNARE, TOM_MID, KICK, TOM_LOW, SNARE_RIM]
        for i, n in enumerate(notes):
            _add_event(events, start_t + i * unit_dur * 0.36, n, _vel(106), 0.030)
    elif style == "tom_snare_flam":
        for i in range(4):
            t = start_t + i * unit_dur * 0.45
            _add_event(events, t, random.choice(toms), _vel(100), 0.034)
            _add_event(events, t + 0.009, SNARE, _vel(70, ghost=True), 0.016)
    elif style == "linear_kick":
        notes = [KICK, SNARE, HAT_OPEN, TOM_MID, KICK]
        for i, n in enumerate(notes):
            _add_event(events, start_t + i * unit_dur * 0.40, n, _vel(104), 0.026)
    elif style == "china_tom_roll":
        _add_event(events, start_t, CHINA, _vel(112), 0.28)
        for i in range(5):
            _add_event(events, start_t + (i + 0.6) * unit_dur * 0.30, random.choice(toms), _vel(98), 0.032)
    elif style == "blast_tom":
        for i in range(8):
            n = TOM_MID if i % 3 == 0 else (KICK if i % 2 == 0 else SNARE)
            _add_event(events, start_t + i * unit_dur * 0.18, n, _vel(108), 0.014)
    elif style == "rim_flam_roll":
        for i in range(7):
            t = start_t + i * unit_dur * 0.26
            _add_event(events, t, SNARE_RIM, _vel(96 + i), 0.018)
            if i % 2:
                _add_event(events, t + 0.007, SNARE, _vel(55, ghost=True), 0.012)
    elif style == "open_hat_fill":
        for i in range(5):
            _add_event(events, start_t + i * unit_dur * 0.40, HAT_OPEN, _vel(90 + i * 3), 0.050)
    elif style == "polyrhythm_fill":
        for i in range(7):
            n = KICK if i % 3 == 0 else (SNARE if i % 2 else random.choice(toms))
            _add_event(events, start_t + i * unit_dur * 0.32, n, _vel(102), 0.026)
    else:
        for i in range(4):
            _add_event(events, start_t + i * unit_dur * 0.45, random.choice(toms), _vel(98), 0.038)


def generate_variations(
    meter: Dict,
    bpm: float,
    n: int = 5,
    bars: int = 8,
    seed: Optional[int] = None,
) -> List[List[Dict]]:
    """Generate n distinct drum takes as lists of MIDI events.

    Each event: {"time": sec, "note": int, "velocity": int, "duration": sec}
    """
    if seed is not None:
        random.seed(seed)
        np.random.seed(seed)

    groupings = meter.get("groupings") or [2, 2, 3]
    num = meter.get("numerator", 7)
    den = meter.get("denominator", 8)
    bar_units = sum(groupings)
    bar_dur = _bar_duration(bpm, num, den)
    unit_dur = bar_dur / max(1, bar_units)

    # Expanded variation presets for diversity
    kick_styles = [
        "group", "gallop", "straight", "syncopated", "djent", "double_group",
        "chug", "sparse", "prog_accent", "odd_group", "blast_kick", "polyrhythm",
        "chug_gallop", "half_time", "triplet_gallop", "prog_chug", "odd_poly",
        "group_gallop", "djent_odd", "poly_group", "accent_sparse", "odd_chug",
        "double_poly", "half_gallop", "linear_kick", "china_kick", "sparse_double",
        "meshuggah", "ghost_gallop", "poly_blast", "tool_odd", "blast_gallop",
        "meshuggah_poly", "odd_poly", "china_kick", "odd_mesh",
    ]
    snare_styles = [
        "backbeat", "syncopated", "prog_odd", "rim", "sparse", "ghost_sync",
        "offbeat", "odd_backbeat", "flam_backbeat", "linear", "prog_rim", "odd_sync",
        "rim_ghost", "ghost_only", "double_snare", "off_prog", "sparse_rim",
        "accent_off", "poly_snare", "tom_snare", "china_snare", "tool_rim", "blast_snare",
    ]
    hat_styles = [
        "closed", "ride", "china", "open", "sparse", "bell", "half_open",
        "pedal_only", "ride_bell_mix", "open_sparse", "quarter_ride",
        "ride_china", "crash_accent", "open_pedal", "china_ride_bell",
        "ride_bell_sparse", "open_china", "pedal_ride", "splash_mix",
        "half_time_ride", "washes", "linear_hat", "sparse_china", "bell_crash",
    ]
    fill_styles = [
        "tom_roll", "snare_flam", "kick_snare", "china_crash", "linear",
        "blast_fill", "tom_flam", "snare_roll", "odd_group_fill", "poly_fill",
        "china_tom", "rim_roll", "kick_flam", "tom_china_roll",
        "flam_toms", "snare_tom", "double_stop", "kick_tom", "odd_tom_roll",
        "poly_snare", "kick_china", "flam_kick", "sparse_tom", "double_kick_fill",
        "prog_odd_fill", "tom_snare_flam", "linear_kick", "china_tom_roll",
        "blast_tom", "rim_flam_roll", "open_hat_fill", "polyrhythm_fill",
    ]
    densities = [0.32, 0.45, 0.58, 0.52, 0.72, 0.40, 0.65, 0.48, 0.78, 0.38]
    blast_modes = [False, False, True, False, True, False, True, False]

    takes: List[List[Dict]] = []
    themes = [
        {"kick": "group", "snare": "backbeat", "hat": "closed", "blast": False, "double": 0.18, "name": "groove"},
        {"kick": "gallop", "snare": "syncopated", "hat": "ride", "blast": False, "double": 0.32, "name": "gallop"},
        {"kick": "blast_kick", "snare": "prog_odd", "hat": "sparse", "blast": True, "double": 0.48, "name": "blast"},
        {"kick": "half_time", "snare": "sparse", "hat": "china", "blast": False, "double": 0.12, "name": "half"},
        {"kick": "polyrhythm", "snare": "odd_backbeat", "hat": "bell", "blast": False, "double": 0.38, "name": "poly"},
        {"kick": "meshuggah", "snare": "rim_ghost", "hat": "ride_bell_mix", "blast": True, "double": 0.55, "name": "meshuggah"},
        {"kick": "djent_odd", "snare": "ghost_sync", "hat": "open", "blast": False, "double": 0.42, "name": "djent"},
        {"kick": "ghost_gallop", "snare": "flam_backbeat", "hat": "half_open", "blast": False, "double": 0.28, "name": "ghost"},
        {"kick": "poly_blast", "snare": "poly_snare", "hat": "sparse_china", "blast": True, "double": 0.50, "name": "polyblast"},
        {"kick": "prog_chug", "snare": "odd_sync", "hat": "washes", "blast": False, "double": 0.22, "name": "chug"},
        {"kick": "meshuggah_poly", "snare": "tool_rim", "hat": "bell_crash", "blast": True, "double": 0.58, "name": "meshuggah_poly"},
        {"kick": "tool_odd", "snare": "prog_rim", "hat": "ride_bell_sparse", "blast": False, "double": 0.25, "name": "tool"},
        {"kick": "blast_gallop", "snare": "blast_snare", "hat": "open_sparse", "blast": True, "double": 0.52, "name": "blast_gallop"},
        {"kick": "odd_poly", "snare": "accent_off", "hat": "quarter_ride", "blast": False, "double": 0.35, "name": "odd_poly"},
        {"kick": "poly_group", "snare": "odd_sync", "hat": "ride_china", "blast": False, "double": 0.40, "name": "poly_chug"},
        {"kick": "tool_odd", "snare": "tool_rim", "hat": "bell", "blast": False, "double": 0.30, "name": "tool_poly"},
        {"kick": "blast_kick", "snare": "blast_snare", "hat": "sparse", "blast": True, "double": 0.60, "name": "blast_odd"},
        {"kick": "meshuggah", "snare": "ghost_only", "hat": "half_open", "blast": True, "double": 0.48, "name": "meshuggah_ghost"},
        {"kick": "odd_mesh", "snare": "poly_snare", "hat": "sparse_china", "blast": True, "double": 0.55, "name": "odd_mesh"},
        {"kick": "china_kick", "snare": "china_snare", "hat": "china", "blast": False, "double": 0.20, "name": "china_groove"},
        {"kick": "group_gallop", "snare": "flam_backbeat", "hat": "ride_bell_mix", "blast": False, "double": 0.35, "name": "gallop_flam"},
    ]
    for take_idx in range(n):
        events: List[Dict] = []
        # Themed base + controlled random variation for diversity (less override so themes stay distinct)
        theme = themes[take_idx % len(themes)]
        kick_style = theme["kick"] if random.random() < 0.92 else random.choice(kick_styles)
        snare_style = theme["snare"] if random.random() < 0.89 else random.choice(snare_styles)
        hat_style = theme["hat"] if random.random() < 0.85 else random.choice(hat_styles)
        density = random.choice(densities)
        use_blast = theme["blast"] or random.random() < 0.22
        use_double = random.random() < theme["double"]
        fill_style = random.choice(fill_styles)
        swing = random.uniform(0.0, 0.016) if random.random() < 0.28 else 0.0
        ghost_prob = random.uniform(0.22, 0.58)

        for bar in range(bars):
            bar_start = bar * bar_dur
            kick_pos = _generate_kick_pattern(groupings, kick_style, bar_units)
            snare_pos = _generate_snare_pattern(groupings, snare_style, bar_units)
            hat_pos = _generate_hat_positions(bar_units, hat_style, density)

            # Kicks
            for p in kick_pos:
                t = bar_start + p * unit_dur
                note = KICK_ALT if use_double and random.random() < 0.40 else KICK
                accent = (p == 0)
                _add_event(events, t, note, _vel(116 if accent else 98, accent=accent), 0.022)
                if use_double and random.random() < 0.50 and p + 1 < bar_units:
                    _add_event(events, t + unit_dur * 0.48, KICK, _vel(86), 0.016)

            # Snares
            for p in snare_pos:
                t = bar_start + p * unit_dur + (swing if p % 2 else 0)
                note = SNARE_RIM if snare_style in ("rim", "flam_backbeat", "prog_rim") and random.random() < 0.50 else SNARE
                _add_event(events, t, note, _vel(112, accent=True), 0.026)
                # Occasional ghost or flam
                if random.random() < ghost_prob:
                    _add_event(events, t - unit_dur * 0.20, SNARE, _vel(46, ghost=True), 0.016)
                if snare_style == "flam_backbeat" and random.random() < 0.55:
                    _add_event(events, t + 0.011, SNARE_RIM, _vel(70, ghost=True), 0.014)

            # Hats / rides
            for p in hat_pos:
                t = bar_start + p * unit_dur
                if hat_style == "ride":
                    note = RIDE_BELL if p % 4 == 0 else RIDE
                elif hat_style == "china":
                    note = CHINA if p % 4 == 0 else HAT_CLOSED
                elif hat_style == "open":
                    note = HAT_OPEN if random.random() < 0.28 else HAT_CLOSED
                elif hat_style == "bell":
                    note = RIDE_BELL
                elif hat_style == "pedal_only":
                    note = HAT_PEDAL
                elif hat_style == "half_open":
                    note = HAT_OPEN if random.random() < 0.40 else HAT_CLOSED
                elif hat_style == "ride_bell_mix":
                    note = RIDE_BELL if p % 3 == 0 else RIDE
                elif hat_style == "open_sparse":
                    note = HAT_OPEN if random.random() < 0.35 else HAT_CLOSED
                elif hat_style == "quarter_ride":
                    note = RIDE if p % 2 == 0 else HAT_CLOSED
                elif hat_style == "ride_china":
                    note = CHINA if p % 5 == 0 else RIDE
                elif hat_style == "crash_accent":
                    note = CRASH if p % 4 == 0 else HAT_CLOSED
                elif hat_style == "open_pedal":
                    note = HAT_OPEN if random.random() < 0.3 else HAT_PEDAL
                elif hat_style == "china_ride_bell":
                    note = RIDE_BELL if p % 3 == 0 else (CHINA if p % 4 == 0 else RIDE)
                elif hat_style == "ride_bell_sparse":
                    note = RIDE_BELL if p % 4 == 0 else (RIDE if random.random() < 0.4 else HAT_CLOSED)
                elif hat_style == "open_china":
                    note = CHINA if p % 4 == 0 else HAT_OPEN
                elif hat_style == "pedal_ride":
                    note = RIDE if p % 2 == 0 else HAT_PEDAL
                elif hat_style == "splash_mix":
                    note = SPLASH if p % 5 == 0 else HAT_CLOSED
                elif hat_style == "half_time_ride":
                    note = RIDE if p % 2 == 0 else HAT_CLOSED
                elif hat_style == "washes":
                    note = HAT_OPEN if random.random() < 0.45 else CRASH
                elif hat_style == "linear_hat":
                    note = HAT_CLOSED if p % 2 else HAT_PEDAL
                elif hat_style == "sparse_china":
                    note = CHINA if p % 6 == 0 else HAT_CLOSED
                elif hat_style == "bell_crash":
                    note = CRASH if p % 4 == 0 else RIDE_BELL
                else:
                    note = HAT_CLOSED
                vel = _vel(74 if p % 2 else 96, accent=(p == 0))
                dur = 0.010 if note in (42, 44, 46) else (0.20 if note in (51, 53) else 0.14)
                _add_event(events, t, note, vel, dur)

            # Occasional crash on downbeat of odd bars
            if bar % 4 == 0 and random.random() < 0.70:
                crash_note = CRASH if take_idx % 2 == 0 else CHINA
                _add_event(events, bar_start, crash_note, _vel(118, accent=True), 0.45)

            # Occasional mid-phrase fill on even bars for variation diversity
            if bar > 0 and bar % 4 == 3 and random.random() < 0.35 and bars > 4:
                mid_fill_start = bar_start + max(0, bar_units - 5) * unit_dur
                if mid_fill_start < (bar + 1) * bar_dur - 0.15:
                    _add_fill(events, mid_fill_start, unit_dur, random.choice(fill_styles[:8]), bpm)

            # Blast variant on some takes (short bursts)
            if use_blast and bar % 2 == 1 and random.random() < 0.55:
                blast_start = bar_start + max(0, bar_units - 6) * unit_dur
                for i in range(9):
                    nt = KICK if i % 2 == 0 else SNARE
                    _add_event(events, blast_start + i * (unit_dur * 0.18), nt, _vel(106), 0.012)

        # Fill near the end (last bar), clamped
        if bars >= 2:
            fill_start = (bars - 1) * bar_dur + max(0, bar_units - 6) * unit_dur
            if fill_start < bars * bar_dur - 0.1:
                _add_fill(events, fill_start, unit_dur, fill_style, bpm)

        # Sort
        events.sort(key=lambda e: e["time"])
        takes.append(events)

    return takes
