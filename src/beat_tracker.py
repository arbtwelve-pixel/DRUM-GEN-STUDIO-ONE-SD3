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
        return np.zeros(44100 * 8, dtype=np.float32), 44100

def simple_onset_envelope(audio: np.ndarray, sr: int, hop: int = 512) -> np.ndarray:
    """Energy + spectral-flux-like onset envelope (no librosa required)."""
    frame = hop * 2
    n = max(1, len(audio) // hop)
    env = np.zeros(n)
    for i in range(n):
        start = i * hop
        end = min(start + frame, len(audio))
        if end > start:
            env[i] = np.sqrt(np.mean(audio[start:end] ** 2) + 1e-8)
    # Emphasize onsets with half-wave rectified difference + smoothing
    diff = np.maximum(0, np.diff(env, prepend=env[0]))
    # Light smoothing
    kernel = np.array([0.2, 0.6, 0.2])
    if len(diff) > 3:
        diff = np.convolve(diff, kernel, mode="same")
    return diff / (np.max(diff) + 1e-8)

def detect_onsets(env: np.ndarray, threshold: float = 0.22) -> List[int]:
    peaks = []
    for i in range(2, len(env) - 2):
        if (env[i] > threshold and
            env[i] > env[i-1] and env[i] >= env[i+1] and
            env[i] > env[i-2] * 0.7 and env[i] > env[i+2] * 0.7):
            peaks.append(i)
    return peaks

def estimate_tempo_and_beats(onsets: List[int], hop: int, sr: int) -> Tuple[float, List[float]]:
    """Improved BPM via IOI histogram clustering around common metal/prog ranges."""
    if len(onsets) < 4:
        return 140.0, []
    times = np.array(onsets) * hop / sr
    iois = np.diff(times)
    iois = iois[(iois > 0.035) & (iois < 1.0)]
    if len(iois) == 0:
        return 140.0, []
    # Histogram on short IOIs (prefer eighth/sixteenth pulse)
    short = iois[iois < 0.35]
    use = short if len(short) > 3 else iois
    hist, edges = np.histogram(use, bins=24, range=(0.05, 0.4))
    peak_bin = np.argmax(hist)
    med = (edges[peak_bin] + edges[peak_bin + 1]) / 2.0
    bpm = 60.0 / med if med > 0 else 140.0
    # Snap to plausible double/half
    if bpm > 210:
        bpm /= 2
    elif bpm < 75:
        bpm *= 2
    bpm = float(np.clip(bpm, 70, 210))
    beat_interval = 60.0 / bpm
    beats = []
    t = times[0]
    while t < times[-1] + beat_interval * 0.5:
        beats.append(float(t))
        t += beat_interval
    return bpm, beats

def detect_meter(beats: List[float], bpm: float, onsets_times: Optional[List[float]] = None) -> Dict:
    """Improved odd-time detection: score candidate meters by accent alignment on group starts + density fit."""
    if len(beats) < 6 or not onsets_times or len(onsets_times) < 4:
        return {"numerator": 4, "denominator": 4, "confidence": 0.3, "groupings": [2, 2, 2, 2]}
    candidates = [
        (4, 4), (3, 4), (5, 4), (7, 4),
        (5, 8), (6, 8), (7, 8), (9, 8), (11, 8), (13, 8), (15, 8),
        (7, 16), (9, 16), (11, 16), (13, 16), (15, 16),
    ]
    best = {"numerator": 4, "denominator": 4, "confidence": 0.32, "groupings": [2, 2, 2, 2]}
    eighth = 30.0 / bpm
    onset_arr = np.array(onsets_times)
    for num, den in candidates:
        groupings = _suggest_groupings(num, den)
        num_eighths = sum(groupings)
        if num_eighths <= 0:
            continue
        bar_sec = num_eighths * eighth
        # Score accent fit on group-start positions across several bars
        score = 0.0
        n_bars = max(1, int((onset_arr[-1] - onset_arr[0]) / bar_sec))
        group_offsets = []
        acc = 0
        for g in groupings:
            group_offsets.append(acc)
            acc += g
        for b in range(min(n_bars, 16)):
            bar_start = onset_arr[0] + b * bar_sec
            for go in group_offsets:
                expected = bar_start + go * eighth
                # Count onsets near expected accent
                near = np.sum(np.abs(onset_arr - expected) < eighth * 0.4)
                score += min(2.0, near * 0.9)
                # Bonus for stronger density match
        # Penalize very long bars with low onset density
        density_bonus = min(1.0, len(onset_arr) / max(1, n_bars * 2.5))
        conf = min(0.96, 0.18 + score / max(5.0, n_bars * len(groupings) * 0.55) + density_bonus * 0.15)
        if conf > best["confidence"]:
            best = {
                "numerator": num,
                "denominator": den,
                "confidence": conf,
                "groupings": groupings,
            }
    return best

def _suggest_groupings(num: int, den: int) -> List[int]:
    """Common prog groupings in eighth-note units. Always sums to correct eighths-per-bar."""
    target = int(round(num * 8.0 / den))
    if target <= 0:
        return [2, 2]
    if den == 8:
        mapping = {
            5: [2, 3],
            6: [3, 3],
            7: [2, 2, 3],
            9: [2, 2, 2, 3],
            11: [2, 2, 3, 2, 2],
            13: [3, 2, 2, 3, 3],
            15: [4, 4, 4, 3],
        }
        g = mapping.get(num, [2] * (num // 2) + ([3] if num % 2 else []))
    elif den == 4:
        if num == 4:
            g = [2, 2, 2, 2]
        elif num == 5:
            g = [3, 2, 3, 2]
        elif num == 7:
            g = [2, 2, 3, 2, 2, 3]
        elif num == 3:
            g = [2, 2, 2]
        else:
            g = [2] * (num * 2)
    elif den == 16:
        # Prefer half-resolution grouping then expand
        half_num = max(1, num // 2)
        g = _suggest_groupings(half_num, 8)
        # Scale roughly to sixteenths (double most groups)
        g = [x * 2 for x in g]
    else:
        g = [2] * (target // 2)
    # Force exact sum
    while sum(g) < target:
        g.append(2)
    while sum(g) > target and g:
        last = g.pop()
        if sum(g) + 1 == target:
            g.append(1)
            break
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
