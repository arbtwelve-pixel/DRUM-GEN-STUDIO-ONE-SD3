"""Beat tracker focused on prog/metal odd-time detection. Further improved for complex meters."""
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
    """Improved energy + high-frequency emphasis onset envelope with adaptive smoothing."""
    frame = hop * 2
    n = max(1, len(audio) // hop)
    env = np.zeros(n)
    for i in range(n):
        start = i * hop
        end = min(start + frame, len(audio))
        if end > start:
            chunk = audio[start:end]
            energy = np.sqrt(np.mean(chunk ** 2) + 1e-8)
            hp = np.diff(chunk, prepend=chunk[0])
            hf_energy = np.sqrt(np.mean(hp ** 2) + 1e-8)
            env[i] = 0.60 * energy + 0.40 * hf_energy
    diff = np.maximum(0, np.diff(env, prepend=env[0]))
    # Stronger smoothing for stability in dense metal
    kernel = np.array([0.1, 0.25, 0.3, 0.25, 0.1])
    if len(diff) > 5:
        diff = np.convolve(diff, kernel, mode="same")
    return diff / (np.max(diff) + 1e-8)

def detect_onsets(env: np.ndarray, threshold: float = 0.14) -> List[int]:
    peaks = []
    for i in range(4, len(env) - 4):
        if (env[i] > threshold and
            env[i] > env[i-1] and env[i] >= env[i+1] and
            env[i] > env[i-2] * 0.65 and env[i] > env[i+2] * 0.65 and
            env[i] > env[i-3] * 0.5 and env[i] > env[i+3] * 0.5):
            peaks.append(i)
    return peaks

def estimate_tempo_and_beats(onsets: List[int], hop: int, sr: int) -> Tuple[float, List[float]]:
    """Improved BPM via multi-scale IOI histogram with stronger metal/prog range preference."""
    if len(onsets) < 4:
        return 140.0, []
    times = np.array(onsets) * hop / sr
    iois = np.diff(times)
    iois = iois[(iois > 0.020) & (iois < 1.2)]
    if len(iois) == 0:
        return 140.0, []
    short = iois[iois < 0.30]
    use = short if len(short) > 8 else iois
    hist, edges = np.histogram(use, bins=64, range=(0.030, 0.40))
    if len(hist) > 5:
        hist = np.convolve(hist, [0.15, 0.35, 0.35, 0.15], mode="same")
    peak_idxs = np.argsort(hist)[-5:][::-1]
    candidates_bpm = []
    for pidx in peak_idxs:
        med = (edges[pidx] + edges[pidx + 1]) / 2.0
        bpm = 60.0 / med if med > 0 else 140.0
        candidates_bpm.append(bpm)
    best_bpm = 140.0
    best_score = -1.0
    for bpm in candidates_bpm:
        for mult in (1, 2, 0.5, 1.5, 0.75):
            adj = bpm * mult
            if 65 <= adj <= 210:
                # Stronger preference for common metal/prog tempos (90-180)
                score = 1.2 - abs(adj - 145) / 80.0
                if 100 <= adj <= 170:
                    score += 0.3
                if score > best_score:
                    best_score = score
                    best_bpm = adj
    bpm = float(np.clip(best_bpm, 65, 220))
    beat_interval = 60.0 / bpm
    beats = []
    t = times[0]
    while t < times[-1] + beat_interval * 0.6:
        beats.append(float(t))
        t += beat_interval
    return bpm, beats

def detect_meter(beats: List[float], bpm: float, onsets_times: Optional[List[float]] = None,
                 onset_strengths: Optional[List[float]] = None) -> Dict:
    """Further improved odd-time detection with weighted accent scoring, finer phase, and density fit."""
    if len(beats) < 6 or not onsets_times or len(onsets_times) < 5:
        return {"numerator": 4, "denominator": 4, "confidence": 0.3, "groupings": [2, 2, 2, 2]}
    candidates = [
        (4, 4), (3, 4), (5, 4), (7, 4), (2, 4), (6, 4), (9, 4),
        (5, 8), (6, 8), (7, 8), (9, 8), (11, 8), (13, 8), (15, 8), (17, 8), (10, 8),
        (7, 16), (9, 16), (11, 16), (13, 16), (15, 16), (19, 16), (21, 16), (17, 16),
    ]
    best = {"numerator": 4, "denominator": 4, "confidence": 0.22, "groupings": [2, 2, 2, 2]}
    eighth = 30.0 / bpm
    onset_arr = np.array(onsets_times)
    strengths = np.array(onset_strengths) if onset_strengths is not None else np.ones_like(onset_arr)
    span = onset_arr[-1] - onset_arr[0]
    for num, den in candidates:
        groupings = _suggest_groupings(num, den)
        num_eighths = sum(groupings)
        if num_eighths <= 0:
            continue
        bar_sec = num_eighths * eighth
        if bar_sec < 0.28 or bar_sec > 10.0:
            continue
        best_phase_score = 0.0
        n_bars_est = max(1, int(span / bar_sec))
        group_offsets = []
        acc = 0
        for g in groupings:
            group_offsets.append(acc)
            acc += g
        # Finer phase search covering full bar
        phase_steps = max(8, min(24, num_eighths * 2))
        for phase in range(phase_steps):
            phase_offset = (phase / phase_steps) * bar_sec
            score = 0.0
            for b in range(min(n_bars_est, 20)):
                bar_start = onset_arr[0] + phase_offset + b * bar_sec
                for go in group_offsets:
                    expected = bar_start + go * eighth
                    dists = np.abs(onset_arr - expected)
                    mask = dists < eighth * 0.35
                    if np.any(mask):
                        near_str = np.max(strengths[mask])
                        score += min(3.2, near_str * 1.6)
                    else:
                        score -= 0.4  # penalty for missing group-start accent
            best_phase_score = max(best_phase_score, score)
        density_bonus = min(1.5, len(onset_arr) / max(1.0, n_bars_est * 3.0))
        common_bonus = 0.12 if (num, den) in [(7, 8), (5, 4), (7, 4), (11, 8), (9, 8), (5, 8), (13, 8), (15, 16)] else 0.0
        conf = min(0.97, 0.10 + best_phase_score / max(6.0, n_bars_est * len(groupings) * 0.5) + density_bonus * 0.18 + common_bonus)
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
            10: [2, 2, 3, 3],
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
        elif num == 6:
            g = [3, 3, 3, 3]
        elif num == 9:
            g = [2, 2, 2, 3, 2, 2, 2, 3, 2]
        elif num == 2:
            g = [2, 2]
        else:
            g = [2] * (num * 2)
    elif den == 16:
        # Groupings in eighths (half the 16th count)
        half = max(1, (num + 1) // 2)
        g = _suggest_groupings(half, 8)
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
    onset_strengths = [float(env[o]) for o in onsets]
    meter = detect_meter(beats, bpm, onset_times, onset_strengths)
    return {
        "bpm": bpm,
        "beats": beats,
        "onsets": onsets,
        "meter": meter,
        "sr": sr,
        "duration": len(audio) / sr,
    }
