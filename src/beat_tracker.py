"""Onset-based beat tracker with refined odd-time / prog time-signature detection.

Supports common and extreme odd meters (5/4, 5/8, 7/4, 7/8, 9/4, 9/8, 11/4, 11/8,
13/8, 13/16, 15/16, 17/16, 19/16, 21/16, 23/16, 25/16, 27/16, 29/16, 31/16, 33/16,
35/16, 37/16, 39/16, 41/16 etc.) plus automatic grouping suggestions (2+2+3, 3+2+2, 4+3 etc.).

Uses multi-band energy-novelty onset detection with adaptive threshold and
distance-weighted group-start phase scoring biased toward odd prog meters.
Improved tempo estimation uses IOI histogram + novelty autocorrelation,
avoids half-tempo locks common on metal chugs. Enhanced for sparse/dense chug patterns
and better phase locking on group accents. Higher phase resolution and stronger extreme-odd bias.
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


def _multi_band_energy_onsets(y: np.ndarray, sr: int, hop: int = 512) -> Tuple[np.ndarray, np.ndarray]:
    """Multi-band energy novelty for better guitar/chug onset detection.
    Improved low/mid/high approximation with longer smooth for low, residual mid, and highpass diff for attack.
    """
    n_frames = max(1, (len(y) - hop) // hop)
    energy_low = np.zeros(n_frames, dtype=np.float32)
    energy_mid = np.zeros(n_frames, dtype=np.float32)
    energy_high = np.zeros(n_frames, dtype=np.float32)
    energy_full = np.zeros(n_frames, dtype=np.float32)
    for i in range(n_frames):
        start = i * hop
        frame = y[start:start + hop * 2]
        if len(frame) < 16:
            continue
        rms = np.sqrt(np.mean(frame ** 2) + 1e-12)
        energy_full[i] = rms
        # Better band split for guitar chugs
        smooth_long = np.convolve(frame, np.ones(13)/13, mode="same")
        energy_low[i] = np.sqrt(np.mean(smooth_long ** 2) + 1e-12)
        residual = frame - smooth_long
        smooth_mid = np.convolve(residual, np.ones(5)/5, mode="same")
        energy_mid[i] = np.sqrt(np.mean(smooth_mid ** 2) + 1e-12) * 1.3
        diff = np.diff(frame, prepend=frame[0])
        energy_high[i] = np.sqrt(np.mean(diff**2) + 1e-12) * 1.75

    novelty_full = np.maximum(0.0, np.diff(energy_full, prepend=energy_full[0]))
    novelty_low = np.maximum(0.0, np.diff(energy_low, prepend=energy_low[0]))
    novelty_mid = np.maximum(0.0, np.diff(energy_mid, prepend=energy_mid[0]))
    novelty_high = np.maximum(0.0, np.diff(energy_high, prepend=energy_high[0]))
    # Weighted: emphasize full + high for chug attacks, slight mid for body
    novelty = 0.25 * novelty_full + 0.06 * novelty_low + 0.18 * novelty_mid + 0.51 * novelty_high  # even higher high-band weight for chug attacks
    if len(novelty) > 8:
        for k in (3, 5):
            kernel = np.ones(k) / k
            novelty = np.convolve(novelty, kernel, mode="same")
    times = np.arange(len(novelty)) * (hop / float(sr))
    return times, novelty


def _adaptive_threshold(novelty: np.ndarray, base: float = 0.0058) -> np.ndarray:
    """Adaptive local threshold, tuned for sparse metal/prog onsets and denser chugs."""
    if len(novelty) < 8:
        return np.full_like(novelty, base)
    window = max(8, len(novelty) // 25)
    thr = np.zeros_like(novelty)
    for i in range(len(novelty)):
        lo = max(0, i - window)
        hi = min(len(novelty), i + window)
        local = novelty[lo:hi]
        thr[i] = max(base, np.mean(local) * 0.98 + np.std(local) * 0.32)
    return thr


def _detect_onsets(times: np.ndarray, novelty: np.ndarray, thr: np.ndarray, bpm_hint: float = 140.0) -> np.ndarray:
    peaks = []
    min_dist = max(0.012, 60.0 / (bpm_hint * 10.0))  # tighter for dense chugs / 16ths
    last = -999.0
    for i in range(1, len(novelty) - 1):
        if novelty[i] > thr[i] and novelty[i] >= novelty[i - 1] and novelty[i] >= novelty[i + 1]:
            t = times[i]
            if t - last >= min_dist:
                peaks.append(t)
                last = t
    return np.array(peaks, dtype=np.float64)


def _estimate_tempo(onsets: np.ndarray, novelty: Optional[np.ndarray] = None, times: Optional[np.ndarray] = None,
                    min_bpm: float = 50.0, max_bpm: float = 240.0) -> float:
    """IOI histogram + optional novelty autocorrelation, half/double check biased against half-tempo on dense metal onsets.
    Stronger preference for higher tempos typical in metal chug patterns.
    """
    if len(onsets) < 4:
        return 140.0
    ioi = np.diff(onsets)
    ioi = ioi[(ioi > 60.0 / max_bpm) & (ioi < 60.0 / min_bpm)]
    if len(ioi) < 2:
        return 140.0
    bpms = 60.0 / ioi
    hist, edges = np.histogram(bpms, bins=100, range=(min_bpm, max_bpm))
    peak_bin = np.argmax(hist)
    hist_peak = (edges[peak_bin] + edges[peak_bin + 1]) / 2.0
    median_bpm = float(np.median(bpms))
    candidate = float(hist_peak) if hist[peak_bin] >= max(2, len(bpms) * 0.06) else float(0.45 * hist_peak + 0.55 * median_bpm)

    # Autocorrelation refinement if novelty available
    if novelty is not None and times is not None and len(novelty) > 32:
        period_frames = int(round((60.0 / candidate) / (times[1] - times[0]) if len(times) > 1 else 10))
        if 4 < period_frames < len(novelty) // 2:
            acf = np.correlate(novelty - novelty.mean(), novelty - novelty.mean(), mode="full")
            acf = acf[len(acf)//2:]
            search = acf[max(2, period_frames//2):min(len(acf), period_frames*2)]
            if len(search) > 2:
                best_lag = np.argmax(search) + max(2, period_frames//2)
                acf_bpm = 60.0 / (best_lag * (times[1] - times[0]))
                if abs(acf_bpm - candidate) < 32 or abs(acf_bpm - candidate*2) < 25 or abs(acf_bpm - candidate/2) < 18:
                    candidate = float(0.55 * candidate + 0.45 * acf_bpm)

    # Half-tempo avoidance: prefer double if density supports metal chug rates
    density = len(onsets) / max(0.1, onsets[-1] - onsets[0])
    double_cand = candidate * 2.0
    if 80 <= double_cand <= 230 and density > 1.05:
        double_bin = min(len(hist) - 1, int((double_cand - min_bpm) / ((max_bpm - min_bpm) / 100)))
        if hist[double_bin] > 0 or density > 1.4 or abs(double_cand - median_bpm) < abs(candidate - median_bpm) * 0.6:
            candidate = double_cand
    # Prefer closer to common metal tempos if close
    if 120 <= candidate <= 180:
        pass
    elif 60 <= candidate <= 90 and density > 1.2:
        candidate *= 2.0
    return float(np.clip(candidate, min_bpm, max_bpm))


def _suggest_groupings(num: int, den: int) -> List[List[int]]:
    """Return plausible accent groupings for the meter. Expanded for more prog patterns."""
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
            41: [[4] * 9 + [5], [3] * 13 + [2]],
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
    Distance-weighted hits + IOI consistency + stronger odd/prog bias for extreme meters.
    Higher phase resolution and tighter window for precise lock.
    """
    if len(onsets) < 3:
        return 0.0
    bar_dur = (num / float(den)) * 4.0 * (60.0 / bpm)
    if bar_dur < 0.08 or bar_dur > 16.0:
        return 0.0
    group_offsets = []
    pos = 0.0
    unit = bar_dur / float(num)
    for g in groups:
        group_offsets.append(pos)
        pos += g * unit
    best = 0.0
    window = unit * 0.062  # tighter phase window for precise group-start lock
    phases = np.linspace(0, bar_dur, 640, endpoint=False)
    for phase_shift in phases:
        weighted_hits = 0.0
        for o in onsets:
            rel = (o - phase_shift) % bar_dur
            dists = []
            for go in group_offsets:
                d = abs(rel - go)
                d = min(d, bar_dur - d)
                dists.append(d)
            min_dist = min(dists) if dists else bar_dur
            if min_dist < window:
                weighted_hits += 1.0 - (min_dist / window) * 0.30
        score = weighted_hits / max(1, len(onsets))
        # IOI consistency bonus
        if len(onsets) > 5:
            ioi = np.diff(onsets)
            expected = [g * unit for g in groups]
            matches = 0
            for iv in ioi:
                if any(abs(iv - e) < unit * 0.22 for e in expected):
                    matches += 1
            score *= 1.0 + 0.55 * (matches / max(1, len(ioi)))
        # Stronger odd-meter and prog bias, especially extreme /16 and /8
        odd_bias = 2.35 if num % 2 == 1 else 1.0
        if den == 16 and num > 12:
            odd_bias *= 2.05
        if den == 8 and num in (5, 7, 9, 11, 13, 15):
            odd_bias *= 1.75
        if den == 4 and num in (5, 7, 9, 11):
            odd_bias *= 1.55
        if num % 2 == 0 and den == 4 and len(onsets) > 8:
            odd_bias *= 0.65
        best = max(best, score * odd_bias)
    return best


def _detect_meter(onsets: np.ndarray, bpm: float) -> Dict:
    """Search candidate meters and pick best-scoring with groupings. Expanded candidates."""
    candidates = [
        # /4 odds and common
        (5, 4), (7, 4), (9, 4), (11, 4), (13, 4), (4, 4), (3, 4), (6, 4), (2, 4),
        # /8
        (5, 8), (6, 8), (7, 8), (9, 8), (11, 8), (12, 8), (13, 8), (15, 8), (10, 8), (17, 8),
        # /16 extreme odd + common
        (5, 16), (7, 16), (11, 16), (13, 16), (15, 16), (17, 16), (19, 16), (21, 16), (23, 16),
        (25, 16), (27, 16), (29, 16), (31, 16), (33, 16), (35, 16), (37, 16), (39, 16), (41, 16),
        (43, 16), (45, 16), (47, 16), (49, 16), (51, 16), (53, 16),
    ]
    best_score = -1.0
    best = {"numerator": 7, "denominator": 8, "confidence": 0.4, "groupings": [2, 2, 3]}
    for num, den in candidates:
        groupings_list = _suggest_groupings(num, den)
        for groups in groupings_list[:8]:
            sc = _score_meter(onsets, bpm, num, den, groups)
            if sc > best_score:
                best_score = sc
                best = {
                    "numerator": num,
                    "denominator": den,
                    "confidence": float(min(0.99, sc * 1.08)),
                    "groupings": groups,
                }
    return best


def analyze(path: str, force_bpm: Optional[float] = None) -> Dict:
    """Full analysis: onsets, tempo, meter + groupings."""
    y, sr = _load_audio(path)
    duration = len(y) / float(sr)
    times, novelty = _multi_band_energy_onsets(y, sr)
    thr = _adaptive_threshold(novelty, base=0.0058)
    # Two-pass tempo for better min_dist
    rough_onsets = _detect_onsets(times, novelty, thr, 140.0)
    rough_bpm = force_bpm or _estimate_tempo(rough_onsets, novelty, times)
    onsets = _detect_onsets(times, novelty, thr, rough_bpm)
    bpm = force_bpm or _estimate_tempo(onsets, novelty, times)
    meter = _detect_meter(onsets, bpm)
    return {
        "bpm": float(bpm),
        "beats": onsets.tolist(),
        "meter": meter,
        "duration": float(duration),
        "onset_count": int(len(onsets)),
    }


__all__ = ["analyze", "_suggest_groupings"]
