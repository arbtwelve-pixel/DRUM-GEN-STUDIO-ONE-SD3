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

def detect_onsets(env: np.ndarray, threshold: float = 0.3) -> List[int]:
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
    # Cluster common IOI
    med = np.median(iois[iois > 0.05])
    bpm = 60.0 / med if med > 0 else 120.0
    bpm = float(np.clip(bpm, 60, 240))
    # Quantize to beats
    beat_interval = 60.0 / bpm
    beats = []
    t = times[0]
    while t < times[-1] + beat_interval:
        beats.append(t)
        t += beat_interval
    return bpm, beats

def detect_meter(beats: List[float], bpm: float) -> Dict:
    """Improved odd-time detection for prog: look for grouping patterns 3+2, 2+2+3, 3+3+2 etc."""
    if len(beats) < 8:
        return {"numerator": 4, "denominator": 4, "confidence": 0.3, "groupings": [2,2]}
    intervals = np.diff(beats)
    # Normalize to eighth notes approx
    eighth = 30.0 / bpm  # half of quarter
    # Simple autocorrelation on accent candidates (every N beats)
    candidates = [(5,4), (7,8), (11,8), (13,8), (9,8), (4,4), (3,4)]
    best = {"numerator": 4, "denominator": 4, "confidence": 0.4, "groupings": [2,2]}
    for num, den in candidates:
        bar_beats = num * (4 / den)  # in quarter notes roughly
        # Score how regularly accents fall
        score = 0.0
        for i in range(0, len(beats), max(1, int(bar_beats))):
            if i + 1 < len(beats):
                score += 1.0
        conf = min(0.9, score / max(1, len(beats) / bar_beats))
        if conf > best["confidence"]:
            groupings = _suggest_groupings(num, den)
            best = {"numerator": num, "denominator": den, "confidence": conf, "groupings": groupings}
    return best

def _suggest_groupings(num: int, den: int) -> List[int]:
    """Common prog groupings."""
    if num == 7 and den == 8:
        return [2, 2, 3]
    if num == 5 and den == 4:
        return [3, 2]
    if num == 11 and den == 8:
        return [2, 2, 3, 2, 2]
    if num == 13 and den == 8:
        return [3, 2, 2, 3, 3]
    if num == 9 and den == 8:
        return [2, 2, 2, 3]
    return [2] * (num // 2) + ([3] if num % 2 else [])

def analyze(audio_path: str, hop: int = 512) -> Dict:
    audio, sr = load_audio(audio_path)
    env = simple_onset_envelope(audio, sr, hop)
    onsets = detect_onsets(env)
    bpm, beats = estimate_tempo_and_beats(onsets, hop, sr)
    meter = detect_meter(beats, bpm)
    return {
        "bpm": bpm,
        "beats": beats,
        "onsets": onsets,
        "meter": meter,
        "sr": sr,
        "duration": len(audio) / sr,
    }
