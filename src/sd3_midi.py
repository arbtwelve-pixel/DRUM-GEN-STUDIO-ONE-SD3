"""Authentic Superior Drummer 3 MIDI bridge.

Pure-Python Standard MIDI File (SMF) writer:
- Type 1, single track
- Channel 10 (index 9) for drums
- GM drum map notes
- Note-on / note-off pairs with proper durations
- Metal-oriented velocity curves (strong accents, controlled ghosts)
- Micro-timing humanization (± a few ticks)
- Same-note collision avoidance (prevents stuck notes)
- Tempo meta event
"""
from __future__ import annotations
from typing import Dict, List
import struct
from pathlib import Path


def _varlen(n: int) -> bytes:
    """MIDI variable-length quantity."""
    if n < 0:
        n = 0
    bytes_out = [n & 0x7F]
    n >>= 7
    while n:
        bytes_out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(bytes_out))


def _tempo_us(bpm: float) -> int:
    return int(round(60_000_000.0 / max(1.0, bpm)))


def write_midi(events: List[Dict], bpm: float, path: str, ticks_per_beat: int = 480) -> None:
    """Write a Type-1 SMF with drum events on channel 10."""
    # Sort and lightly humanize
    import random
    rng = random.Random(hash(path) & 0xFFFFFFFF)
    processed = []
    for e in sorted(events, key=lambda x: x["time"]):
        # Micro-timing ±8 ticks at 480 ppq ≈ ±10 ms at 120 bpm
        jitter_ticks = rng.randint(-8, 8)
        t_sec = max(0.0, e["time"] + jitter_ticks / (ticks_per_beat * (bpm / 60.0)))
        vel = int(e["velocity"])
        # Mild compression + accent boost for metal punch
        if vel > 100:
            vel = min(127, int(vel * 1.04 + 2))
        elif vel < 60:
            vel = max(1, int(vel * 0.92))
        dur = float(e.get("duration", 0.04))
        # Slightly longer for crashes/rides, shorter for hats/kicks
        note = int(e["note"])
        if note in (49, 52, 51, 53):  # crash, china, ride, bell
            dur = max(dur, 0.12)
        elif note in (36, 38):  # kick/snare
            dur = min(dur, 0.025)
        processed.append({
            "time": t_sec,
            "note": note,
            "velocity": max(1, min(127, vel)),
            "duration": dur,
        })

    # Convert to ticks
    sec_per_tick = 60.0 / (bpm * ticks_per_beat)
    tick_events = []  # (tick, type, note, vel) type 0=off, 1=on
    active = {}  # note -> list of end ticks for collision handling
    for e in processed:
        start_tick = int(round(e["time"] / sec_per_tick))
        end_tick = start_tick + max(1, int(round(e["duration"] / sec_per_tick)))
        note = e["note"]
        # Collision: if same note still active, force earlier note-off
        if note in active:
            for prev_end in active[note]:
                if prev_end > start_tick:
                    # Insert forced off just before this on
                    tick_events.append((max(0, start_tick - 1), 0, note, 0))
            active[note] = []
        tick_events.append((start_tick, 1, note, e["velocity"]))
        tick_events.append((end_tick, 0, note, 0))
        active.setdefault(note, []).append(end_tick)

    tick_events.sort(key=lambda x: (x[0], x[1]))  # offs before ons at same tick preferred? actually sort stable

    # Build track data
    track = bytearray()
    # Tempo meta
    track += _varlen(0) + b"\xFF\x51\x03" + struct.pack(">I", _tempo_us(bpm))[1:]
    # Time signature optional (we omit for simplicity; SD3 reads fine)
    last_tick = 0
    for tick, typ, note, vel in tick_events:
        delta = max(0, tick - last_tick)
        track += _varlen(delta)
        status = 0x99 if typ == 1 else 0x89  # ch 10 (0x9) note-on / note-off
        track += bytes([status, note & 0x7F, vel & 0x7F])
        last_tick = tick
    # End of track
    track += _varlen(0) + b"\xFF\x2F\x00"

    # Header
    header = b"MThd" + struct.pack(">IHHH", 6, 1, 1, ticks_per_beat)
    track_chunk = b"MTrk" + struct.pack(">I", len(track)) + track
    data = header + track_chunk

    Path(path).write_bytes(data)


def export_takes(takes: List[List[Dict]], bpm: float, prefix: str = "drum_takes", meter: Dict = None) -> List[str]:
    """Export n takes to MIDI files."""
    paths = []
    for i, events in enumerate(takes, 1):
        path = f"{prefix}_{i}.mid"
        write_midi(events, bpm, path)
        paths.append(path)
    return paths


__all__ = ["export_takes", "write_midi"]
