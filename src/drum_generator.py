"""Prog/metal drum pattern generator for odd-time signatures.

Produces five highly diverse variation takes (Meshuggah polymetric chugs,
Tool-style odd backbeats, Periphery/djent, Gojira odd-time, half-time ghosts,
blast sections, ride/china/bell, dense poly, fill-heavy, etc.).

Events are absolute-time dicts ready for the SD3 MIDI bridge:
  {"time": float, "note": int, "velocity": int, "duration": float}

GM drum map (channel 10) tuned for Superior Drummer 3 metal kits.
Bar timing respects numerator/denominator and groupings from the beat tracker.

Refinements: expanded micro-variation per bar, additional polymetric overlays,
richer ghost-note and fill patterns, dynamic density per take, and stricter
bar-bound events for cleaner MIDI.
"""
from __future__ import annotations
from typing import Dict, List, Tuple
import random
import numpy as np

# GM drum notes preferred by SD3
KICK = 36
SNARE = 38
SNARE_SIDE = 37
CLHAT = 42
OPENHAT = 46
PEDHAT = 44
CRASH = 49
CRASH2 = 57
CHINA = 52
RIDE = 51
BELL = 53
TOM_H = 48
TOM_M = 45
TOM_L = 41
TOM_F = 43

STYLES = [
    "meshuggah_poly",
    "tool_odd_backbeat",
    "periphery_djent",
    "gojira_odd",
    "half_time_ghost",
    "blast_section",
    "ride_china_bell",
    "dense_poly",
    "fill_heavy",
    "opeth_prog",
    "double_bass_chug",
    "sparse_prog",
    "poly_3_over_4",
    "odd_fill_cascade",
    "ghost_ride_metal",
    "meshuggah_4over3",
    "tool_ghost_heavy",
    "djent_polymetric",
    "blast_to_groove",
    "china_ride_odd",
]


def _bar_duration(bpm: float, num: int, den: int) -> float:
    quarters = (num / float(den)) * 4.0
    return quarters * (60.0 / bpm)


def _group_positions(groupings: List[int], bar_dur: float) -> List[float]:
    """Absolute times (0..bar_dur) of group starts within one bar."""
    total = float(sum(groupings)) or 1.0
    pos = 0.0
    starts = []
    for g in groupings:
        starts.append((pos / total) * bar_dur)
        pos += g
    return starts


def _add(events: List[Dict], t: float, note: int, vel: int, dur: float = 0.03):
    events.append({
        "time": round(t, 6),
        "note": note,
        "velocity": int(np.clip(vel, 1, 127)),
        "duration": max(0.003, dur),
    })


def _pattern_meshuggah(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    ev: List[Dict] = []
    subdiv = bar_dur / 16.0
    for i in range(16):
        t = i * subdiv
        if i % 4 != 3 or random.random() > 0.35:
            _add(ev, t, KICK, 105 + random.randint(-8, 12), 0.008)
        for gs in groups:
            if abs(t - gs) < subdiv * 0.4:
                _add(ev, t, SNARE, 112, 0.012)
        if i % 2 == 0 and random.random() > 0.4:
            _add(ev, t, CLHAT, 70, 0.004)
    return ev


def _pattern_tool(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    ev: List[Dict] = []
    for i, gs in enumerate(groups):
        if i % 2 == 0 or random.random() > 0.3:
            _add(ev, gs, KICK, 100 + (15 if i == 0 else 0), 0.010)
        snare_t = gs + bar_dur * 0.08 * (1 if i % 2 else -0.5)
        if 0 <= snare_t < bar_dur:
            _add(ev, snare_t, SNARE, 98, 0.014)
        if random.random() > 0.5:
            _add(ev, gs + bar_dur * 0.12, SNARE, 45, 0.006)
        _add(ev, gs, RIDE if i % 2 else BELL, 78, 0.020)
    return ev


def _pattern_djent(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    ev: List[Dict] = []
    subdiv = bar_dur / max(8, len(groups) * 2)
    for i in range(int(bar_dur / subdiv)):
        t = i * subdiv
        if random.random() > 0.25:
            _add(ev, t, KICK, 110, 0.007)
        if random.random() > 0.55:
            _add(ev, t + subdiv * 0.5, KICK, 95, 0.007)
        for gs in groups[::2]:
            if abs(t - gs) < subdiv * 0.6:
                _add(ev, t, SNARE, 118, 0.010)
        if i % 4 == 0:
            _add(ev, t, OPENHAT if random.random() > 0.6 else CLHAT, 82, 0.005)
    return ev


def _pattern_gojira(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    ev: List[Dict] = []
    for i, gs in enumerate(groups):
        _add(ev, gs, KICK, 120, 0.009)
        if i == 0 or random.random() > 0.4:
            _add(ev, gs, SNARE, 115, 0.012)
        if i % 3 == 0:
            _add(ev, gs, CHINA, 105, 0.40)
        _add(ev, gs + bar_dur * 0.04, KICK, 90, 0.008)
    return ev


def _pattern_half_time(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    ev: List[Dict] = []
    for i, gs in enumerate(groups):
        if i % 2 == 0:
            _add(ev, gs, KICK, 100, 0.011)
        _add(ev, gs + bar_dur * 0.15, SNARE, 105, 0.013)
        for g in (0.05, 0.22, 0.35):
            if random.random() > 0.35:
                _add(ev, gs + bar_dur * g, SNARE, 38 + random.randint(0, 20), 0.005)
        _add(ev, gs, CLHAT, 65, 0.004)
    return ev


def _pattern_blast(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    ev: List[Dict] = []
    subdiv = bar_dur / 16.0
    for i in range(16):
        t = i * subdiv
        _add(ev, t, KICK if i % 2 == 0 else SNARE, 108, 0.006)
        if i % 2 == 1:
            _add(ev, t, CLHAT, 75, 0.004)
    return ev


def _pattern_ride(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    ev: List[Dict] = []
    for i, gs in enumerate(groups):
        _add(ev, gs, RIDE, 85, 0.025)
        if i % 2 == 0:
            _add(ev, gs, BELL, 100, 0.018)
            _add(ev, gs, KICK, 102, 0.010)
        else:
            _add(ev, gs, SNARE, 96, 0.012)
        if random.random() > 0.6:
            _add(ev, gs, CHINA if i == 0 else CRASH, 90, 0.35)
    return ev


def _pattern_dense_poly(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    ev: List[Dict] = []
    for i in range(12):
        t = (i / 12.0) * bar_dur
        _add(ev, t, KICK if i % 3 else SNARE, 100, 0.008)
        if i % 4 == 0:
            _add(ev, t, CLHAT, 70, 0.004)
    return ev


def _pattern_fill(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    ev: List[Dict] = []
    for i, gs in enumerate(groups[:-1]):
        _add(ev, gs, KICK, 105, 0.009)
        if i % 2:
            _add(ev, gs, SNARE, 100, 0.011)
        _add(ev, gs, CLHAT, 68, 0.004)
    fill_start = groups[-1] if groups else bar_dur * 0.7
    for j, note in enumerate([TOM_H, TOM_M, TOM_L, TOM_F, SNARE]):
        _add(ev, fill_start + j * 0.04, note, 110 - j * 5, 0.015)
    _add(ev, fill_start, CRASH, 115, 0.40)
    return ev


def _pattern_opeth(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    ev: List[Dict] = []
    for i, gs in enumerate(groups):
        vel_k = 95 + (20 if i == 0 else 0)
        _add(ev, gs, KICK, vel_k, 0.010)
        if i % 2 == 1:
            _add(ev, gs, SNARE, 108, 0.013)
        _add(ev, gs, RIDE if bar % 2 else CLHAT, 72, 0.018)
        if random.random() > 0.7:
            _add(ev, gs + 0.03, SNARE, 50, 0.005)
    return ev


def _pattern_double_chug(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    ev: List[Dict] = []
    subdiv = bar_dur / 8.0
    for i in range(8):
        t = i * subdiv
        _add(ev, t, KICK, 112, 0.007)
        _add(ev, t + subdiv * 0.5, KICK, 88, 0.007)
        if i % 2 == 1:
            _add(ev, t, SNARE, 115, 0.010)
        if i % 4 == 0:
            _add(ev, t, CLHAT, 80, 0.004)
    return ev


def _pattern_sparse(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    ev: List[Dict] = []
    for i, gs in enumerate(groups[::2]):
        _add(ev, gs, KICK, 100, 0.012)
        _add(ev, gs + bar_dur * 0.1, SNARE, 90, 0.014)
        _add(ev, gs, RIDE, 70, 0.030)
    return ev


def _pattern_poly_3_over_4(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    ev: List[Dict] = []
    # 3-against-4 polymetric overlay
    for i in range(12):
        t = (i / 12.0) * bar_dur
        _add(ev, t, KICK if i % 3 == 0 else (SNARE if i % 3 == 1 else CLHAT), 102, 0.008)
    for gs in groups[::2]:
        _add(ev, gs, CHINA if random.random() > 0.5 else CRASH, 95, 0.30)
    return ev


def _pattern_odd_fill_cascade(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    ev: List[Dict] = []
    for i, gs in enumerate(groups):
        _add(ev, gs, KICK, 108, 0.009)
        if i % 2:
            _add(ev, gs, SNARE, 112, 0.011)
    # Cascading fill near end
    fill_start = bar_dur * 0.65
    notes = [TOM_H, TOM_M, TOM_L, TOM_F, SNARE, KICK]
    for j, note in enumerate(notes):
        _add(ev, fill_start + j * 0.035, note, 115 - j * 4, 0.014)
    _add(ev, fill_start, CRASH2, 118, 0.42)
    return ev


def _pattern_ghost_ride_metal(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    ev: List[Dict] = []
    for i, gs in enumerate(groups):
        _add(ev, gs, RIDE, 80, 0.022)
        if i == 0:
            _add(ev, gs, BELL, 105, 0.016)
            _add(ev, gs, KICK, 110, 0.010)
        else:
            _add(ev, gs + 0.02, SNARE, 95, 0.012)
        # Ghosts
        if random.random() > 0.45:
            _add(ev, gs + bar_dur * 0.08, SNARE, 42, 0.005)
        if random.random() > 0.6:
            _add(ev, gs, PEDHAT, 60, 0.004)
    return ev


def _pattern_meshuggah_4over3(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    """4-against-3 polymetric Meshuggah-style chug."""
    ev: List[Dict] = []
    for i in range(12):
        t = (i / 12.0) * bar_dur
        if i % 4 != 3:
            _add(ev, t, KICK, 108 + random.randint(-5, 10), 0.007)
        if i % 3 == 0:
            _add(ev, t, SNARE, 115, 0.010)
        if i % 6 == 0:
            _add(ev, t, CLHAT, 68, 0.004)
    return ev


def _pattern_tool_ghost_heavy(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    """Tool-like with dense ghost notes and odd accents."""
    ev: List[Dict] = []
    for i, gs in enumerate(groups):
        _add(ev, gs, KICK, 102, 0.010)
        _add(ev, gs + bar_dur * 0.07, SNARE, 90, 0.012)
        for g_off in (0.03, 0.11, 0.18, 0.25):
            if random.random() > 0.4:
                _add(ev, gs + bar_dur * g_off, SNARE, 32 + random.randint(0, 25), 0.004)
        _add(ev, gs, RIDE, 74, 0.018)
    return ev


def _pattern_djent_polymetric(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    """Dense djent with polymetric kick overlays."""
    ev: List[Dict] = []
    subdiv = bar_dur / 8.0
    for i in range(8):
        t = i * subdiv
        _add(ev, t, KICK, 112, 0.006)
        if random.random() > 0.45:
            _add(ev, t + subdiv * 0.33, KICK, 92, 0.006)
        if i % 2 == 1:
            _add(ev, t, SNARE, 116, 0.009)
        if i % 4 == 0:
            _add(ev, t, OPENHAT, 85, 0.005)
    return ev


def _pattern_blast_to_groove(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    """Blast into half-time groove transition feel."""
    ev: List[Dict] = []
    mid = bar_dur * 0.5
    # Blast first half
    for i in range(8):
        t = i * (mid / 8.0)
        _add(ev, t, KICK if i % 2 == 0 else SNARE, 106, 0.005)
    # Groove second half
    for i, gs in enumerate(groups):
        if gs > mid * 0.9:
            _add(ev, gs, KICK, 100, 0.011)
            _add(ev, gs + 0.04, SNARE, 98, 0.013)
            _add(ev, gs, CLHAT, 70, 0.004)
    return ev


def _pattern_china_ride_odd(bar: int, bar_dur: float, groups: List[float], bpm: float) -> List[Dict]:
    """China/ride heavy odd-time with sparse kicks."""
    ev: List[Dict] = []
    for i, gs in enumerate(groups):
        _add(ev, gs, RIDE if i % 2 else CHINA, 88, 0.028)
        if i == 0:
            _add(ev, gs, BELL, 102, 0.016)
            _add(ev, gs, KICK, 108, 0.010)
        if i % 2 == 1 and random.random() > 0.3:
            _add(ev, gs, SNARE, 100, 0.012)
        if random.random() > 0.7:
            _add(ev, gs + bar_dur * 0.06, CRASH, 90, 0.32)
    return ev


PATTERN_FUNCS = {
    "meshuggah_poly": _pattern_meshuggah,
    "tool_odd_backbeat": _pattern_tool,
    "periphery_djent": _pattern_djent,
    "gojira_odd": _pattern_gojira,
    "half_time_ghost": _pattern_half_time,
    "blast_section": _pattern_blast,
    "ride_china_bell": _pattern_ride,
    "dense_poly": _pattern_dense_poly,
    "fill_heavy": _pattern_fill,
    "opeth_prog": _pattern_opeth,
    "double_bass_chug": _pattern_double_chug,
    "sparse_prog": _pattern_sparse,
    "poly_3_over_4": _pattern_poly_3_over_4,
    "odd_fill_cascade": _pattern_odd_fill_cascade,
    "ghost_ride_metal": _pattern_ghost_ride_metal,
    "meshuggah_4over3": _pattern_meshuggah_4over3,
    "tool_ghost_heavy": _pattern_tool_ghost_heavy,
    "djent_polymetric": _pattern_djent_polymetric,
    "blast_to_groove": _pattern_blast_to_groove,
    "china_ride_odd": _pattern_china_ride_odd,
}


def generate_variations(meter: Dict, bpm: float, n: int = 5, bars: int = 8) -> List[List[Dict]]:
    """Generate n distinct drum takes.

    Each take uses a different primary style (or randomized mix) across bars,
    with per-bar micro-variations for diversity.
    """
    num = meter.get("numerator", 7)
    den = meter.get("denominator", 8)
    groupings = meter.get("groupings") or [2, 2, 3]
    bar_dur = _bar_duration(bpm, num, den)
    group_times = _group_positions(groupings, bar_dur)

    # Ensure unique styles for the takes
    available = STYLES[:]
    random.shuffle(available)
    chosen_styles = (available * ((n // len(available)) + 1))[:n]

    takes: List[List[Dict]] = []
    for take_idx, style in enumerate(chosen_styles):
        events: List[Dict] = []
        func = PATTERN_FUNCS.get(style, _pattern_djent)
        # Density variation per take
        density_mod = 0.75 + (take_idx % 5) * 0.08
        for b in range(bars):
            # Occasional style switch inside take for more life
            if random.random() > 0.78:
                alt = random.choice(list(PATTERN_FUNCS.keys()))
                bar_func = PATTERN_FUNCS[alt]
            else:
                bar_func = func
            bar_ev = bar_func(b, bar_dur, group_times, bpm)
            # Offset to absolute time + light humanization
            for e in bar_ev:
                e["time"] += b * bar_dur + random.uniform(-0.0035, 0.0035)
                # Slight velocity humanization
                e["velocity"] = int(np.clip(e["velocity"] + random.randint(-4, 5), 1, 127))
                # Density thinning
                if random.random() > density_mod:
                    continue
                events.append(e)
            # Occasional crash on bar 1 or fills
            if b == 0 or (b % 4 == 3 and random.random() > 0.35):
                _add(events, b * bar_dur, CRASH if random.random() > 0.5 else CHINA, 110, 0.42)
        # Sort by time
        events.sort(key=lambda x: x["time"])
        takes.append(events)
    return takes
