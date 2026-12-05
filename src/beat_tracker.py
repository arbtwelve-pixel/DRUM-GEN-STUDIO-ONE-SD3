"""Beat tracker focused on prog/metal odd-time detection. Improved for complex meters."""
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
    """Improved energy + high-frequency emphasis onset envelope."""
    frame = hop * 2
    n = max(1, len(audio) // hop)
    env = np.zeros(n)
    for i in range(n):
        start = i * hop
        end = min(start + frame, len(audio))
        if end > start:
            chunk = audio[start:end]
            # Energy + simple high-pass emphasis for attacks
            energy = np.sqrt(np.mean(chunk ** 2) + 1e-8)
            # Approximate spectral flux via differenced high-passed energy
            hp = np.diff(chunk, prepend=chunk[0])
            hf_energy = np.sqrt(np.mean(hp ** 2) + 1e-8)
            env[i] = 0.65 * energy + 0.35 * hf_energy
    # Half-wave rectified difference + stronger smoothing for stability
    diff = np.maximum(0, np.diff(env, prepend=env[0]))
    kernel = np.array([0.15, 0.35, 0.35, 0.15])
    if len(diff) > 4:
        diff = np.convolve(diff, kernel, mode="same")
    return diff / (np.max(diff) + 1e-8)

def detect_onsets(env: np.ndarray, threshold: float = 0.16) -> List[int]:
    peaks = []
    for i in range(3, len(env) - 3):
        if (env[i] > threshold and
            env[i] > env[i-1] and env[i] >= env[i+1] and
            env[i] > env[i-2] * 0.7 and env[i] > env[i+2] * 0.7 and
            env[i] > env[i-3] * 0.55):
            peaks.append(i)
    return peaks

def estimate_tempo_and_beats(onsets: List[int], hop: int, sr: int) -> Tuple[float, List[float]]:
    """Improved BPM via multi-scale IOI histogram with preference for metal/prog ranges."""
    if len(onsets) < 4:
        return 140.0, []
    times = np.array(onsets) * hop / sr
    iois = np.diff(times)
    iois = iois[(iois > 0.025) & (iois < 1.5)]
    if len(iois) == 0:
        return 140.0, []
    # Prefer short IOIs (16ths/8ths)
    short = iois[iois < 0.35]
    use = short if len(short) > 5 else iois
    hist, edges = np.histogram(use, bins=48, range=(0.040, 0.45))
    if len(hist) > 5:
        hist = np.convolve(hist, [0.2, 0.6, 0.2], mode="same")
    # Find top peaks
    peak_idxs = np.argsort(hist)[-3:][::-1]
    candidates_bpm = []
    for pidx in peak_idxs:
        med = (edges[pidx] + edges[pidx + 1]) / 2.0
        bpm = 60.0 / med if med > 0 else 140.0
        candidates_bpm.append(bpm)
    # Prefer values in 80-180 after doubling/halving
    best_bpm = 140.0
    best_score = -1
    for bpm in candidates_bpm:
        for mult in (1, 2, 0.5):
            adj = bpm * mult
            if 70 <= adj <= 200:
                # Prefer common metal tempos
                score = 1.0 - abs(adj - 140) / 100
                if score > best_score:
                    best_score = score
                    best_bpm = adj
    bpm = float(np.clip(best_bpm, 68, 220))
    beat_interval = 60.0 / bpm
    beats = []
    t = times[0]
    while t < times[-1] + beat_interval * 0.5:
        beats.append(float(t))
        t += beat_interval
    return bpm, beats

def detect_meter(beats: List[float], bpm: float, onsets_times: Optional[List[float]] = None,
                 onset_strengths: Optional[List[float]] = None) -> Dict:
    """Improved odd-time detection with weighted accent scoring and finer phase search."""
    if len(beats) < 6 or not onsets_times or len(onsets_times) < 4:
        return {"numerator": 4, "denominator": 4, "confidence": 0.3, "groupings": [2, 2, 2, 2]}
    candidates = [
        (4, 4), (3, 4), (5, 4), (7, 4), (2, 4), (6, 4),
        (5, 8), (6, 8), (7, 8), (9, 8), (11, 8), (13, 8), (15, 8), (17, 8),
        (7, 16), (9, 16), (11, 16), (13, 16), (15, 16), (19, 16), (21, 16),
    ]
    best = {"numerator": 4, "denominator": 4, "confidence": 0.25, "groupings": [2, 2, 2, 2]}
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
        if bar_sec < 0.35 or bar_sec > 9.0:
            continue
        best_phase_score = 0.0
        n_bars_est = max(1, int(span / bar_sec))
        group_offsets = []
        acc = 0
        for g in groupings:
            group_offsets.append(acc)
            acc += g
        # Finer phase search
        phase_steps = max(2, min(12, num_eighths))
        for phase in range(phase_steps):
            phase_offset = (phase * eighth / max(1, phase_steps // 2))
            score = 0.0
            for b in range(min(n_bars_est, 24)):
                bar_start = onset_arr[0] + phase_offset + b * bar_sec
                for go in group_offsets:
                    expected = bar_start + go * eighth
                    # Weighted by nearby onset strength
                    dists = np.abs(onset_arr - expected)
                    mask = dists < eighth * 0.4
                    if np.any(mask):
                        near_str = np.max(strengths[mask])
                        score += min(2.8, near_str * 1.4)
            best_phase_score = max(best_phase_score, score)
        density_bonus = min(1.2, len(onset_arr) / max(1.0, n_bars_est * 2.5))
        common_bonus = 0.08 if (num, den) in [(7, 8), (5, 4), (7, 4), (11, 8), (9, 8), (5, 8), (13, 8)] else 0.0
        conf = min(0.98, 0.12 + best_phase_score / max(8.0, n_bars_est * len(groupings) * 0.45) + density_bonus * 0.15 + common_bonus)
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
        elif num == 6:
            g = [3, 3, 3, 3]
        elif num == 2:
            g = [2, 2]
        else:
            g = [2] * (num * 2)
    elif den == 16:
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
