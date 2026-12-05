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

def detect_onsets(env: np.ndarray, threshold: float = 0.18) -> List[int]:
    peaks = []
    for i in range(2, len(env) - 2):
        if (env[i] > threshold and
            env[i] > env[i-1] and env[i] >= env[i+1] and
            env[i] > env[i-2] * 0.65 and env[i] > env[i+2] * 0.65):
            peaks.append(i)
    return peaks

def estimate_tempo_and_beats(onsets: List[int], hop: int, sr: int) -> Tuple[float, List[float]]:
    """Improved BPM via IOI histogram clustering around common metal/prog ranges."""
    if len(onsets) < 4:
        return 140.0, []
    times = np.array(onsets) * hop / sr
    iois = np.diff(times)
    iois = iois[(iois > 0.030) & (iois < 1.2)]
    if len(iois) == 0:
        return 140.0, []
    # Prefer short IOIs for pulse (eighths/sixteenths)
    short = iois[iois < 0.40]
    use = short if len(short) > 4 else iois
    hist, edges = np.histogram(use, bins=32, range=(0.045, 0.42))
    # Smooth histogram lightly
    if len(hist) > 3:
        hist = np.convolve(hist, [0.25, 0.5, 0.25], mode="same")
    peak_bin = np.argmax(hist)
    med = (edges[peak_bin] + edges[peak_bin + 1]) / 2.0
    bpm = 60.0 / med if med > 0 else 140.0
    # Snap to plausible double/half / triple
    if bpm > 220:
        bpm /= 2
    elif bpm < 70:
        bpm *= 2
    elif 90 < bpm < 110:
        # Prefer common double-time feel
        bpm = bpm  # keep
    bpm = float(np.clip(bpm, 68, 220))
    beat_interval = 60.0 / bpm
    beats = []
    t = times[0]
    while t < times[-1] + beat_interval * 0.5:
        beats.append(float(t))
        t += beat_interval
    return bpm, beats

def detect_meter(beats: List[float], bpm: float, onsets_times: Optional[List[float]] = None) -> Dict:
    """Improved odd-time detection: score candidate meters by accent alignment on group starts + density fit.
    Includes limited phase offset search for better bar alignment.
    """
    if len(beats) < 6 or not onsets_times or len(onsets_times) < 4:
        return {"numerator": 4, "denominator": 4, "confidence": 0.3, "groupings": [2, 2, 2, 2]}
    candidates = [
        (4, 4), (3, 4), (5, 4), (7, 4), (2, 4),
        (5, 8), (6, 8), (7, 8), (9, 8), (11, 8), (13, 8), (15, 8), (17, 8),
        (7, 16), (9, 16), (11, 16), (13, 16), (15, 16), (19, 16),
    ]
    best = {"numerator": 4, "denominator": 4, "confidence": 0.28, "groupings": [2, 2, 2, 2]}
    eighth = 30.0 / bpm
    onset_arr = np.array(onsets_times)
    span = onset_arr[-1] - onset_arr[0]
    for num, den in candidates:
        groupings = _suggest_groupings(num, den)
        num_eighths = sum(groupings)
        if num_eighths <= 0:
            continue
        bar_sec = num_eighths * eighth
        if bar_sec < 0.4 or bar_sec > 8.0:
            continue
        # Phase search: try a few offsets within first bar
        best_phase_score = 0.0
        n_bars_est = max(1, int(span / bar_sec))
        group_offsets = []
        acc = 0
        for g in groupings:
            group_offsets.append(acc)
            acc += g
        phase_steps = max(1, min(6, num_eighths // 2))
        for phase in range(phase_steps):
            phase_offset = (phase * eighth * 0.5)
            score = 0.0
            for b in range(min(n_bars_est, 20)):
                bar_start = onset_arr[0] + phase_offset + b * bar_sec
                for go in group_offsets:
                    expected = bar_start + go * eighth
                    # Count onsets near expected accent (tight window)
                    near = np.sum(np.abs(onset_arr - expected) < eighth * 0.35)
                    score += min(2.2, near * 1.0)
            best_phase_score = max(best_phase_score, score)
        # Density bonus + preference for common prog meters
        density_bonus = min(1.0, len(onset_arr) / max(1.0, n_bars_est * 2.2))
        common_bonus = 0.06 if (num, den) in [(7, 8), (5, 4), (7, 4), (11, 8), (9, 8), (5, 8)] else 0.0
        conf = min(0.97, 0.15 + best_phase_score / max(6.0, n_bars_est * len(groupings) * 0.50) + density_bonus * 0.18 + common_bonus)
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
            17: [4, 4, 4, 5],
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
        elif num == 2:
            g = [2, 2]
        else:
            g = [2] * (num * 2)
    elif den == 16:
        # Prefer half-resolution grouping then expand
        half_num = max(1, (num + 1) // 2)
        g = _suggest_groupings(half_num, 8)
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
