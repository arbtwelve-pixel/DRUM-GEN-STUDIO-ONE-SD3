"""Beat tracker focused on prog/metal odd-time detection. Improved for complex meters and /16 accuracy."""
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
            # Stronger high-frequency emphasis via second difference approx spectral flux
            hp = np.diff(chunk, prepend=chunk[0])
            hp2 = np.diff(hp, prepend=hp[0])
            hf_energy = np.sqrt(np.mean(hp2 ** 2) + 1e-8)
            env[i] = 0.50 * energy + 0.50 * hf_energy
    diff = np.maximum(0, np.diff(env, prepend=env[0]))
    # Adaptive smoothing
    kernel = np.array([0.06, 0.18, 0.52, 0.18, 0.06])
    if len(diff) > 5:
        diff = np.convolve(diff, kernel, mode="same")
    return diff / (np.max(diff) + 1e-8)

def detect_onsets(env: np.ndarray, threshold: float = 0.10) -> List[int]:
    """Adaptive peak picking for denser metal onsets."""
    if len(env) < 8:
        return []
    med = np.median(env)
    thr = max(threshold, med * 1.6)
    peaks = []
    for i in range(5, len(env) - 5):
        if (env[i] > thr and
            env[i] > env[i-1] and env[i] >= env[i+1] and
            env[i] > env[i-2] * 0.65 and env[i] > env[i+2] * 0.65 and
            env[i] > env[i-4] * 0.50 and env[i] > env[i+4] * 0.50):
            peaks.append(i)
    return peaks

def estimate_tempo_and_beats(onsets: List[int], hop: int, sr: int, env: np.ndarray = None) -> Tuple[float, List[float]]:
    """Improved BPM via multi-scale IOI histogram + optional autocorrelation with stronger metal/prog range preference."""
    if len(onsets) < 4:
        return 140.0, []
    times = np.array(onsets) * hop / sr
    iois = np.diff(times)
    iois = iois[(iois > 0.015) & (iois < 1.2)]
    if len(iois) == 0:
        return 140.0, []
    short = iois[iois < 0.30]
    use = short if len(short) > 8 else iois
    hist, edges = np.histogram(use, bins=120, range=(0.018, 0.48))
    if len(hist) > 5:
        hist = np.convolve(hist, [0.05, 0.15, 0.60, 0.15, 0.05], mode="same")
    peak_idxs = np.argsort(hist)[-10:][::-1]
    candidates_bpm = []
    for pidx in peak_idxs:
        med = (edges[pidx] + edges[pidx + 1]) / 2.0
        bpm = 60.0 / med if med > 0 else 140.0
        candidates_bpm.append(bpm)
    # Optional autocorrelation boost if env provided
    if env is not None and len(env) > 50:
        max_lag = min(len(env) // 2, int(sr / hop * 0.6))
        ac = np.correlate(env - np.mean(env), env - np.mean(env), mode="full")
        ac = ac[len(ac)//2:len(ac)//2 + max_lag]
        if len(ac) > 10:
            ac_peaks = np.argsort(ac)[-6:][::-1]
            for lag in ac_peaks:
                if lag > 2:
                    period_sec = lag * hop / sr
                    if 0.18 < period_sec < 1.4:
                        ac_bpm = 60.0 / period_sec
                        candidates_bpm.append(ac_bpm)
    best_bpm = 140.0
    best_score = -1.0
    for bpm in candidates_bpm:
        for mult in (1, 2, 0.5, 1.5, 0.75, 4/3, 3/2, 0.66, 5/4, 5/3):
            adj = bpm * mult
            if 60 <= adj <= 220:
                # Stronger preference for common metal/prog tempos (90-180)
                score = 1.6 - abs(adj - 145) / 70.0
                if 90 <= adj <= 185:
                    score += 0.55
                if 110 <= adj <= 170:
                    score += 0.30
                if score > best_score:
                    best_score = score
                    best_bpm = adj
    bpm = float(np.clip(best_bpm, 60, 230))
    beat_interval = 60.0 / bpm
    beats = []
    t = times[0]
    while t < times[-1] + beat_interval * 0.6:
        beats.append(float(t))
        t += beat_interval
    return bpm, beats

def detect_meter(beats: List[float], bpm: float, onsets_times: Optional[List[float]] = None,
                 onset_strengths: Optional[List[float]] = None) -> Dict:
    """Further improved odd-time detection with weighted accent scoring, finer phase, density fit, and more candidates."""
    if len(beats) < 6 or not onsets_times or len(onsets_times) < 5:
        return {"numerator": 4, "denominator": 4, "confidence": 0.3, "groupings": [2, 2, 2, 2]}
    candidates = [
        (4, 4), (3, 4), (5, 4), (7, 4), (2, 4), (6, 4), (9, 4), (12, 8), (8, 4),
        (5, 8), (6, 8), (7, 8), (9, 8), (11, 8), (13, 8), (15, 8), (17, 8), (10, 8), (14, 8), (8, 8),
        (7, 16), (9, 16), (11, 16), (13, 16), (15, 16), (19, 16), (21, 16), (17, 16), (5, 16), (23, 16),
        (25, 16), (27, 16), (31, 16), (11, 4), (13, 4), (15, 4),
    ]
    best = {"numerator": 4, "denominator": 4, "confidence": 0.15, "groupings": [2, 2, 2, 2]}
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
        if bar_sec < 0.20 or bar_sec > 12.0:
            continue
        best_phase_score = 0.0
        n_bars_est = max(1, int(span / bar_sec))
        group_offsets = []
        acc = 0
        for g in groupings:
            group_offsets.append(acc)
            acc += g
        # Finer phase search covering full bar + slight sub-eighth
        phase_steps = max(16, min(64, num_eighths * 5))
        for phase in range(phase_steps):
            phase_offset = (phase / phase_steps) * bar_sec
            score = 0.0
            match_count = 0
            for b in range(min(n_bars_est, 40)):
                bar_start = onset_arr[0] + phase_offset + b * bar_sec
                for go in group_offsets:
                    expected = bar_start + go * eighth
                    dists = np.abs(onset_arr - expected)
                    mask = dists < eighth * 0.25
                    if np.any(mask):
                        near_str = np.max(strengths[mask])
                        score += min(4.5, near_str * 2.2)
                        match_count += 1
                    else:
                        score -= 0.70  # stronger penalty for missing group-start accent
            # Bonus for high match ratio
            match_ratio = match_count / max(1, min(n_bars_est, 40) * len(group_offsets))
            score += match_ratio * 3.0
            best_phase_score = max(best_phase_score, score)
        density_bonus = min(2.2, len(onset_arr) / max(1.0, n_bars_est * 2.2))
        common_bonus = 0.25 if (num, den) in [(7, 8), (5, 4), (7, 4), (11, 8), (9, 8), (5, 8), (13, 8), (15, 16), (13, 16), (14, 8), (15, 8), (23, 16)] else 0.0
        conf = min(0.99, 0.05 + best_phase_score / max(5.5, n_bars_est * len(groupings) * 0.35) + density_bonus * 0.28 + common_bonus)
        if conf > best["confidence"]:
            best = {
                "numerator": num,
                "denominator": den,
                "confidence": conf,
                "groupings": groupings,
            }
    return best

def _suggest_groupings(num: int, den: int) -> List[int]:
    """Common prog groupings in eighth-note units. Always sums to correct eighths-per-bar. Fixed for /16."""
    # Eighths per bar exactly
    target = int(round(num * 8.0 / den))
    if den == 16:
        target = max(1, (num + 1) // 2)  # better approx for 16ths to eighths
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
            14: [2, 2, 3, 2, 2, 3],
            8: [2, 2, 2, 2],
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
        elif num == 8:
            g = [2] * 8
        elif num == 11:
            g = [2, 2, 3, 2, 2]
        elif num == 13:
            g = [3, 2, 2, 3, 3]
        elif num == 15:
            g = [4, 4, 4, 3]
        else:
            g = [2] * (num * 2)
    elif den == 16:
        # Better mappings for common 16th meters, in eighths
        mapping16 = {
            7: [2, 2],   # ~3.5 → 4
            9: [2, 2, 1],
            11: [2, 2, 1, 1],  # ~5.5
            13: [3, 2, 2],
            15: [2, 2, 2, 1],  # 7.5
            17: [2, 2, 2, 2, 1],
            5: [2, 1],
            19: [2, 2, 2, 2, 1, 1],
            21: [3, 2, 2, 2, 1, 1],
            23: [3, 2, 2, 2, 2, 1],
            25: [3, 2, 2, 2, 2, 2],
            27: [3, 3, 2, 2, 2, 2],
            31: [4, 3, 3, 2, 2, 2],
        }
        g = mapping16.get(num, [2] * (target // 2) + ([1] if target % 2 else []))
    else:
        g = [2] * (target // 2)
    # Force exact sum robustly
    while sum(g) < target:
        g.append(2)
    while sum(g) > target and g:
        last = g.pop()
        if sum(g) + 1 == target:
            g.append(1)
            break
        elif sum(g) + 3 == target:
            g.append(3)
            break
    if sum(g) < target:
        g.append(target - sum(g))
    return g or [2, 2]

def analyze(audio_path: str, hop: int = 512) -> Dict:
    audio, sr = load_audio(audio_path)
    env = simple_onset_envelope(audio, sr, hop)
    onsets = detect_onsets(env)
    bpm, beats = estimate_tempo_and_beats(onsets, hop, sr, env)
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
