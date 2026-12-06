"""Onset-based beat tracker with refined odd-time / prog time-signature detection.

Supports common and extreme odd meters (5/8, 7/8, 9/8, 11/8, 13/16, 15/16,
17/16, 19/16, 21/16, 23/16, 25/16, 27/16, 29/16, 31/16, 33/16, 35/16, 37/16
and more) plus automatic grouping suggestions (2+2+3, 3+2+2, 4+3, etc.).

Falls back to energy envelope if no high-quality onset library is present.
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
    """Simple spectral flux / energy novelty function."""
    # Frame energy
    n_frames = max(1, (len(y) - hop) // hop)
    energy = np.zeros(n_frames, dtype=np.float32)
    for i in range(n_frames):
        start = i * hop
        frame = y[start:start + hop * 2]  # overlap a bit
        energy[i] = np.sqrt(np.mean(frame ** 2) + 1e-12)
    # Novelty: positive derivative
    novelty = np.maximum(0.0, np.diff(energy, prepend=energy[0]))
    # Smooth lightly
    if len(novelty) > 5:
        kernel = np.ones(5) / 5.0
        novelty = np.convolve(novelty, kernel, mode="same")
    times = np.arange(len(novelty)) * (hop / float(sr))
    return times, novelty


def _adaptive_threshold(novelty: np.ndarray, base: float = 0.035) -> np.ndarray:
    """Adaptive local threshold, lowered for sparse chug/prog onsets."""
    if len(novelty) < 8:
        return np.full_like(novelty, base)
    window = max(8, len(novelty) // 32)
    thr = np.zeros_like(novelty)
    for i in range(len(novelty)):
        lo = max(0, i - window)
        hi = min(len(novelty), i + window)
        local = novelty[lo:hi]
        thr[i] = max(base, np.mean(local) * 1.15 + np.std(local) * 0.4)
    return thr


def _detect_onsets(times: np.ndarray, novelty: np.ndarray, thr: np.ndarray) -> np.ndarray:
    peaks = []
    min_dist = 0.04  # ~25 Hz max
    last = -999.0
    for i in range(1, len(novelty) - 1):
        if novelty[i] > thr[i] and novelty[i] >= novelty[i - 1] and novelty[i] >= novelty[i + 1]:
            t = times[i]
            if t - last >= min_dist:
                peaks.append(t)
                last = t
    return np.array(peaks, dtype=np.float64)


def _estimate_tempo(onsets: np.ndarray, min_bpm: float = 60.0, max_bpm: float = 220.0) -> float:
    if len(onsets) < 4:
        return 140.0
    ioi = np.diff(onsets)
    ioi = ioi[(ioi > 60.0 / max_bpm) & (ioi < 60.0 / min_bpm)]
    if len(ioi) < 2:
        return 140.0
    # Histogram of IOI → BPM
    bpms = 60.0 / ioi
    hist, edges = np.histogram(bpms, bins=40, range=(min_bpm, max_bpm))
    peak_bin = np.argmax(hist)
    return float((edges[peak_bin] + edges[peak_bin + 1]) / 2.0)


def _suggest_groupings(num: int, den: int) -> List[List[int]]:
    """Return plausible accent groupings for the meter."""
    if den == 8:
        candidates = {
            5: [[3, 2], [2, 3]],
            7: [[2, 2, 3], [3, 2, 2], [2, 3, 2]],
            9: [[2, 2, 2, 3], [3, 3, 3], [2, 3, 2, 2]],
            11: [[3, 3, 3, 2], [2, 2, 2, 2, 3], [3, 2, 3, 3]],
        }
        return candidates.get(num, [[num]])
    if den == 16:
        # Prefer 4-based or 3-based groups that sum to num
        base = []
        # Common: 4+4+... remainder
        if num % 4 == 0:
            base.append([4] * (num // 4))
        if num % 3 == 0:
            base.append([3] * (num // 3))
        # Mixed 3+2 etc.
        for a in range(1, num // 2 + 1):
            for b in (2, 3, 4):
                if a * b == num:
                    base.append([b] * a)
        # Specific odd favorites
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
        }
        if num in fav:
            base.extend(fav[num])
        # Dedup
        seen = set()
        out = []
        for g in base:
            t = tuple(g)
            if t not in seen and sum(g) == num:
                seen.add(t)
                out.append(g)
        return out or [[num]]
    # /4
    return [[4] * (num // 4)] if num % 4 == 0 else [[num]]


def _score_meter(onsets: np.ndarray, bpm: float, num: int, den: int, groups: List[int]) -> float:
    """Score how well onsets lock to group-start accents for this meter."""
    if len(onsets) < 3:
        return 0.0
    bar_dur = (num / float(den)) * 4.0 * (60.0 / bpm)
    if bar_dur < 0.2 or bar_dur > 8.0:
        return 0.0
    # Expected group-start times relative to phase
    group_offsets = []
    pos = 0.0
    unit = bar_dur / float(num)
    for g in groups:
        group_offsets.append(pos)
        pos += g * unit
    # Try a few phases
    best = 0.0
    window = unit * 0.35
    for phase_shift in np.linspace(0, bar_dur, 12, endpoint=False):
        hits = 0
        for o in onsets:
            rel = (o - phase_shift) % bar_dur
            for go in group_offsets:
                if abs(rel - go) < window or abs(rel - go + bar_dur) < window:
                    hits += 1
                    break
        score = hits / max(1, len(onsets))
        # Bias toward odd meters and common prog groupings
        odd_bias = 1.15 if num % 2 == 1 else 1.0
        if den == 16 and num > 12:
            odd_bias *= 1.05
        best = max(best, score * odd_bias)
    return best


def _detect_meter(onsets: np.ndarray, bpm: float) -> Dict:
    """Search candidate meters and pick best-scoring with groupings."""
    candidates = [
        # /8
        (5, 8), (7, 8), (9, 8), (11, 8),
        # /16 extreme odd
        (13, 16), (15, 16), (17, 16), (19, 16), (21, 16), (23, 16),
        (25, 16), (27, 16), (29, 16), (31, 16), (33, 16), (35, 16), (37, 16),
        # common
        (4, 4), (3, 4), (6, 8), (12, 8),
    ]
    best_score = -1.0
    best = {"numerator": 7, "denominator": 8, "confidence": 0.4, "groupings": [2, 2, 3]}
    for num, den in candidates:
        groupings_list = _suggest_groupings(num, den)
        for groups in groupings_list[:3]:  # top few
            sc = _score_meter(onsets, bpm, num, den, groups)
            if sc > best_score:
                best_score = sc
                best = {
                    "numerator": num,
                    "denominator": den,
                    "confidence": float(min(0.95, sc)),
                    "groupings": groups,
                }
    return best


def analyze(path: str, force_bpm: Optional[float] = None) -> Dict:
    """Full analysis: onsets, tempo, meter + groupings."""
    y, sr = _load_audio(path)
    duration = len(y) / float(sr)
    times, novelty = _energy_onsets(y, sr)
    thr = _adaptive_threshold(novelty, base=0.032)
    onsets = _detect_onsets(times, novelty, thr)
    bpm = force_bpm or _estimate_tempo(onsets)
    meter = _detect_meter(onsets, bpm)
    return {
        "bpm": float(bpm),
        "beats": onsets.tolist(),
        "meter": meter,
        "duration": float(duration),
        "onset_count": int(len(onsets)),
    }


# Expose for main.py
__all__ = ["analyze", "_suggest_groupings"]
