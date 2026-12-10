"""Onset-based beat tracker with refined odd-time / prog time-signature detection.

Supports common and extreme odd meters (5/4, 5/8, 7/4, 7/8, 9/4, 9/8, 11/4, 11/8, 13/8, 13/16,
15/16, 17/16, 19/16, 21/16, 23/16, 25/16, 27/16, 29/16, 31/16, 33/16, 35/16, 37/16, 39/16,
41/16, 43/16, 45/16, 47/16, 49/16, 51/16, 53/16, 55/16, 57/16, 59/16, 61/16, 63/16, 65/16 + more).

Two-pass tempo estimation with autocorrelation blend on novelty, adaptive onset threshold,
multi-band novelty with refined high/low-band weights for denser chugs, higher-res coarse-to-fine phase,
stronger odd-meter scoring bias with multi-grouping awareness, classic odds boost, and distance weighting.
Enhanced for denser chug detection, complex groupings, and extreme odd meters with improved density-aware penalties. Stronger group-start clustering bonus, higher-resolution phase search (240/220), multi-scale IOI clustering for meter, refined classic odd boost (2.68), tighter adaptive threshold, and improved polymetric density handling. v47.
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
    """Multi-band spectral flux / energy novelty for guitar chugs and transients.
    Refined weights for denser metal chug + pick attack.
    """
    n_frames = max(1, len(y) // hop)
    # Bands tuned for guitar: low chug, mid body, high attack/transient
    bands = [
        (40, 180),    # low chugs (slightly wider)
        (180, 700),
        (700, 2200),
        (2200, 6000),
        (6000, 14000),  # extra high for pick attack
    ]
    fluxes = []
    prev_spec = None
    for f in range(n_frames):
        start = f * hop
        end = min(start + hop * 2, len(y))
        frame = y[start:end]
        if len(frame) < 64:
            frame = np.pad(frame, (0, 64 - len(frame)))
        win = np.hanning(len(frame))
        spec = np.abs(np.fft.rfft(frame * win))
        freqs = np.fft.rfftfreq(len(frame), 1.0 / sr)
        band_e = []
        for lo, hi in bands:
            mask = (freqs >= lo) & (freqs < hi)
            band_e.append(np.mean(spec[mask]) if mask.any() else 0.0)
        if prev_spec is not None:
            flux = np.maximum(0, np.array(band_e) - prev_spec)
            # Refined: stronger low/high for denser chug/attack, balanced mid
            w = np.array([0.92, 0.05, 0.08, 1.05, 0.96])
            fluxes.append(np.dot(flux, w))
        else:
            fluxes.append(0.0)
        prev_spec = np.array(band_e)
    novelty = np.array(fluxes, dtype=np.float32)
    # Light smoothing
    if len(novelty) > 5:
        novelty = np.convolve(novelty, np.array([0.05, 0.15, 0.60, 0.15, 0.05]), mode="same")
    frame_dt = hop / float(sr)
    return novelty, frame_dt


def _adaptive_threshold(novelty: np.ndarray, base: float = 0.0016) -> float:
    """Adaptive onset threshold based on median/MAD for denser chug detection."""
    if len(novelty) < 4:
        return base
    med = np.median(novelty)
    mad = np.median(np.abs(novelty - med)) + 1e-8
    return max(base, med + 1.48 * mad)


def _onsets(novelty: np.ndarray, frame_dt: float, thr: float, bpm_hint: float = 140.0) -> np.ndarray:
    """Peak-pick onsets with tempo-aware min distance."""
    peaks = []
    # Min distance ~ half of typical 16th at metal tempo, tighter for chugs
    min_sec = max(0.011, 60.0 / (bpm_hint * 8.0) * 0.38)
    min_dist = max(1, int(min_sec / frame_dt))
    for i in range(1, len(novelty) - 1):
        if novelty[i] > thr and novelty[i] >= novelty[i - 1] and novelty[i] > novelty[i + 1]:
            if not peaks or (i - peaks[-1]) >= min_dist:
                peaks.append(i)
    return np.array(peaks) * frame_dt


def _autocorr_tempo(novelty: np.ndarray, frame_dt: float) -> float:
    """Autocorrelation on novelty for secondary tempo estimate."""
    if len(novelty) < 32:
        return 140.0
    # Normalize
    n = novelty - np.mean(novelty)
    if np.std(n) < 1e-6:
        return 140.0
    corr = np.correlate(n, n, mode="full")
    corr = corr[len(corr)//2:]
    # Look for peaks in plausible range (60-230 BPM)
    min_lag = int(60.0 / 230.0 / frame_dt)
    max_lag = int(60.0 / 60.0 / frame_dt)
    if max_lag >= len(corr):
        max_lag = len(corr) - 1
    if min_lag >= max_lag:
        return 140.0
    segment = corr[min_lag:max_lag]
    if len(segment) == 0:
        return 140.0
    best_lag = min_lag + int(np.argmax(segment))
    period = best_lag * frame_dt
    if period < 0.05:
        return 140.0
    return 60.0 / period


def _estimate_tempo(onsets: np.ndarray, novelty: np.ndarray = None, frame_dt: float = 0.01) -> float:
    """Two-pass tempo estimation with half-tempo avoidance, density awareness, and autocorrelation blend."""
    if len(onsets) < 4:
        return 140.0
    ioi = np.diff(onsets)
    ioi = ioi[(ioi > 0.038) & (ioi < 1.5)]
    if len(ioi) < 3:
        return 140.0
    # Median + histogram blend
    med_period = float(np.median(ioi))
    bpm_med = 60.0 / med_period
    bins = np.arange(0.085, 0.95, 0.0022)
    hist, edges = np.histogram(ioi, bins=bins)
    if hist.sum() == 0:
        bpm = bpm_med
    else:
        best_idx = np.argmax(hist)
        period = (edges[best_idx] + edges[best_idx + 1]) / 2.0
        bpm = 60.0 / period
        bpm = 0.50 * bpm + 0.50 * bpm_med
    # Autocorr blend if novelty available
    if novelty is not None and len(novelty) > 32:
        ac_bpm = _autocorr_tempo(novelty, frame_dt)
        if 70 < ac_bpm < 210:
            bpm = 0.52 * bpm + 0.48 * ac_bpm
    # Density-aware half/double for metal (chugs often dense) + softer metal-range bias
    density = len(onsets) / max(1e-3, onsets[-1] - onsets[0])
    if bpm < 88 and density > 1.6:
        bpm *= 2
    if bpm > 225:
        bpm /= 2
    # Soft preference for common metal range (less aggressive)
    if 90 < bpm < 190:
        bpm = bpm * 0.90 + 145 * 0.10
    bpm = float(np.clip(bpm, 60, 230))
    return bpm


def _score_meter(onsets: np.ndarray, bpm: float, num: int, den: int, phase: float = 0.0,
                 groupings: Optional[List[int]] = None) -> float:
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
        dists = [abs(pos_in_bar - k * unit) for k in range(num)]
        dist = min(dists) if dists else unit
        base_sc = np.exp(-dist / (unit * 0.070))
        # Grouping bonus
        if group_starts:
            gdist = min(abs(pos_in_bar - gs) for gs in group_starts)
            group_bonus = np.exp(-gdist / (unit * 0.080))
            base_sc = 0.32 * base_sc + 0.68 * group_bonus
        scores.append(base_sc)
    base = float(np.mean(scores)) if scores else 0.0
    # Improved odd-meter bias for prog: stronger classic preference (5/7/9/11/13), milder extreme growth, better density-aware length penalties, multi-grouping quality
    odd_bias = 1.0
    if num % 2 == 1 and num > 4:
        odd_bias = 1.62 + 0.010 * min(num, 17)  # prefer common prog odds, controlled extreme inflation
    if den in (8, 16):
        odd_bias *= 1.52
    if num in (5, 7, 9, 11, 13):
        odd_bias *= 2.68  # stronger classic / short prog odds boost
    elif num in (15, 17, 19, 21):
        odd_bias *= 1.38
    elif num > 21:
        odd_bias *= 1.04  # mild for extremes to avoid false positives
    # Length penalty scaled by bar length in beats; milder for denser evidence
    bar_beats = num / float(den) * 4.0
    density_factor = min(1.0, len(onsets) / 40.0)
    if bar_beats > 3.5:
        odd_bias *= 0.92 - 0.03 * (1.0 - density_factor)
    if bar_beats > 5.0:
        odd_bias *= 0.80 - 0.04 * (1.0 - density_factor)
    if bar_beats > 7.0:
        odd_bias *= 0.68
    # Relative length + density bonus + grouping quality
    dens_bonus = 1.0 + 0.35 * min(1.0, len(onsets) / 28.0)
    group_quality = 1.0
    if groupings and sum(groupings) == num:
        # Prefer 2/3-based groupings strongly for prog authenticity
        if all(g in (2, 3) for g in groupings):
            group_quality = 1.32
        elif any(g > 5 for g in groupings):
            group_quality = 0.88  # slight penalty for non-standard groups
        # Extra bonus if onsets cluster near group starts
        if group_starts:
            near_group = sum(1 for t in onsets if min(abs(((t - phase) % bar_dur) - gs) for gs in group_starts) < unit * 0.11)
            group_quality *= 1.0 + 0.18 * min(1.0, near_group / max(3, len(onsets) * 0.4))
    # Multi-scale IOI clustering bonus for better meter discrimination on prog material
    if len(onsets) > 8:
        ioi = np.diff(onsets)
        ioi = ioi[(ioi > 0.04) & (ioi < 0.8)]
        if len(ioi) > 4:
            # Prefer meters where unit relates to clustered IOIs
            unit_est = bar_dur / float(num)
            matches = sum(1 for i in ioi if min(abs(i - k*unit_est) for k in range(1,5)) < unit_est*0.12)
            ioi_bonus = 1.0 + 0.22 * min(1.0, matches / max(4, len(ioi)*0.5))
            group_quality *= ioi_bonus
    return base * odd_bias * (0.38 + 0.62 * min(1.0, len(onsets) / 20.0)) * dens_bonus * group_quality


def _suggest_groupings(num: int, den: int) -> List[List[int]]:
    """Common prog groupings for a meter, multiple options. Expanded for complex odds."""
    candidates = []
    if num == 5:
        candidates = [[2, 3], [3, 2]]
    elif num == 7:
        candidates = [[2, 2, 3], [3, 2, 2], [2, 3, 2], [3, 4], [4, 3]]
    elif num == 9:
        candidates = [[2, 2, 2, 3], [3, 3, 3], [2, 3, 2, 2], [3, 2, 2, 2], [4, 5]]
    elif num == 11:
        candidates = [[2, 2, 3, 2, 2], [3, 3, 3, 2], [2, 3, 3, 3], [4, 3, 4], [3, 2, 3, 3]]
    elif num == 13:
        candidates = [[2, 2, 3, 2, 2, 2], [3, 3, 3, 2, 2], [2, 3, 2, 3, 3], [4, 4, 5], [3, 3, 3, 4]]
    elif num == 15:
        candidates = [[3, 3, 3, 3, 3], [2, 2, 2, 3, 3, 3], [4, 4, 4, 3], [5, 5, 5], [2, 3, 2, 3, 2, 3], [3, 2, 3, 2, 3, 2]]
    elif num == 17:
        candidates = [[2, 2, 3, 2, 2, 3, 3], [3, 3, 3, 3, 3, 2], [4, 4, 4, 5], [2, 3, 2, 2, 3, 2, 3], [3, 3, 2, 3, 3, 3]]
    elif num == 19:
        candidates = [[2, 2, 3, 2, 2, 3, 2, 3], [3, 3, 3, 3, 3, 4], [4, 5, 5, 5], [2, 3, 2, 3, 2, 3, 4]]
    elif num == 21:
        candidates = [[3, 3, 3, 3, 3, 3, 3], [2, 2, 3, 2, 2, 3, 2, 2, 3], [4, 4, 4, 4, 5], [3, 3, 3, 3, 3, 6]]
    elif num == 23:
        candidates = [[2, 3, 2, 3, 2, 3, 2, 3, 3], [3, 3, 3, 3, 3, 3, 5], [4, 3, 4, 3, 4, 5]]
    else:
        # Generic 2/3 groupings with more variants
        groups = []
        rem = num
        while rem > 0:
            if rem >= 3 and (rem % 2 == 1 or rem > 5):
                groups.append(3)
                rem -= 3
            else:
                groups.append(2)
                rem -= 2
        candidates = [groups]
        candidates.append([num])
        # Alternate 3-heavy
        if num > 6:
            alt = []
            rem = num
            while rem > 0:
                if rem >= 3:
                    alt.append(3)
                    rem -= 3
                else:
                    alt.append(2)
                    rem -= 2
            if sum(alt) == num:
                candidates.append(alt)
        # 2/3 mixed reverse
        if num > 8:
            rev = groups[::-1]
            if sum(rev) == num and rev not in candidates:
                candidates.append(rev)
        # Extra mixed for extremes
        if num > 15:
            mixed = []
            rem = num
            toggle = True
            while rem > 0:
                if toggle and rem >= 3:
                    mixed.append(3)
                    rem -= 3
                else:
                    mixed.append(2)
                    rem -= 2
                toggle = not toggle
            if sum(mixed) == num and mixed not in candidates:
                candidates.append(mixed)
    return candidates


def analyze(path: str) -> Dict:
    """Full analysis: BPM, beats, meter with best groupings, confidence."""
    y, sr = _load_audio(path)
    duration = len(y) / float(sr)
    novelty, frame_dt = _novelty(y, sr)
    thr = _adaptive_threshold(novelty)
    # Provisional tempo for onset min-dist
    rough_onsets = _onsets(novelty, frame_dt, thr, 140.0)
    rough_bpm = _estimate_tempo(rough_onsets, novelty, frame_dt) if len(rough_onsets) > 3 else 140.0
    onsets = _onsets(novelty, frame_dt, thr, rough_bpm)
    if len(onsets) < 4:
        return {
            "bpm": 140.0,
            "beats": [],
            "meter": {"numerator": 7, "denominator": 8, "confidence": 0.4, "groupings": [2, 2, 3]},
            "duration": duration,
            "onsets": onsets.tolist(),
        }
    bpm = _estimate_tempo(onsets, novelty, frame_dt)
    # Expanded candidates including extreme odd
    candidates = [
        (5, 4), (5, 8), (7, 4), (7, 8), (9, 4), (9, 8), (11, 4), (11, 8),
        (13, 8), (13, 16), (15, 16), (17, 16), (19, 16), (21, 16), (23, 16),
        (25, 16), (27, 16), (29, 16), (31, 16), (33, 16), (35, 16), (37, 16),
        (39, 16), (41, 16), (43, 16), (45, 16), (47, 16), (49, 16), (51, 16),
        (53, 16), (55, 16), (57, 16), (59, 16), (61, 16), (63, 16), (65, 16),
        (4, 4), (3, 4), (6, 8), (12, 8),
        (19, 8), (21, 8), (23, 8), (25, 8), (27, 8), (29, 8),
    ]
    best_score = -1.0
    best_meter = (7, 8)
    best_phase = 0.0
    best_groups = [2, 2, 3]
    beat_dur = 60.0 / bpm
    # Coarse-to-fine with multi-grouping (higher res for prog precision)
    for num, den in candidates:
        groups_list = _suggest_groupings(num, den)
        for provisional in groups_list[:6]:  # more groupings considered
            for phase in np.linspace(0, beat_dur * 0.55, 240):
                sc = _score_meter(onsets, bpm, num, den, phase, provisional)
                if sc > best_score:
                    best_score = sc
                    best_meter = (num, den)
                    best_phase = phase
                    best_groups = provisional
    # Fine refine around best
    num, den = best_meter
    groups_list = _suggest_groupings(num, den)
    for provisional in groups_list[:6]:
        for phase in np.linspace(best_phase - beat_dur * 0.035, best_phase + beat_dur * 0.035, 220):
            sc = _score_meter(onsets, bpm, num, den, phase, provisional)
            if sc > best_score:
                best_score = sc
                best_phase = phase
                best_groups = provisional
    # Relative confidence vs several baselines for better calibration on prog material
    base_scores = [
        _score_meter(onsets, bpm, 4, 4, best_phase, [4]),
        _score_meter(onsets, bpm, 3, 4, best_phase, [3]),
        _score_meter(onsets, bpm, 6, 8, best_phase, [3, 3]),
        _score_meter(onsets, bpm, 5, 4, best_phase, [2, 3]),
        _score_meter(onsets, bpm, 7, 8, best_phase, [2, 2, 3]),
        _score_meter(onsets, bpm, 9, 8, best_phase, [2, 2, 2, 3]),
    ]
    best_base = max(base_scores) if base_scores else 1e-6
    rel = best_score / max(1e-6, best_base)
    conf = float(np.clip(0.48 + 0.30 * min(1.0, rel / 1.18) + 0.22 * min(1.0, best_score), 0.40, 0.98))
    # Projected beats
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
            "groupings": best_groups,
        },
        "duration": duration,
        "onsets": onsets.tolist(),
        "phase": float(best_phase),
    }


__all__ = ["analyze", "_suggest_groupings"]
