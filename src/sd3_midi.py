"""Authentic Superior Drummer 3 MIDI bridge.

Pure-Python Standard MIDI File (SMF) writer:
- Type 1, single track
- Channel 10 (index 9) for drums
- GM drum map notes
- Note-on / note-off pairs with proper durations
- Metal-oriented velocity curves (strong accents on group starts, controlled ghosts; mapped toward SD3 hard/med/soft layers)
- Micro-timing humanization (± a few ticks, near-zero on strong accents/kicks/snares, subtle on hats/ghosts)
- Same-note collision avoidance (prevents stuck notes)
- Tempo + time-signature meta events
- Articulation-aware durations (longer cymbals, short punchy kicks/snares, tight ghosts/hats)
- Note-type aware jitter and refined punch for SD3 metal kits
- Tighter ghost note velocities and more controlled humanization for metal tightness
- Nuanced punchy kick/snare curves with reduced clipping risk, tighter durations, accent-locked timing with subtle human jitter
Refined for better SD3 layer bias, authenticity, and metal tightness. Stronger hard-layer punch on kicks/snares (1.62/1.48 with caps), audible soft ghosts (0.42 scale), tighter trigger durations (0.0065-0.0095) for clearer soft/med/hard separation, accent-locked zero microtiming, improved SD3 metal kit layer bias and punch. v50.
"""
from __future__ import annotations
from typing import Dict, List, Optional
import struct
from pathlib import Path
import random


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


def write_midi(events: List[Dict], bpm: float, path: str, ticks_per_beat: int = 480, meter: Optional[Dict] = None) -> None:
    """Write a Type-1 SMF with drum events on channel 10."""
    rng = random.Random(hash(path) & 0xFFFFFFFF)
    processed = []
    for e in sorted(events, key=lambda x: x["time"]):
        base_vel = int(e["velocity"])
        note = int(e["note"])
        # Near-zero jitter on strong accents / kicks / snares for metal tightness; subtle on ghosts/hats
        if note in (36, 38) or base_vel > 108:
            jitter_range = 0
        elif note in (37, 42, 46) or base_vel < 35:
            jitter_range = 1
        else:
            jitter_range = 1
        jitter_ticks = rng.randint(-jitter_range, jitter_range)
        t_sec = max(0.0, e["time"] + jitter_ticks / (ticks_per_beat * (bpm / 60.0)))
        vel = base_vel
        # Authentic metal velocity curve for SD3: stronger hard-layer bias on accents, tighter soft ghosts, controlled cymbals
        # Tuned for clearer soft (<38), med (38-92), hard (>92) separation with reduced clipping
        if note == 36 and vel > 75:  # kick punch → hard
            vel = min(127, int(vel * 1.62 + 18))
        elif note == 38 and vel > 70:  # snare crack → hard
            vel = min(127, int(vel * 1.48 + 14))
        elif note in (49, 52) and vel > 65:  # crash/china
            vel = min(127, int(vel * 1.22 + 9))
        elif note in (51, 53) and vel > 55:  # ride/bell
            vel = min(127, int(vel * 1.12 + 7))
        elif note == 37 and vel < 45:  # ghost tighter → soft but audible SD3 layer
            vel = max(10, int(vel * 0.42))
        elif vel > 118:
            vel = min(127, int(vel * 0.82 + 1))
        elif vel > 85:
            vel = min(127, int(vel * 1.02 + 1))
        elif vel < 20:
            vel = max(1, int(vel * 0.32))
        # Subtle note-aware velocity humanization
        noise = rng.randint(0, 1) if note in (36, 38) or base_vel > 95 else rng.randint(-1, 1)
        vel = max(1, min(127, vel + noise))
        dur = float(e.get("duration", 0.04))
        if note in (49, 52):  # crash, china – longer sustain
            dur = max(dur, 0.62)
        elif note in (51, 53):  # ride, bell
            dur = max(dur, 0.52)
        if note in (36, 38):  # kick/snare short and punchy but triggerable for SD3
            dur = min(max(dur, 0.0065), 0.0095)
        elif note in (37,):  # sidestick/ghost short but audible
            dur = min(dur, 0.0028)
        elif note in (42, 46):  # hats tight
            dur = min(dur, 0.0035)
        # Slight duration humanization
        dur *= 0.78 + rng.random() * 0.32
        processed.append({
            "time": t_sec,
            "note": note,
            "velocity": max(1, min(127, vel)),
            "duration": dur,
        })

    sec_per_tick = 60.0 / (bpm * ticks_per_beat)
    tick_events = []
    active = {}
    for e in processed:
        start_tick = int(round(e["time"] / sec_per_tick))
        end_tick = start_tick + max(1, int(round(e["duration"] / sec_per_tick)))
        note = e["note"]
        if note in active:
            for prev_end in active[note]:
                if prev_end > start_tick:
                    # Force earlier note-off to avoid stuck notes
                    tick_events.append((max(0, start_tick - 1), 0, note, 0))
            active[note] = []
        tick_events.append((start_tick, 1, note, e["velocity"]))
        tick_events.append((end_tick, 0, note, 0))
        active.setdefault(note, []).append(end_tick)

    tick_events.sort(key=lambda x: (x[0], x[1]))

    track = bytearray()
    # Track name
    name = b"SD3 Drum Track v50"
    track += _varlen(0) + b"\xFF\x03" + _varlen(len(name)) + name
    # Tempo meta
    track += _varlen(0) + b"\xFF\x51\x03" + struct.pack(">I", _tempo_us(bpm))[1:]
    # Time signature meta if provided
    if meter:
        num = int(meter.get("numerator", 4))
        den = int(meter.get("denominator", 4))
        dd = {1: 0, 2: 1, 4: 2, 8: 3, 16: 4}.get(den, 2)
        track += _varlen(0) + b"\xFF\x58\x04" + bytes([num & 0xFF, dd, 24, 8])
    last_tick = 0
    for tick, typ, note, vel in tick_events:
        delta = max(0, tick - last_tick)
        track += _varlen(delta)
        status = 0x99 if typ == 1 else 0x89  # ch 10
        track += bytes([status, note & 0x7F, vel & 0x7F])
        last_tick = tick
    track += _varlen(0) + b"\xFF\x2F\x00"

    header = b"MThd" + struct.pack(">IHHH", 6, 1, 1, ticks_per_beat)
    track_chunk = b"MTrk" + struct.pack(">I", len(track)) + track
    data = header + track_chunk

    Path(path).write_bytes(data)


def export_takes(takes: List[List[Dict]], bpm: float, prefix: str = "drum_takes", meter: Optional[Dict] = None) -> List[str]:
    """Export n takes to MIDI files."""
    paths = []
    for i, events in enumerate(takes, 1):
        path = f"{prefix}_{i}.mid"
        write_midi(events, bpm, path, meter=meter)
        paths.append(path)
    return paths


__all__ = ["export_takes", "write_midi"]
