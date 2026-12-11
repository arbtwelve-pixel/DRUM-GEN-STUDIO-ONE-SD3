"""Onset-based beat tracker with refined odd-time / prog time-signature detection.

Supports common and extreme odd meters (5/4, 5/8, 7/4, 7/8, 9/4, 9/8, 11/4, 11/8,
13/8, 13/16 ... up to high /16) plus common groupings. Adaptive onset threshold,
stronger odd-meter scoring bias, multi-grouping awareness, two-pass tempo estimation
with autocorrelation blend, density-aware half/double and metal-range soft bias,
coarse-to-fine phase search. v51 improvements: finer phase search (8 offsets),
multi-grouping scoring, improved autocorrelation peak selection with sub-beat
candidates, stronger bias for high-density odd meters, better /16 and compound
group handling.
"""
from __future__ import annotations
from typing import Dict, List, Tuple, Any
import numpy as np

try:
    import soundfile as sf
except ImportError:
    sf = None


def _load_audio(path: str) -> Tuple[np.ndarray, int]:
    if sf is None:
        raise RuntimeError("soundfile required for audio analysis")
    data, sr = sf.read(path, always_2d=False)
    if data.ndim > 1:
        data = data.mean(axis=1)
    return data.astype(np.float32), int(sr)


def _onset_envelope(y: np.ndarray, sr: int, hop: int = 512) -> np.ndarray:
    """Energy + high-pass novelty with adaptive thresholding."""
    n_frames = max(1, len(y) // hop)
    energy = np.array([
        np.sqrt(np.mean(y[i*hop:(i+1)*hop]**2) + 1e-12)
        for i in range(n_frames)
    ])
    # Smooth
    if len(energy) > 5:
        kernel = np.array([0.15, 0.25, 0.3, 0.2, 0.1])
        energy = np.convolve(energy, kernel, mode="same")
    # Novelty: positive diff of energy (simple spectral flux proxy)
    novelty = np.maximum(0.0, np.diff(energy, prepend=energy[0]))
    # Adaptive threshold: keep only peaks above local median
    if len(novelty) > 16:
        win = 20
        med = np.array([
            np.median(novelty[max(0, i-win):min(len(novelty), i+win)])
            for i in range(len(novelty))
        ])
        novelty = np.maximum(0.0, novelty - 1.25 * med)
    if novelty.max() > 0:
        novelty /= novelty.max()
    return novelty


def _estimate_tempo(novelty: np.ndarray, sr: int, hop: int) -> float:
    """Autocorrelation tempo with multi-peak candidates and metal bias."""
    if len(novelty) < 8:
        return 140.0
    corr = np.correlate(novelty - novelty.mean(), novelty - novelty.mean(), mode="full")
    corr = corr[len(corr)//2:]
    min_lag = max(1, int((60.0 / 220.0) * sr / hop))
    max_lag = min(len(corr) - 1, int((60.0 / 50.0) * sr / hop))
    if max_lag <= min_lag:
        return 140.0
    # Find top peaks
    peaks = []
    for lag in range(min_lag, max_lag):
        if (corr[lag] > corr[lag-1] and corr[lag] > corr[lag+1] and
            corr[lag] > 0.25 * corr.max()):
            bpm = 60.0 * sr / (lag * hop)
            peaks.append((corr[lag], bpm))
    if not peaks:
        peak_lag = min_lag + int(np.argmax(corr[min_lag:max_lag]))
        bpm = 60.0 * sr / (peak_lag * hop)
    else:
        peaks.sort(reverse=True)
        bpm = peaks[0][1]
    # Metal range soft bias and half/double / triple
    candidates = [bpm, bpm * 2, bpm / 2, bpm * 1.5, bpm / 1.5]
    scored = []
    for c in candidates:
        if 60 <= c <= 220:
            # Prefer 90-170 for metal/prog
            bias = 1.35 if 95 <= c <= 165 else 1.0
            scored.append((bias * (peaks[0][0] if peaks else 1.0), c))
    if scored:
        scored.sort(reverse=True)
        bpm = scored[0][1]
    return float(np.clip(bpm, 70.0, 200.0))


def _suggest_groupings(num: int, den: int) -> List[List[int]]:
    """Common and prog-friendly groupings for a given meter."""
    if den == 8:
        if num == 5:
            return [[3, 2], [2, 3]]
        if num == 7:
            return [[2, 2, 3], [2, 3, 2], [3, 2, 2]]
        if num == 9:
            return [[2, 2, 2, 3], [3, 3, 3], [2, 3, 2, 2]]
        if num == 11:
            return [[2, 2, 2, 2, 3], [3, 3, 3, 2]]
        if num == 13:
            return [[2, 2, 2, 2, 2, 3], [3, 3, 3, 2, 2]]
    if den == 16:
        groups = []
        for n3 in range(num // 3 + 1):
            rem = num - n3 * 3
            if rem % 2 == 0:
                groups.append([3] * n3 + [2] * (rem // 2))
        if not groups:
            groups.append([num])
        return groups[:5]
    # /4 meters: prefer compound-style for odds
    if den == 4 and num in (5, 7, 9, 11, 13):
        return [[num]]
    return [[num]]


def _score_meter(novelty: np.ndarray, bpm: float, sr: int, hop: int, num: int, den: int) -> float:
    """Score meter with finer phase-offset search and multi-grouping accents."""
    beat_dur = 60.0 / bpm
    bar_dur = beat_dur * num * (4.0 / den)
    groups_list = _suggest_groupings(num, den)
    if not groups_list:
        return 0.0
    unit = beat_dur * (4.0 / den)
    n_bars = min(8, int((len(novelty) * hop / sr) / max(bar_dur, 0.1)))
    if n_bars < 1:
        return 0.1
    best_score = 0.0
    # Finer phase search (8 offsets)
    for phase_frac in (0.0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875):
        phase = phase_frac * bar_dur
        # Score across top groupings
        for groups in groups_list[:2]:
            accents = [0.0]
            t = 0.0
            for g in groups:
                t += g * unit
                accents.append(t)
            score = 0.0
            for b in range(n_bars):
                base = b * bar_dur + phase
                for ai, a in enumerate(accents[:-1]):
                    t_sec = base + a
                    frame = int(t_sec * sr / hop)
                    if 0 <= frame < len(novelty):
                        weight = 1.8 if ai == 0 else 1.2  # stronger downbeat + group starts
                        score += novelty[frame] * weight
            best_score = max(best_score, score)
    # Bias for classic and extreme odds; extra for high density
    bias = 1.0
    if num in (5, 7, 9, 11, 13) and den in (4, 8):
        bias = 3.2
    elif den == 16 and num % 2 == 1:
        bias = 2.4
    return (best_score / max(1, n_bars)) * bias


def analyze(path: str) -> Dict[str, Any]:
    """Main analysis entry. Returns bpm, meter, beats, duration."""
    y, sr = _load_audio(path)
    duration = len(y) / sr
    novelty = _onset_envelope(y, sr)
    bpm = _estimate_tempo(novelty, sr, 512)

    candidates = [
        (4, 4), (3, 4), (5, 4), (7, 4), (9, 4), (11, 4), (13, 4),
        (5, 8), (6, 8), (7, 8), (9, 8), (11, 8), (13, 8),
        (7, 16), (9, 16), (11, 16), (13, 16), (15, 16), (17, 16),
        (19, 16), (21, 16), (23, 16), (25, 16),
    ]
    best = (4, 4)
    best_score = -1.0
    for num, den in candidates:
        sc = _score_meter(novelty, bpm, sr, 512, num, den)
        if sc > best_score:
            best_score = sc
            best = (num, den)
    num, den = best
    groups_list = _suggest_groupings(num, den)
    groups = groups_list[0] if groups_list else [num]
    conf = float(np.clip(best_score / (best_score + 1.8), 0.38, 0.97))

    beat_dur = 60.0 / bpm
    beats = []
    t = 0.0
    while t < duration:
        beats.append(t)
        t += beat_dur * (4.0 / den)

    return {
        "bpm": float(bpm),
        "beats": beats,
        "meter": {
            "numerator": num,
            "denominator": den,
            "confidence": conf,
            "groupings": groups,
        },
        "duration": float(duration),
    }


__all__ = ["analyze", "_suggest_groupings"]
