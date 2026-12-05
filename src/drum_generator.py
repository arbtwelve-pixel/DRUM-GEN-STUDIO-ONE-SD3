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


def _humanize(t: float, amount: float = 0.007) -> float:
    return t + random.uniform(-amount, amount)


def _vel(base: int, accent: bool = False, ghost: bool = False) -> int:
    v = base
    if accent:
        v = min(127, base + random.randint(10, 20))
    if ghost:
        v = random.randint(32, 62)
    v += random.randint(-5, 5)
    return max(1, min(127, v))


def _add_event(events: List[Dict], t: float, note: int, vel: int, dur: float = 0.028):
    # Slightly tighter humanization on hats
    h_amt = 0.0025 if note in (42, 44, 46) else 0.0065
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
            if random.random() < 0.42:
                positions.append(pos)
        elif style == "syncopated":
            positions.append(pos)
            if g >= 3 and random.random() < 0.65:
                positions.append(pos + g - 1)
        elif style == "djent":
            positions.extend([pos, pos + g // 2] if g >= 2 else [pos])
        elif style == "double_group":
            positions.append(pos)
            if g >= 2:
                positions.append(pos + 1)
        elif style == "chug":
            for i in range(g):
                if i % 2 == 0 or random.random() < 0.35:
                    positions.append(pos + i)
        elif style == "prog_accent":
            positions.append(pos)
            if g >= 4 and random.random() < 0.5:
                positions.append(pos + 2)
        elif style == "odd_group":
            positions.append(pos)
            if g % 2 == 1 and g >= 3:
                positions.append(pos + g // 2)
        elif style == "blast_kick":
            for i in range(0, g, 1):
                if random.random() < 0.7:
                    positions.append(pos + i)
        elif style == "polyrhythm":
            positions.append(pos)
            if g >= 3:
                positions.append(pos + max(1, g * 2 // 3))
        elif style == "chug_gallop":
            positions.extend([pos, pos + 1] if g >= 2 else [pos])
            if g >= 4 and random.random() < 0.4:
                positions.append(pos + 2)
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
            if random.random() < 0.58:
                positions.append(pos + g // 2)
        elif style == "prog_odd":
            if idx == 0 or idx == len(groupings) - 1:
                positions.append(pos)
            elif random.random() < 0.42:
                positions.append(pos + 1)
        elif style == "rim":
            if idx % 2 == 1:
                positions.append(pos)
        elif style == "sparse":
            if random.random() < 0.32:
                positions.append(pos)
        elif style == "ghost_sync":
            if idx % 2 == 1:
                positions.append(pos)
            if random.random() < 0.5:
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
        else:
            if idx % 2 == 1:
                positions.append(pos)
        pos += g
    return sorted(set(max(0, min(bar_units - 1, p)) for p in positions))


def _generate_hat_positions(bar_units: int, style: str, density: float) -> List[int]:
    positions = []
    step = 1 if density > 0.65 else (2 if density > 0.35 else 3)
    for i in range(0, bar_units, step):
        if style in ("ride", "bell", "china", "open", "half_open") or random.random() < density:
            positions.append(i)
    return positions


def _add_fill(events: List[Dict], start_t: float, unit_dur: float, style: str, bpm: float):
    """Append a short fill at the end of a phrase."""
    toms = [TOM_HI, TOM_MID, TOM_LOW, TOM_FLOOR]
    if style == "tom_roll":
        for i in range(5):
            _add_event(events, start_t + i * unit_dur * 0.45, random.choice(toms), _vel(102, accent=True), 0.048)
    elif style == "snare_flam":
        for i in range(3):
            _add_event(events, start_t + i * unit_dur * 0.55, SNARE, _vel(112), 0.028)
            _add_event(events, start_t + i * unit_dur * 0.55 + 0.011, SNARE_RIM, _vel(68, ghost=True), 0.018)
    elif style == "kick_snare":
        _add_event(events, start_t, KICK, _vel(118), 0.028)
        _add_event(events, start_t + unit_dur * 0.5, SNARE, _vel(122, accent=True), 0.028)
        _add_event(events, start_t + unit_dur, KICK, _vel(102), 0.028)
    elif style == "china_crash":
        _add_event(events, start_t, CHINA, _vel(112, accent=True), 0.42)
        _add_event(events, start_t + unit_dur * 0.5, CRASH, _vel(108), 0.38)
    elif style == "linear":
        notes = [KICK, SNARE, TOM_MID, HAT_OPEN]
        for i, n in enumerate(notes):
            _add_event(events, start_t + i * unit_dur * 0.42, n, _vel(102), 0.028)
    elif style == "blast_fill":
        for i in range(7):
            _add_event(events, start_t + i * (unit_dur * 0.22), KICK if i % 2 == 0 else SNARE, _vel(108), 0.018)
    elif style == "tom_flam":
        for i in range(4):
            t = start_t + i * unit_dur * 0.5
            _add_event(events, t, random.choice(toms), _vel(100), 0.04)
            _add_event(events, t + 0.010, random.choice(toms), _vel(70, ghost=True), 0.02)
    elif style == "snare_roll":
        for i in range(8):
            _add_event(events, start_t + i * unit_dur * 0.25, SNARE, _vel(95 + i * 3), 0.02)
    elif style == "odd_group_fill":
        notes = [TOM_HI, TOM_MID, SNARE, TOM_LOW]
        for i, n in enumerate(notes):
            _add_event(events, start_t + i * unit_dur * 0.48, n, _vel(105), 0.035)
    elif style == "poly_fill":
        for i in range(5):
            _add_event(events, start_t + i * unit_dur * 0.38, KICK if i % 2 == 0 else random.choice(toms), _vel(100), 0.03)
    elif style == "china_tom":
        _add_event(events, start_t, CHINA, _vel(110), 0.35)
        for i in range(3):
            _add_event(events, start_t + (i + 1) * unit_dur * 0.4, random.choice(toms), _vel(98), 0.04)
    else:
        for i in range(3):
            _add_event(events, start_t + i * unit_dur * 0.5, random.choice(toms), _vel(96), 0.04)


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
        "chug_gallop",
    ]
    snare_styles = [
        "backbeat", "syncopated", "prog_odd", "rim", "sparse", "ghost_sync",
        "offbeat", "odd_backbeat", "flam_backbeat",
    ]
    hat_styles = [
        "closed", "ride", "china", "open", "sparse", "bell", "half_open",
        "pedal_only", "ride_bell_mix", "open_sparse", "quarter_ride",
    ]
    fill_styles = [
        "tom_roll", "snare_flam", "kick_snare", "china_crash", "linear",
        "blast_fill", "tom_flam", "snare_roll", "odd_group_fill", "poly_fill",
        "china_tom",
    ]
    densities = [0.40, 0.55, 0.70, 0.50, 0.82, 0.62]
    blast_modes = [False, False, True, False, True]

    takes: List[List[Dict]] = []
    for take_idx in range(n):
        events: List[Dict] = []
        kick_style = kick_styles[take_idx % len(kick_styles)]
        snare_style = snare_styles[take_idx % len(snare_styles)]
        hat_style = hat_styles[take_idx % len(hat_styles)]
        density = densities[take_idx % len(densities)]
        use_blast = blast_modes[take_idx % len(blast_modes)]
        use_double = take_idx % 3 == 0
        fill_style = fill_styles[take_idx % len(fill_styles)]
        swing = 0.014 if take_idx % 4 == 1 else 0.0

        for bar in range(bars):
            bar_start = bar * bar_dur
            kick_pos = _generate_kick_pattern(groupings, kick_style, bar_units)
            snare_pos = _generate_snare_pattern(groupings, snare_style, bar_units)
            hat_pos = _generate_hat_positions(bar_units, hat_style, density)

            # Kicks
            for p in kick_pos:
                t = bar_start + p * unit_dur
                note = KICK_ALT if use_double and random.random() < 0.45 else KICK
                accent = (p == 0)
                _add_event(events, t, note, _vel(114 if accent else 96, accent=accent), 0.024)
                if use_double and random.random() < 0.55 and p + 1 < bar_units:
                    _add_event(events, t + unit_dur * 0.5, KICK, _vel(88), 0.018)

            # Snares
            for p in snare_pos:
                t = bar_start + p * unit_dur + (swing if p % 2 else 0)
                note = SNARE_RIM if snare_style in ("rim", "flam_backbeat") and random.random() < 0.55 else SNARE
                _add_event(events, t, note, _vel(110, accent=True), 0.028)
                # Occasional ghost or flam
                if random.random() < 0.38:
                    _add_event(events, t - unit_dur * 0.22, SNARE, _vel(48, ghost=True), 0.018)
                if snare_style == "flam_backbeat" and random.random() < 0.6:
                    _add_event(events, t + 0.012, SNARE_RIM, _vel(72, ghost=True), 0.016)

            # Hats / rides
            for p in hat_pos:
                t = bar_start + p * unit_dur
                if hat_style == "ride":
                    note = RIDE_BELL if p % 4 == 0 else RIDE
                elif hat_style == "china":
                    note = CHINA if p % 4 == 0 else HAT_CLOSED
                elif hat_style == "open":
                    note = HAT_OPEN if random.random() < 0.32 else HAT_CLOSED
                elif hat_style == "bell":
                    note = RIDE_BELL
                elif hat_style == "pedal_only":
                    note = HAT_PEDAL
                elif hat_style == "half_open":
                    note = HAT_OPEN if random.random() < 0.45 else HAT_CLOSED
                elif hat_style == "ride_bell_mix":
                    note = RIDE_BELL if p % 3 == 0 else RIDE
                elif hat_style == "open_sparse":
                    note = HAT_OPEN if random.random() < 0.4 else HAT_CLOSED
                elif hat_style == "quarter_ride":
                    note = RIDE if p % 2 == 0 else HAT_CLOSED
                else:
                    note = HAT_CLOSED
                vel = _vel(76 if p % 2 else 94, accent=(p == 0))
                dur = 0.011 if note in (42, 44, 46) else (0.22 if note in (51, 53) else 0.16)
                _add_event(events, t, note, vel, dur)

            # Occasional crash on downbeat of odd bars
            if bar % 4 == 0 and random.random() < 0.75:
                crash_note = CRASH if take_idx % 2 == 0 else CHINA
                _add_event(events, bar_start, crash_note, _vel(116, accent=True), 0.48)

            # Blast variant on some takes (short bursts)
            if use_blast and bar % 2 == 1 and random.random() < 0.65:
                blast_start = bar_start + max(0, bar_units - 5) * unit_dur
                for i in range(9):
                    nt = KICK if i % 2 == 0 else SNARE
                    _add_event(events, blast_start + i * (unit_dur * 0.22), nt, _vel(102), 0.016)

        # Fill near the end (last bar)
        if bars >= 2:
            fill_start = (bars - 1) * bar_dur + max(0, bar_units - 5) * unit_dur
            _add_fill(events, fill_start, unit_dur, fill_style, bpm)

        # Sort
        events.sort(key=lambda e: e["time"])
        takes.append(events)

    return takes
