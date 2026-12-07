"""Onset-based beat tracker with refined odd-time / prog time-signature detection.

Supports common and extreme odd meters (5/4, 5/8, 7/4, 7/8, 9/4, 9/8, 11/4, 11/8,
13/8, 13/16, 15/16, 17/16, 19/16, 21/16, 23/16, 25/16, 27/16, 29/16, 31/16, 33/16,
35/16, 37/16, 39/16 etc.) plus automatic grouping suggestions (2+2+3, 3+2+2, 4+3 etc.).

Uses energy-novelty onset detection with adaptive threshold and distance-weighted
group-start phase scoring biased toward odd prog meters. Improved tempo estimation
avoids half-tempo locks common on metal chugs.
"""
from __future__ import annotations
from typing import Dict, List, Tuple, Optional
import numpy as np

try:
    import soundfile as sf
except ImportError:
    sf = None  # type: ignore


def _load_audio(path: str) -> Tuple[np.ndarray, int]:
    if sf is None:
        raise RuntimeError("soundfile is required for audio analysis")
    data, sr = sf.read(path, always_2d=False)
    if data.ndim > 1:
        data = data.mean(axis=1)
    return data.astype(np.float32), int(sr)


def _energy_onsets(y: np.ndarray, sr: int, hop: int = 512) -> Tuple[np.ndarray, np.ndarray]:
    """Energy novelty function with light multi-scale smoothing."""
    n_frames = max(1, (len(y) - hop) // hop)
    energy = np.zeros(n_frames, dtype=np.float32)
    for i in range(n_frames):
        start = i * hop
        frame = y[start:start + hop * 2]
        energy[i] = np.sqrt(np.mean(frame ** 2) + 1e-12)
    novelty = np.maximum(0.0, np.diff(energy, prepend=energy[0]))
    # Multi-scale smooth for robustness on chug/prog
    if len(novelty) > 8:
        for k in (3, 5):
            kernel = np.ones(k) / k
            novelty = np.convolve(novelty, kernel, mode="same")
    times = np.arange(len(novelty)) * (hop / float(sr))
    return times, novelty


def _adaptive_threshold(novelty: np.ndarray, base: float = 0.018) -> np.ndarray:
    """Adaptive local threshold, tuned lower for sparse metal/prog onsets."""
    if len(novelty) < 8:
        return np.full_like(novelty, base)
    window = max(12, len(novelty) // 30)
    thr = np.zeros_like(novelty)
    for i in range(len(novelty)):
        lo = max(0, i - window)
        hi = min(len(novelty), i + window)
        local = novelty[lo:hi]
        thr[i] = max(base, np.mean(local) * 1.04 + np.std(local) * 0.30)
    return thr


def _detect_onsets(times: np.ndarray, novelty: np.ndarray, thr: np.ndarray, bpm_hint: float = 140.0) -> np.ndarray:
    peaks = []
    min_dist = max(0.032, 60.0 / (bpm_hint * 5.0))  # tighter to catch chugs, avoid doubles
    last = -999.0
    for i in range(1, len(novelty) - 1):
        if novelty[i] > thr[i] and novelty[i] >= novelty[i - 1] and novelty[i] >= novelty[i + 1]:
            t = times[i]
            if t - last >= min_dist:
                peaks.append(t)
                last = t
    return np.array(peaks, dtype=np.float64)


def _estimate_tempo(onsets: np.ndarray, min_bpm: float = 55.0, max_bpm: float = 220.0) -> float:
    """Histogram + median with half/double tempo check biased against half-tempo on dense metal onsets."""
    if len(onsets) < 4:
        return 140.0
    ioi = np.diff(onsets)
    ioi = ioi[(ioi > 60.0 / max_bpm) & (ioi < 60.0 / min_bpm)]
    if len(ioi) < 2:
        return 140.0
    bpms = 60.0 / ioi
    hist, edges = np.histogram(bpms, bins=60, range=(min_bpm, max_bpm))
    peak_bin = np.argmax(hist)
    hist_peak = (edges[peak_bin] + edges[peak_bin + 1]) / 2.0
    median_bpm = float(np.median(bpms))
    candidate = float(hist_peak) if hist[peak_bin] >= max(2, len(bpms) * 0.12) else float(0.65 * hist_peak + 0.35 * median_bpm)

    # Half-tempo avoidance: prefer double if density supports metal chug rates
    density = len(onsets) / max(0.1, onsets[-1] - onsets[0])
    double_cand = candidate * 2.0
    half_cand = candidate / 2.0
    if 90 <= double_cand <= 210 and density > 1.8:
        # Prefer higher tempo when onsets are dense (typical prog/metal chugs)
        double_bin = min(len(hist) - 1, int((double_cand - min_bpm) / ((max_bpm - min_bpm) / 60)))
        if hist[double_bin] > 1 or density > 2.5 or abs(double_cand - median_bpm) < abs(candidate - median_bpm) * 0.8:
            candidate = double_cand
    if half_cand < 75 and candidate > 110 and density > 1.5:
        candidate = candidate  # explicitly keep higher
    return float(np.clip(candidate, min_bpm, max_bpm))


def _suggest_groupings(num: int, den: int) -> List[List[int]]:
    """Return plausible accent groupings for the meter."""
    if den == 4:
        candidates = {
            5: [[3, 2], [2, 3]],
            7: [[4, 3], [3, 4], [2, 2, 3]],
            9: [[3, 3, 3], [2, 2, 2, 3], [4, 5]],
            11: [[3, 3, 3, 2], [4, 4, 3], [2, 2, 2, 2, 3]],
        }
        return candidates.get(num, [[num]])
    if den == 8:
        candidates = {
            5: [[3, 2], [2, 3]],
            7: [[2, 2, 3], [3, 2, 2], [2, 3, 2]],
            9: [[2, 2, 2, 3], [3, 3, 3], [2, 3, 2, 2]],
            11: [[3, 3, 3, 2], [2, 2, 2, 2, 3], [3, 2, 3, 3]],
            13: [[3, 3, 3, 4], [4, 3, 3, 3], [2, 2, 2, 2, 2, 3]],
            15: [[3, 3, 3, 3, 3], [4, 4, 4, 3]],
            6: [[3, 3], [2, 2, 2]],
            12: [[3, 3, 3, 3], [2, 2, 2, 2, 2, 2]],
        }
        return candidates.get(num, [[num]])
    if den == 16:
        base = []
        if num % 4 == 0:
            base.append([4] * (num // 4))
        if num % 3 == 0:
            base.append([3] * (num // 3))
        for a in range(1, num // 2 + 1):
            for b in (2, 3, 4):
                if a * b == num:
                    base.append([b] * a)
        fav = {
            13: [[3, 3, 3, 4], [4, 3, 3, 3], [3, 2, 3, 2, 3]],
            15: [[4, 4, 4, 3], [3, 3, 3, 3, 3]],
            17: [[4, 4, 4, 5], [3, 3, 3, 4, 4]],
            19: [[4, 4, 4, 4, 3]],
            21: [[3] * 7],
            23: [[4, 4, 4, 4, 4, 3]],
            25: [[4, 4, 4, 4, 4, 5]],
            27: [[3] * 9],
            29: [[4, 4, 4, 4, 4, 4, 5]],
            31: [[4] * 7 + [3]],
            33: [[3] * 11],
            35: [[4] * 8 + [3]],
            37: [[4] * 8 + [5]],
            39: [[4] * 9 + [3], [3] * 13],
        }
        if num in fav:
            base.extend(fav[num])
        seen = set()
        out = []
        for g in base:
            t = tuple(g)
            if t not in seen and sum(g) == num:
                seen.add(t)
                out.append(g)
        return out or [[num]]
    return [[num]]


def _score_meter(onsets: np.ndarray, bpm: float, num: int, den: int, groups: List[int]) -> float:
    """Score how well onsets lock to group-start accents for this meter.
    Distance-weighted hits + stronger odd/prog bias for extreme meters.
    """
    if len(onsets) < 3:
        return 0.0
    bar_dur = (num / float(den)) * 4.0 * (60.0 / bpm)
    if bar_dur < 0.12 or bar_dur > 12.0:
        return 0.0
    group_offsets = []
    pos = 0.0
    unit = bar_dur / float(num)
    for g in groups:
        group_offsets.append(pos)
        pos += g * unit
    best = 0.0
    window = unit * 0.28  # tighter for prog lock
    phases = np.linspace(0, bar_dur, 64, endpoint=False)  # higher resolution
    for phase_shift in phases:
        weighted_hits = 0.0
        for o in onsets:
            rel = (o - phase_shift) % bar_dur
            # Proper circular distance to nearest group start
            dists = []
            for go in group_offsets:
                d = abs(rel - go)
                d = min(d, bar_dur - d)
                dists.append(d)
            min_dist = min(dists) if dists else bar_dur
            if min_dist < window:
                weighted_hits += 1.0 - (min_dist / window) * 0.45
        score = weighted_hits / max(1, len(onsets))
        # Stronger odd-meter and prog bias, especially extreme /16 and /8
        odd_bias = 1.42 if num % 2 == 1 else 1.0
        if den == 16 and num > 12:
            odd_bias *= 1.25
        if den == 8 and num in (5, 7, 9, 11, 13, 15):
            odd_bias *= 1.16
        if den == 4 and num in (5, 7, 9, 11):
            odd_bias *= 1.12
        # Slight bias against pure even on dense odd-feeling onsets
        if num % 2 == 0 and den == 4 and len(onsets) > 8:
            odd_bias *= 0.92
        best = max(best, score * odd_bias)
    return best


def _detect_meter(onsets: np.ndarray, bpm: float) -> Dict:
    """Search candidate meters and pick best-scoring with groupings."""
    candidates = [
        # /4 odds and common
        (5, 4), (7, 4), (9, 4), (11, 4), (4, 4), (3, 4), (6, 4),
        # /8
        (5, 8), (6, 8), (7, 8), (9, 8), (11, 8), (12, 8), (13, 8), (15, 8), (10, 8),
        # /16 extreme odd + common
        (5, 16), (7, 16), (11, 16), (13, 16), (15, 16), (17, 16), (19, 16), (21, 16), (23, 16),
        (25, 16), (27, 16), (29, 16), (31, 16), (33, 16), (35, 16), (37, 16), (39, 16),
    ]
    best_score = -1.0
    best = {"numerator": 7, "denominator": 8, "confidence": 0.4, "groupings": [2, 2, 3]}
    for num, den in candidates:
        groupings_list = _suggest_groupings(num, den)
        for groups in groupings_list[:6]:
            sc = _score_meter(onsets, bpm, num, den, groups)
            if sc > best_score:
                best_score = sc
                best = {
                    "numerator": num,
                    "denominator": den,
                    "confidence": float(min(0.99, sc * 1.05)),
                    "groupings": groups,
                }
    return best


def analyze(path: str, force_bpm: Optional[float] = None) -> Dict:
    """Full analysis: onsets, tempo, meter + groupings."""
    y, sr = _load_audio(path)
    duration = len(y) / float(sr)
    times, novelty = _energy_onsets(y, sr)
    thr = _adaptive_threshold(novelty, base=0.018)
    # Two-pass tempo for better min_dist
    rough_onsets = _detect_onsets(times, novelty, thr, 140.0)
    rough_bpm = force_bpm or _estimate_tempo(rough_onsets)
    onsets = _detect_onsets(times, novelty, thr, rough_bpm)
    bpm = force_bpm or _estimate_tempo(onsets)
    meter = _detect_meter(onsets, bpm)
    return {
        "bpm": float(bpm),
        "beats": onsets.tolist(),
        "meter": meter,
        "duration": float(duration),
        "onset_count": int(len(onsets)),
    }


__all__ = ["analyze", "_suggest_groupings"]
