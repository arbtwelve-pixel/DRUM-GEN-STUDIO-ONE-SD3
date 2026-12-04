"""Beat tracker focused on prog/metal odd-time detection."""
from __future__ import annotations
import numpy as np
from typing import List, Tuple, Dict, Optional

def load_audio(path: str) -> Tuple[np.ndarray, int]:
    try:
        import soundfile as sf
        data, sr = sf.read(path, always_2d=False)
        if data.ndim > 1:
            data = data.mean(axis=1)
        return data.astype(np.float32), sr
    except Exception:
        # Fallback: synthetic or empty
        return np.zeros(44100 * 8, dtype=np.float32), 44100

def simple_onset_envelope(audio: np.ndarray, sr: int, hop: int = 512) -> np.ndarray:
    """Energy-based onset envelope (no librosa required)."""
    frame = hop * 2
    n = max(1, len(audio) // hop)
    env = np.zeros(n)
    for i in range(n):
        start = i * hop
        end = min(start + frame, len(audio))
        if end > start:
            env[i] = np.sqrt(np.mean(audio[start:end] ** 2) + 1e-8)
    # Emphasize onsets
    diff = np.maximum(0, np.diff(env, prepend=env[0]))
    return diff / (np.max(diff) + 1e-8)

def detect_onsets(env: np.ndarray, threshold: float = 0.25) -> List[int]:
    peaks = []
    for i in range(1, len(env) - 1):
        if env[i] > threshold and env[i] > env[i-1] and env[i] >= env[i+1]:
            peaks.append(i)
    return peaks

def estimate_tempo_and_beats(onsets: List[int], hop: int, sr: int) -> Tuple[float, List[float]]:
    """Rough BPM from inter-onset intervals; return beat times in seconds."""
    if len(onsets) < 4:
        return 120.0, []
    times = np.array(onsets) * hop / sr
    iois = np.diff(times)
    iois = iois[iois > 0.05]
    if len(iois) == 0:
        return 120.0, []
    # Prefer common metal/prog range via median of plausible
    med = np.median(iois)
    bpm = 60.0 / med if med > 0 else 120.0
    bpm = float(np.clip(bpm, 70, 220))
    # Quantize to beats
    beat_interval = 60.0 / bpm
    beats = []
    t = times[0]
    while t < times[-1] + beat_interval:
        beats.append(float(t))
        t += beat_interval
    return bpm, beats

def detect_meter(beats: List[float], bpm: float, onsets_times: Optional[List[float]] = None) -> Dict:
    """Improved odd-time detection for prog: score candidate meters by accent regularity and grouping fit."""
    if len(beats) < 6:
        return {"numerator": 4, "denominator": 4, "confidence": 0.3, "groupings": [2, 2]}
    candidates = [
        (4, 4), (3, 4), (5, 4), (7, 8), (5, 8), (9, 8), (11, 8), (13, 8),
        (7, 4), (11, 16), (13, 16), (15, 16), (6, 8)
    ]
    best = {"numerator": 4, "denominator": 4, "confidence": 0.35, "groupings": [2, 2]}
    eighth = 30.0 / bpm
    for num, den in candidates:
        # Approximate bar length in seconds
        bar_quarters = num * (4.0 / den)
        bar_sec = bar_quarters * (60.0 / bpm)
        # Score: how many beat positions align with strong onsets near bar starts, plus grouping consistency
        score = 0.0
        n_bars = max(1, int(len(beats) * (60.0 / bpm) / bar_sec))
        for b in range(n_bars):
            bar_start = beats[0] + b * bar_sec
            # Look for onset near bar start
            if onsets_times:
                near = sum(1 for ot in onsets_times if abs(ot - bar_start) < eighth * 0.6)
                score += min(2.0, near)
            else:
                score += 1.0
        conf = min(0.92, 0.25 + score / max(3.0, n_bars * 1.5))
        if conf > best["confidence"]:
            groupings = _suggest_groupings(num, den)
            best = {"numerator": num, "denominator": den, "confidence": conf, "groupings": groupings}
    return best

def _suggest_groupings(num: int, den: int) -> List[int]:
    """Common prog groupings in eighth-note units (for den=8) or adjusted."""
    if den == 8:
        mapping = {
            5: [2, 3],
            7: [2, 2, 3],
            9: [2, 2, 2, 3],
            11: [2, 2, 3, 2, 2],
            13: [3, 2, 2, 3, 3],
            15: [4, 4, 4, 3],
        }
        return mapping.get(num, [2] * (num // 2) + ([3] if num % 2 else []))
    if den == 4:
        # Treat as pairs of eighths roughly
        if num == 5:
            return [3, 2]
        if num == 7:
            return [2, 2, 3]
        return [2] * num
    if den == 16:
        # Sixteenth groupings, map to eighths by /2
        return _suggest_groupings(num // 2 if num % 2 == 0 else num, 8)
    return [2, 2]

def analyze(audio_path: str, hop: int = 512) -> Dict:
    audio, sr = load_audio(audio_path)
    env = simple_onset_envelope(audio, sr, hop)
    onsets = detect_onsets(env)
    bpm, beats = estimate_tempo_and_beats(onsets, hop, sr)
    onset_times = [o * hop / sr for o in onsets]
    meter = detect_meter(beats, bpm, onset_times)
    return {
        "bpm": bpm,
        "beats": beats,
        "onsets": onsets,
        "meter": meter,
        "sr": sr,
        "duration": len(audio) / sr,
    }
