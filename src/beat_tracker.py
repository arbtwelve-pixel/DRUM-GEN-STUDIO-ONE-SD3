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
    """Improved BPM from inter-onset intervals; cluster around common metal/prog ranges."""
    if len(onsets) < 4:
        return 140.0, []
    times = np.array(onsets) * hop / sr
    iois = np.diff(times)
    iois = iois[(iois > 0.04) & (iois < 1.2)]  # plausible note intervals
    if len(iois) == 0:
        return 140.0, []
    # Prefer median of shorter IOIs (eighths or sixteenths common in metal)
    short = iois[iois < 0.4]
    med = np.median(short if len(short) > 2 else iois)
    bpm = 60.0 / med if med > 0 else 140.0
    # Snap to plausible double/half if outside range
    if bpm > 220:
        bpm /= 2
    elif bpm < 70:
        bpm *= 2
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
    """Improved odd-time detection for prog: score candidate meters by accent regularity on group starts."""
    if len(beats) < 6 or not onsets_times:
        return {"numerator": 4, "denominator": 4, "confidence": 0.3, "groupings": [2, 2, 2, 2]}
    candidates = [
        (4, 4), (3, 4), (5, 4), (7, 8), (5, 8), (9, 8), (11, 8), (13, 8),
        (7, 4), (11, 16), (13, 16), (15, 16), (6, 8), (15, 8)
    ]
    best = {"numerator": 4, "denominator": 4, "confidence": 0.35, "groupings": [2, 2, 2, 2]}
    eighth = 30.0 / bpm
    for num, den in candidates:
        groupings = _suggest_groupings(num, den)
        num_eighths = sum(groupings)
        bar_sec = num_eighths * eighth
        # Score accent fit: stronger onsets near expected group-start positions across bars
        score = 0.0
        n_bars = max(1, int((onsets_times[-1] - onsets_times[0]) / bar_sec))
        group_offsets = []
        acc = 0
        for g in groupings:
            group_offsets.append(acc)
            acc += g
        for b in range(min(n_bars, 12)):
            bar_start = onsets_times[0] + b * bar_sec
            for go in group_offsets:
                expected = bar_start + go * eighth
                near = sum(1 for ot in onsets_times if abs(ot - expected) < eighth * 0.45)
                score += min(1.5, near * 0.8)
        conf = min(0.95, 0.2 + score / max(4.0, n_bars * len(groupings) * 0.6))
        if conf > best["confidence"]:
            best = {"numerator": num, "denominator": den, "confidence": conf, "groupings": groupings}
    return best

def _suggest_groupings(num: int, den: int) -> List[int]:
    """Common prog groupings in eighth-note units. Always sums to correct eighths-per-bar."""
    # Eighths per bar = num * 8 / den
    target = int(round(num * 8.0 / den))
    if den == 8:
        mapping = {
            5: [2, 3],
            7: [2, 2, 3],
            9: [2, 2, 2, 3],
            11: [2, 2, 3, 2, 2],
            13: [3, 2, 2, 3, 3],
            15: [4, 4, 4, 3],
            6: [3, 3],
        }
        g = mapping.get(num, [2] * (num // 2) + ([3] if num % 2 else []))
    elif den == 4:
        # Map to eighths (twice the quarters)
        if num == 4:
            g = [2, 2, 2, 2]
        elif num == 5:
            g = [3, 2, 3, 2]  # or [2, 3, 2, 3]
        elif num == 7:
            g = [2, 2, 3, 2, 2, 3]
        elif num == 3:
            g = [2, 2, 2]
        else:
            g = [2] * (num * 2)
    elif den == 16:
        # Half the sixteenths roughly
        g = _suggest_groupings(num // 2 if num % 2 == 0 else num, 8)
    else:
        g = [2] * (target // 2)
    # Ensure sum matches target
    if sum(g) != target and target > 0:
        # Pad or trim simply
        while sum(g) < target:
            g.append(2)
        while sum(g) > target and g:
            g.pop()
        if sum(g) < target:
            g.append(target - sum(g))
    return g or [2, 2]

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
