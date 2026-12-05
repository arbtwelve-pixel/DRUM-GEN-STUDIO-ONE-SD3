"""Pattern synthesis for prog/metal drums with high variation diversity.

Generates authentic-feeling MIDI events for Superior Drummer 3 from meter/groupings.
Supports odd meters via eighth-note groupings, multiple kick/snare/hat styles,
ghosts, flams, fills, blasts, double-bass, humanization, and five distinct takes.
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


def _bar_duration(bpm: float, groupings: List[int]) -> float:
    """Bar length in seconds from eighth-note groupings."""
    eighth = (60.0 / bpm) / 2.0
    return sum(groupings) * eighth


def _humanize(t: float, amount: float = 0.008) -> float:
    return t + random.uniform(-amount, amount)


def _vel(base: int, accent: bool = False, ghost: bool = False) -> int:
    v = base
    if accent:
        v = min(127, base + random.randint(8, 18))
    if ghost:
        v = random.randint(35, 65)
    v += random.randint(-4, 4)
    return max(1, min(127, v))


def _add_event(events: List[Dict], t: float, note: int, vel: int, dur: float = 0.03):
    events.append({
        "time": max(0.0, _humanize(t, 0.006 if note not in (42, 44, 46) else 0.003)),
        "note": note,
        "velocity": vel,
        "duration": dur,
    })


def _generate_kick_pattern(groupings: List[int], style: str, bar_eighths: int) -> List[int]:
    """Return eighth-note positions (0-based) for kicks in one bar."""
    positions = []
    pos = 0
    for g in groupings:
        if style == "group":
            positions.append(pos)  # accent on group start
        elif style == "gallop":
            positions.extend([pos, pos + 1] if g >= 2 else [pos])
        elif style == "straight":
            if pos % 2 == 0:
                positions.append(pos)
        elif style == "sparse":
            if random.random() < 0.45:
                positions.append(pos)
        elif style == "syncopated":
            positions.append(pos)
            if g >= 3 and random.random() < 0.6:
                positions.append(pos + g - 1)
        elif style == "djent":
            positions.extend([pos, pos + g // 2] if g >= 2 else [pos])
        elif style == "double_group":
            positions.append(pos)
            if g >= 2:
                positions.append(pos + 1)
        elif style == "chug":
            for i in range(g):
                if i % 2 == 0 or random.random() < 0.3:
                    positions.append(pos + i)
        else:  # default group
            positions.append(pos)
        pos += g
    return sorted(set(max(0, min(bar_eighths - 1, p)) for p in positions))


def _generate_snare_pattern(groupings: List[int], style: str, bar_eighths: int) -> List[int]:
    positions = []
    pos = 0
    for idx, g in enumerate(groupings):
        if style == "backbeat":
            # classic backbeat on 2 and 4 relative to groups
            if idx % 2 == 1:
                positions.append(pos)
        elif style == "syncopated":
            if random.random() < 0.55:
                positions.append(pos + g // 2)
        elif style == "prog_odd":
            if idx == 0 or idx == len(groupings) - 1:
                positions.append(pos)
            elif random.random() < 0.4:
                positions.append(pos + 1)
        elif style == "rim":
            if idx % 2 == 1:
                positions.append(pos)
        elif style == "sparse":
            if random.random() < 0.3:
                positions.append(pos)
        else:
            if idx % 2 == 1:
                positions.append(pos)
        pos += g
    return sorted(set(max(0, min(bar_eighths - 1, p)) for p in positions))


def _generate_hat_positions(bar_eighths: int, style: str, density: float) -> List[int]:
    positions = []
    step = 1 if density > 0.6 else 2
    for i in range(0, bar_eighths, step):
        if style == "ride" or random.random() < density:
            positions.append(i)
    return positions


def _add_fill(events: List[Dict], start_t: float, eighth: float, style: str, bpm: float):
    """Append a short fill at the end of a phrase."""
    toms = [TOM_HI, TOM_MID, TOM_LOW, TOM_FLOOR]
    if style == "tom_roll":
        for i in range(4):
            _add_event(events, start_t + i * eighth * 0.5, random.choice(toms), _vel(100, accent=True), 0.05)
    elif style == "snare_flam":
        for i in range(3):
            _add_event(events, start_t + i * eighth * 0.6, SNARE, _vel(110), 0.03)
            _add_event(events, start_t + i * eighth * 0.6 + 0.012, SNARE_RIM, _vel(70, ghost=True), 0.02)
    elif style == "kick_snare":
        _add_event(events, start_t, KICK, _vel(115), 0.03)
        _add_event(events, start_t + eighth * 0.5, SNARE, _vel(120, accent=True), 0.03)
        _add_event(events, start_t + eighth, KICK, _vel(100), 0.03)
    elif style == "china_crash":
        _add_event(events, start_t, CHINA, _vel(110, accent=True), 0.4)
        _add_event(events, start_t + eighth * 0.5, CRASH, _vel(105), 0.35)
    elif style == "linear":
        notes = [KICK, SNARE, TOM_MID, HAT_OPEN]
        for i, n in enumerate(notes):
            _add_event(events, start_t + i * eighth * 0.45, n, _vel(100), 0.03)
    elif style == "blast_fill":
        for i in range(6):
            _add_event(events, start_t + i * (eighth * 0.25), KICK if i % 2 == 0 else SNARE, _vel(105), 0.02)
    else:
        for i in range(3):
            _add_event(events, start_t + i * eighth * 0.5, random.choice(toms), _vel(95), 0.04)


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
    bar_eighths = sum(groupings)
    eighth = (60.0 / bpm) / 2.0
    bar_dur = _bar_duration(bpm, groupings)

    # Variation presets for diversity
    kick_styles = ["group", "gallop", "straight", "syncopated", "djent", "double_group", "chug", "sparse"]
    snare_styles = ["backbeat", "syncopated", "prog_odd", "rim", "sparse", "ghost_sync"]
    hat_styles = ["closed", "ride", "china", "open", "sparse", "bell", "half_open", "pedal_only"]
    fill_styles = ["tom_roll", "snare_flam", "kick_snare", "china_crash", "linear", "blast_fill", "tom_flam"]
    densities = [0.45, 0.6, 0.75, 0.55, 0.85]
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
        swing = 0.012 if take_idx % 4 == 1 else 0.0

        for bar in range(bars):
            bar_start = bar * bar_dur
            kick_pos = _generate_kick_pattern(groupings, kick_style, bar_eighths)
            snare_pos = _generate_snare_pattern(groupings, snare_style, bar_eighths)
            hat_pos = _generate_hat_positions(bar_eighths, hat_style, density)

            # Kicks
            for p in kick_pos:
                t = bar_start + p * eighth
                note = KICK_ALT if use_double and random.random() < 0.4 else KICK
                _add_event(events, t, note, _vel(112 if p in [0] or (p % 2 == 0) else 95, accent=(p == 0)), 0.025)
                if use_double and random.random() < 0.5 and p + 1 < bar_eighths:
                    _add_event(events, t + eighth * 0.5, KICK, _vel(90), 0.02)

            # Snares
            for p in snare_pos:
                t = bar_start + p * eighth + (swing if p % 2 else 0)
                note = SNARE_RIM if snare_style == "rim" and random.random() < 0.5 else SNARE
                _add_event(events, t, note, _vel(108, accent=True), 0.03)
                # Occasional ghost
                if random.random() < 0.35:
                    _add_event(events, t - eighth * 0.25, SNARE, _vel(50, ghost=True), 0.02)

            # Hats / rides
            for p in hat_pos:
                t = bar_start + p * eighth
                if hat_style == "ride":
                    note = RIDE_BELL if p % 4 == 0 else RIDE
                elif hat_style == "china":
                    note = CHINA if p % 4 == 0 else HAT_CLOSED
                elif hat_style == "open":
                    note = HAT_OPEN if random.random() < 0.3 else HAT_CLOSED
                elif hat_style == "bell":
                    note = RIDE_BELL
                elif hat_style == "pedal_only":
                    note = HAT_PEDAL
                else:
                    note = HAT_CLOSED
                vel = _vel(78 if p % 2 else 92, accent=(p == 0))
                dur = 0.012 if note in (42, 44, 46) else 0.15
                _add_event(events, t, note, vel, dur)

            # Occasional crash on downbeat of odd bars
            if bar % 4 == 0 and random.random() < 0.7:
                _add_event(events, bar_start, CRASH if take_idx % 2 == 0 else CHINA, _vel(115, accent=True), 0.45)

            # Blast variant on some takes (short bursts)
            if use_blast and bar % 2 == 1 and random.random() < 0.6:
                blast_start = bar_start + (bar_eighths - 4) * eighth
                for i in range(8):
                    nt = KICK if i % 2 == 0 else SNARE
                    _add_event(events, blast_start + i * (eighth * 0.25), nt, _vel(100), 0.018)

        # Fill near the end (last bar or last 2)
        if bars >= 2:
            fill_start = (bars - 1) * bar_dur + (bar_eighths - 4) * eighth
            _add_fill(events, fill_start, eighth, fill_style, bpm)

        # Sort and dedupe roughly
        events.sort(key=lambda e: e["time"])
        takes.append(events)

    return takes
