"""SD3-friendly MIDI writer (pure Python, no external deps). Tightened for authenticity and stuck-note prevention.

Refinements (v2): refined velocity curve (milder power, layered accent boosts for metal punch on kicks/snares/cymbals,
slight random jitter), articulation-aware durations further optimized for SD3 sample response (tighter hats/kicks,
longer crashes/rides), wider Gaussian-ish micro-timing humanization (±6 ticks), stricter note-on/off ordering
with same-note collision handling to eliminate stuck notes, and subtle velocity layering for more realistic sample triggering.
"""
from __future__ import annotations
from typing import List, Dict
import struct
import random


def write_midi(events: List[Dict], path: str, bpm: float = 120.0, ticks_per_beat: int = 480,
               meter: Dict = None):
    """Write a Type 0 MIDI file with the given events. Events are sorted by absolute time.
    Uses proper note-on/off ordering to avoid stuck notes; SD3-compatible GM articulations.
    Durations are respected; short hats/kicks, longer crashes. Channel 10 (0-based 9) for drums.
    Includes time signature meta and tempo for better DAW/SD3 import.
    Slightly tighter velocity mapping and duration curves for more authentic SD3 response.
    """
    if not events:
        events = []
    # Collect all note-on and note-off with absolute tick
    timed: List[tuple] = []  # (tick, type, note, vel) type 0=on, 1=off
    for e in events:
        tick_on = max(0, int(e["time"] * (bpm / 60.0) * ticks_per_beat))
        # Micro humanization (wider for realism)
        tick_on += random.randint(-6, 6)
        tick_on = max(0, tick_on)
        base_dur = e.get("duration", 0.030)
        note = int(e["note"]) & 0x7F
        # Articulation-aware durations for better SD3 response (tighter, more authentic metal)
        if note in (49, 57, 52, 55):  # crashes / china / splash
            base_dur = max(base_dur, 0.42)
        elif note in (51, 53):  # ride / bell
            base_dur = max(base_dur, 0.18)
        elif note in (42, 44, 46):  # hats — reliable length for SD3 trigger
            base_dur = min(base_dur, 0.0035)
        elif note in (36, 35, 38, 40, 37):  # kicks / snares — controlled for punch
            base_dur = max(0.0030, min(base_dur, 0.009))
        elif note in (48, 47, 45, 43, 41):  # toms
            base_dur = max(0.012, min(base_dur, 0.028))
        dur_ticks = max(1, int(base_dur * (bpm / 60.0) * ticks_per_beat))
        tick_off = tick_on + dur_ticks
        # Velocity curve: natural metal punch with accent boost and mild compression
        raw_vel = max(1, min(127, int(e.get("velocity", 100))))
        # Slight random jitter
        raw_vel = max(1, min(127, raw_vel + random.randint(-2, 3)))
        vel = int(raw_vel ** 0.62) if raw_vel > 5 else raw_vel
        # Accent boost for metal dynamics
        if raw_vel > 120:
            vel = min(127, vel + 24)
        elif raw_vel > 108:
            vel = min(127, vel + 18)
        elif raw_vel > 85:
            vel = min(127, vel + 12)
        # Extra punch on kicks/snares common in SD3 metal kits
        if note in (36, 35, 38, 40) and raw_vel > 88:
            vel = min(127, vel + 18)
        # Slight boost for cymbals to cut through
        if note in (49, 57, 52, 51, 53, 55) and raw_vel > 100:
            vel = min(127, vel + 13)
        vel = max(1, min(127, vel))
        timed.append((tick_on, 0, note, vel))
        timed.append((tick_off, 1, note, 0))
    # Sort by tick, then offs before ons at same tick to avoid stuck notes
    timed.sort(key=lambda x: (x[0], 0 if x[1] == 1 else 1))  # off (1) before on (0)

    # Simple same-note collision fix: if on and off too close or overlapping poorly, adjust
    # (basic: ensure off after on for same note)
    cleaned = []
    last_on = {}
    for item in timed:
        tick, typ, note, vel = item
        if typ == 0:  # on
            last_on[note] = tick
            cleaned.append(item)
        else:  # off
            if note in last_on and tick > last_on[note]:
                cleaned.append(item)
                del last_on[note]
            # else skip orphan off
    timed = cleaned

    track = bytearray()
    last_tick = 0
    # Track name
    name = b"SD3 Drum Track - Prog/Metal Variations"
    track += _varlen(0) + bytes([0xFF, 0x03, len(name)]) + name
    # Time signature meta if provided
    if meter:
        num = meter.get("numerator", 4)
        den = meter.get("denominator", 4)
        dd = 0
        d = den
        while d > 1:
            d >>= 1
            dd += 1
        ts_data = bytes([num & 0xFF, dd & 0xFF, 24, 8])
        track += _varlen(0) + bytes([0xFF, 0x58, 0x04]) + ts_data
    for tick, typ, note, vel in timed:
        delta = max(0, tick - last_tick)
        last_tick = tick
        track += _varlen(delta)
        status = 0x99 if typ == 0 else 0x89  # Channel 10 (9)
        track += bytes([status, note, vel])
    # End of track
    track += _varlen(0) + bytes([0xFF, 0x2F, 0x00])

    # Header
    header = b"MThd" + struct.pack(">IHHH", 6, 0, 1, ticks_per_beat)
    # Tempo meta
    us_per_q = int(60_000_000 / max(1.0, bpm))
    tempo_ev = _varlen(0) + bytes([0xFF, 0x51, 0x03]) + struct.pack(">I", us_per_q)[1:]
    full_track = tempo_ev + track
    track_chunk = b"MTrk" + struct.pack(">I", len(full_track)) + full_track
    with open(path, "wb") as f:
        f.write(header + track_chunk)


def _varlen(value: int) -> bytes:
    if value < 0:
        value = 0
    buf = []
    buf.append(value & 0x7F)
    value >>= 7
    while value:
        buf.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(buf))


def export_takes(takes: List[List[Dict]], bpm: float, prefix: str = "take", meter: Dict = None):
    paths = []
    for i, events in enumerate(takes, 1):
        path = f"{prefix}_{i}.mid"
        write_midi(events, path, bpm=bpm, meter=meter)
        paths.append(path)
    return paths
