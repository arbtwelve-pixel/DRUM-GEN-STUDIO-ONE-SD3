"""Onset-based beat tracker with refined odd-time / prog time-signature detection.

Supports common and extreme odd meters (5/4, 5/8, 7/4, 7/8, 9/4, 9/8, 11/4, 11/8, 13/8, 13/16,
15/16, 17/16, 19/16, 21/16, 23/16, 25/16, 27/16, 29/16, 31/16, 33/16, 35/16, 37/16, 39/16,
41/16, 43/16, 45/16, 47/16, 49/16, 51/16, 53/16, 55/16, 57/16, 59/16 + more).

Two-pass tempo estimation, adaptive onset threshold, multi-band novelty, coarse-to-fine phase,
strong odd-meter scoring bias with grouping awareness, half-tempo avoidance for metal chugs, group suggestions.
"""
from __future__ import annotations
from typing import Dict, List, Tuple, Optional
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


def _novelty(y: np.ndarray, sr: int, hop: int = 512) -> Tuple[np.ndarray, float]:
    """Multi-band spectral flux / energy novelty for guitar chugs and transients."""
    n_frames = max(1, len(y) // hop)
    # Simple multi-band: low (chugs), mid, high
    bands = [
        (0, 200),   # low
        (200, 2000),
        (2000, 8000),
    ]
    fluxes = []
    prev_spec = None
    for f in range(n_frames):
        start = f * hop
        end = min(start + hop * 2, len(y))
        frame = y[start:end]
        if len(frame) < 64:
            frame = np.pad(frame, (0, 64 - len(frame)))
        spec = np.abs(np.fft.rfft(frame * np.hanning(len(frame))))
        # Band energies
        freqs = np.fft.rfftfreq(len(frame), 1.0 / sr)
        band_e = []
        for lo, hi in bands:
            mask = (freqs >= lo) & (freqs < hi)
            band_e.append(np.mean(spec[mask]) if mask.any() else 0.0)
        if prev_spec is not None:
            flux = np.maximum(0, np.array(band_e) - prev_spec)
            # Weighted: higher weight on high-band for chugs/attacks
            w = np.array([0.26, 0.34, 0.62])  # slightly stronger high-band
            fluxes.append(np.dot(flux, w))
        else:
            fluxes.append(0.0)
        prev_spec = np.array(band_e)
    novelty = np.array(fluxes, dtype=np.float32)
    # Smooth slightly
    if len(novelty) > 3:
        novelty = np.convolve(novelty, np.array([0.15, 0.7, 0.15]), mode="same")
    frame_dt = hop / float(sr)
    return novelty, frame_dt


def _adaptive_threshold(novelty: np.ndarray, base: float = 0.0055) -> float:
    """Adaptive onset threshold based on median/MAD for denser chug detection."""
    if len(novelty) < 4:
        return base
    med = np.median(novelty)
    mad = np.median(np.abs(novelty - med)) + 1e-8
    return max(base, med + 1.7 * mad)


def _onsets(novelty: np.ndarray, frame_dt: float, thr: float) -> np.ndarray:
    """Peak-pick onsets with min distance."""
    peaks = []
    min_dist = max(1, int(0.042 / frame_dt))  # ~42ms min for tighter chugs
    for i in range(1, len(novelty) - 1):
        if novelty[i] > thr and novelty[i] >= novelty[i - 1] and novelty[i] > novelty[i + 1]:
            if not peaks or (i - peaks[-1]) >= min_dist:
                peaks.append(i)
    return np.array(peaks) * frame_dt


def _estimate_tempo(onsets: np.ndarray) -> float:
    """Two-pass tempo estimation with half-tempo avoidance for metal chugs."""
    if len(onsets) < 4:
        return 140.0
    ioi = np.diff(onsets)
    ioi = ioi[(ioi > 0.07) & (ioi < 1.3)]  # slightly wider plausible
    if len(ioi) < 3:
        return 140.0
    # Prefer median for robustness, then histogram peak
    med_period = float(np.median(ioi))
    bpm_med = 60.0 / med_period
    bins = np.arange(0.14, 0.85, 0.004)
    hist, edges = np.histogram(ioi, bins=bins)
    if hist.sum() == 0:
        bpm = bpm_med
    else:
        best_idx = np.argmax(hist)
        period = (edges[best_idx] + edges[best_idx + 1]) / 2.0
        bpm = 60.0 / period
        # Blend slightly with median
        bpm = 0.65 * bpm + 0.35 * bpm_med
    # Half-tempo avoidance: prefer metal range 110-190, avoid very slow if density high
    density = len(onsets) / max(1e-3, onsets[-1] - onsets[0])
    if bpm < 95 and density > 3.2:
        bpm *= 2
    if bpm > 210:
        bpm /= 2
    # Clamp and slight preference for common metal tempos
    bpm = float(np.clip(bpm, 70, 210))
    return bpm


def _score_meter(onsets: np.ndarray, bpm: float, num: int, den: int, phase: float = 0.0, groupings: Optional[List[int]] = None) -> float:
    """Score how well onsets align to a meter grid, with strong odd bias and grouping awareness."""
    if len(onsets) < 3:
        return 0.0
    beat_dur = 60.0 / bpm
    bar_dur = (num / float(den)) * 4.0 * beat_dur
    unit = bar_dur / float(num)
    scores = []
    group_starts = []
    if groupings and sum(groupings) == num:
        pos = 0.0
        for g in groupings:
            group_starts.append(pos)
            pos += g * unit
    for t in onsets:
        pos_in_bar = (t - phase) % bar_dur
        # Distance to nearest unit boundary
        dist = min(abs(pos_in_bar - k * unit) for k in range(num))
        base_sc = np.exp(-dist / (unit * 0.16))
        # Grouping bonus: closer to group starts is better
        if group_starts:
            gdist = min(abs(pos_in_bar - gs) for gs in group_starts)
            group_bonus = np.exp(-gdist / (unit * 0.22))
            base_sc = 0.72 * base_sc + 0.28 * group_bonus
        scores.append(base_sc)
    base = float(np.mean(scores)) if scores else 0.0
    # Odd-meter bias: stronger for larger odd numerators
    odd_bias = 1.0
    if num % 2 == 1 and num > 4:
        odd_bias = 1.38 + 0.045 * min(num, 25)
    if den in (8, 16):
        odd_bias *= 1.18
    return base * odd_bias * (0.82 + 0.18 * min(1.0, len(onsets) / 35.0))


def _suggest_groupings(num: int, den: int) -> List[List[int]]:
    """Common prog groupings for a meter."""
    candidates = []
    if num == 5:
        candidates = [[2, 3], [3, 2]]
    elif num == 7:
        candidates = [[2, 2, 3], [3, 2, 2], [2, 3, 2], [3, 4], [4, 3]]
    elif num == 9:
        candidates = [[2, 2, 2, 3], [3, 3, 3], [2, 3, 2, 2], [3, 2, 2, 2]]
    elif num == 11:
        candidates = [[2, 2, 3, 2, 2], [3, 3, 3, 2], [2, 3, 3, 3], [4, 3, 4]]
    elif num == 13:
        candidates = [[2, 2, 3, 2, 2, 2], [3, 3, 3, 2, 2], [2, 3, 2, 3, 3]]
    elif num == 15:
        candidates = [[3, 3, 3, 3, 3], [2, 2, 2, 3, 3, 3], [4, 4, 4, 3]]
    elif num == 17:
        candidates = [[2, 2, 3, 2, 2, 3, 3], [3, 3, 3, 3, 3, 2]]
    else:
        # Generic: prefer 2s and 3s summing to num
        groups = []
        rem = num
        while rem > 0:
            if rem >= 3 and (rem % 2 == 1 or rem > 4):
                groups.append(3)
                rem -= 3
            else:
                groups.append(2)
                rem -= 2
        candidates = [groups]
        # Also simple
        candidates.append([num])
    return candidates


def analyze(path: str) -> Dict:
    """Full analysis: BPM, beats, meter with groupings, confidence."""
    y, sr = _load_audio(path)
    duration = len(y) / float(sr)
    novelty, frame_dt = _novelty(y, sr)
    thr = _adaptive_threshold(novelty)
    onsets = _onsets(novelty, frame_dt, thr)
    if len(onsets) < 4:
        # Fallback
        return {
            "bpm": 140.0,
            "beats": [],
            "meter": {"numerator": 7, "denominator": 8, "confidence": 0.4, "groupings": [2, 2, 3]},
            "duration": duration,
            "onsets": onsets.tolist(),
        }
    bpm = _estimate_tempo(onsets)
    # Coarse-to-fine phase search + meter candidates
    candidates = [
        (5, 4), (5, 8), (7, 4), (7, 8), (9, 4), (9, 8), (11, 4), (11, 8),
        (13, 8), (13, 16), (15, 16), (17, 16), (19, 16), (21, 16), (23, 16),
        (25, 16), (27, 16), (29, 16), (31, 16), (33, 16), (35, 16), (37, 16),
        (39, 16), (41, 16), (43, 16), (45, 16), (47, 16), (49, 16), (51, 16),
        (53, 16), (55, 16), (57, 16), (59, 16), (4, 4), (3, 4), (6, 8),
    ]
    best_score = -1.0
    best_meter = (7, 8)
    best_phase = 0.0
    beat_dur = 60.0 / bpm
    # Coarse phase with provisional groupings
    for num, den in candidates:
        groups_list = _suggest_groupings(num, den)
        provisional = groups_list[0] if groups_list else [num]
        for phase in np.linspace(0, beat_dur * 0.45, 28):
            sc = _score_meter(onsets, bpm, num, den, phase, provisional)
            if sc > best_score:
                best_score = sc
                best_meter = (num, den)
                best_phase = phase
    # Fine refine around best
    num, den = best_meter
    groups_list = _suggest_groupings(num, den)
    provisional = groups_list[0] if groups_list else [num]
    for phase in np.linspace(best_phase - beat_dur * 0.07, best_phase + beat_dur * 0.07, 20):
        sc = _score_meter(onsets, bpm, num, den, phase, provisional)
        if sc > best_score:
            best_score = sc
            best_phase = phase
    groups_list = _suggest_groupings(num, den)
    groupings = groups_list[0] if groups_list else [num]
    conf = float(np.clip(best_score * 0.82, 0.2, 0.95))
    # Beats: projected grid
    beats = []
    t = best_phase
    while t < duration:
        beats.append(float(t))
        t += beat_dur
    return {
        "bpm": float(bpm),
        "beats": beats,
        "meter": {
            "numerator": num,
            "denominator": den,
            "confidence": conf,
            "groupings": groupings,
        },
        "duration": duration,
        "onsets": onsets.tolist(),
        "phase": float(best_phase),
    }


__all__ = ["analyze", "_suggest_groupings"]
