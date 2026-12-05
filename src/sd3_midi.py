"""SD3-friendly MIDI writer (pure Python, no external deps)."""
from __future__ import annotations
from typing import List, Dict
import struct

def write_midi(events: List[Dict], path: str, bpm: float = 120.0, ticks_per_beat: int = 480):
    """Write a Type 0 MIDI file with the given events. Events are sorted by absolute time.
    Uses proper note-on/off ordering to avoid stuck notes; SD3-compatible GM articulations.
    Durations are respected; short hats/kicks, longer crashes. Channel 10 (0-based 9) for drums.
    """
    if not events:
        events = []
    # Collect all note-on and note-off with absolute tick
    timed: List[tuple] = []  # (tick, type, note, vel) type 0=on, 1=off
    for e in events:
        tick_on = max(0, int(e["time"] * (bpm / 60.0) * ticks_per_beat))
        base_dur = e.get("duration", 0.04)
        # Slightly longer for crashes/china/rides for better SD3 response
        note = int(e["note"]) & 0x7F
        if note in (49, 57, 52, 51, 53):
            base_dur = max(base_dur, 0.15)
        elif note in (42, 44, 46):
            base_dur = min(base_dur, 0.06)
        dur_ticks = max(1, int(base_dur * (bpm / 60.0) * ticks_per_beat))
        tick_off = tick_on + dur_ticks
        vel = max(1, min(127, int(e.get("velocity", 100))))
        timed.append((tick_on, 0, note, vel))
        timed.append((tick_off, 1, note, 0))
    # Sort by tick, then offs before ons at same tick to avoid stuck notes
    timed.sort(key=lambda x: (x[0], x[1]))

    track = bytearray()
    last_tick = 0
    # Optional track name
    name = b"SD3 Drum Track"
    track += _varlen(0) + bytes([0xFF, 0x03, len(name)]) + name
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

def export_takes(takes: List[List[Dict]], bpm: float, prefix: str = "take"):
    paths = []
    for i, events in enumerate(takes, 1):
        path = f"{prefix}_{i}.mid"
        write_midi(events, path, bpm=bpm)
        paths.append(path)
    return paths
