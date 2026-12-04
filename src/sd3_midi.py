"""SD3-friendly MIDI writer (pure Python, no external deps)."""
from __future__ import annotations
from typing import List, Dict
import struct

def write_midi(events: List[Dict], path: str, bpm: float = 120.0, ticks_per_beat: int = 480):
    """Write a Type 0 MIDI file with the given events."""
    # Sort and convert times to ticks
    sorted_ev = sorted(events, key=lambda e: e["time"])
    # Build track events
    track = bytearray()
    last_tick = 0
    for e in sorted_ev:
        tick = int(e["time"] * (bpm / 60.0) * ticks_per_beat)
        delta = tick - last_tick
        last_tick = tick
        track += _varlen(delta)
        # Note on
        vel = max(1, min(127, int(e.get("velocity", 100))))
        note = int(e["note"]) & 0x7F
        track += bytes([0x90, note, vel])
        # Note off after short duration
        dur_ticks = int(e.get("duration", 0.05) * (bpm / 60.0) * ticks_per_beat)
        track += _varlen(max(1, dur_ticks))
        track += bytes([0x80, note, 0])
    # End of track
    track += _varlen(0) + bytes([0xFF, 0x2F, 0x00])
    # Header
    header = b"MThd" + struct.pack(">IHHH", 6, 0, 1, ticks_per_beat)
    # Tempo meta (microseconds per quarter)
    us_per_q = int(60_000_000 / bpm)
    tempo_ev = _varlen(0) + bytes([0xFF, 0x51, 0x03]) + struct.pack(">I", us_per_q)[1:]
    # Prepend tempo to track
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
