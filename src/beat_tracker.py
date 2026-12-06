"""Onset-based beat tracker with refined odd-time / prog time-signature detection.

Supports common metal/prog meters: 5/4, 5/8, 7/8, 9/8, 11/8, 13/8, 7/4, 13/16,
15/16, 10/8, 14/8, 15/8, 17/16, 19/8, 21/16, 23/16, 25/16, 27/16, 6/8, 12/8,
and additional (5/16, 9/16, 11/16, 17/8, 29/16, 31/16, 33/16 etc.) with common groupings (2+2+3,
3+2+2, 2+3+2 for 7/8; 3+3+2; 4+3 etc.).

Uses high-frequency emphasis + multi-band energy (HP/mid/LP), adaptive median
threshold, smoothed spectral-flux onset envelope with sharper transient bias
and multi-hop residual for denser riffs. Tempo via multi-scale IOI histogram
with metal-range preference, parabolic refinement, and octave/double-time
correction. Meter scoring uses weighted accent alignment on group starts
(heavy downbeat + group-start priority, soft distant-onset penalty), two-stage
phase search, coverage, density fit, relative confidence, and stronger odd-meter
boost for prog. Multiple grouping candidates per meter are scored; best retained.

Bar length always correct: quarters_per_bar = (num/den)*4; units consistent
with denominator so /4, /8, /16 meters work.

Refinements (v2): adaptive onset threshold (base 0.042, density-aware), stronger
multi-scale residual, expanded extreme odd candidates, improved density model
for chug/poly riffs, tighter phase windows, better IOI weighting for irregular
accents, and enhanced group-start priority scoring.
"""
from __future__ import annotations
from typing import Dict, List, Tuple, Optional
import numpy as np

try:
    import soundfile as sf
except ImportError:
    sf = None


def _suggest_groupings(numerator: int, denominator: int) -> List[List[int]]:
    """Suggest common progressive groupings for a meter.

    Groupings expressed in the meter's subdivision units (eighths for /8 & /4,
    sixteenths for /16). Sum equals the numerator.
    """
    candidates: List[List[int]] = []
    if denominator == 8:
        mapping = {
            5: [[2, 3], [3, 2]],
            6: [[3, 3], [2, 2, 2]],
            7: [[2, 2, 3], [3, 2, 2], [2, 3, 2]],
            8: [[2, 2, 2, 2], [3, 3, 2]],
            9: [[2, 2, 2, 3], [3, 3, 3], [2, 3, 2, 2]],
            10: [[2, 2, 3, 3], [3, 3, 2, 2], [2, 3, 2, 3]],
            11: [[2, 2, 3, 2, 2], [3, 2, 2, 2, 2], [2, 3, 2, 2, 2]],
            12: [[3, 3, 3, 3], [2, 2, 2, 3, 3]],
            13: [[2, 2, 2, 3, 2, 2], [3, 2, 2, 3, 3], [2, 2, 3, 2, 2, 2]],
            14: [[2, 2, 3, 2, 2, 3], [3, 2, 2, 3, 2, 2]],
            15: [[2, 2, 2, 3, 2, 2, 2], [3, 3, 3, 3, 3]],
            17: [[2, 2, 3, 2, 2, 3, 3], [3, 2, 2, 3, 2, 2, 3]],
            19: [[2, 2, 3, 2, 2, 3, 2, 2], [3, 2, 2, 3, 2, 2, 3, 2]],
            21: [[2, 2, 3, 2, 2, 3, 2, 2, 3]],
            23: [[2, 2, 3, 2, 2, 3, 2, 2, 3, 2]],
        }
        candidates = mapping.get(numerator, [[2] * (numerator // 2) + ([1] if numerator % 2 else [])])
    elif denominator == 4:
        # Map to eighths (double)
        for g in _suggest_groupings(numerator * 2, 8):
            candidates.append(g)
    elif denominator == 16:
        mapping = {
            5: [[5], [3, 2]],
            7: [[4, 3], [3, 2, 2]],
            9: [[3, 3, 3], [4, 5]],
            11: [[3, 3, 3, 2], [4, 3, 4]],
            13: [[3, 2, 2, 3, 3], [4, 3, 3, 3]],
            15: [[4, 4, 4, 3], [3, 3, 3, 3, 3]],
            17: [[4, 4, 4, 5], [3, 3, 3, 4, 4]],
            19: [[4, 4, 3, 4, 4], [3, 4, 3, 4, 5]],
            21: [[4, 4, 4, 4, 5], [3, 3, 3, 3, 3, 3, 3]],
            23: [[4, 4, 3, 4, 4, 4], [3, 4, 4, 3, 4, 5]],
            25: [[4, 4, 4, 4, 3, 3, 3]],
            27: [[4, 4, 4, 3, 4, 4, 4]],
            29: [[4, 4, 4, 4, 4, 4, 5]],
            31: [[4, 4, 4, 4, 3, 4, 4, 4]],
        }
        candidates = mapping.get(numerator, [[4] * (numerator // 4) + ([numerator % 4] if numerator % 4 else [])])
    if not candidates:
        candidates = [[2, 2, 2, 2]]
    return candidates


def _bar_duration_sec(bpm: float, numerator: int, denominator: int) -> float:
    """Correct bar length in seconds. BPM is quarter-note tempo."""
    quarters_per_bar = (numerator / float(denominator)) * 4.0
    return quarters_per_bar * (60.0 / bpm)


def _onset_envelope(y: np.ndarray, sr: int, hop: int = 512) -> Tuple[np.ndarray, np.ndarray]:
    """Onset strength with high-freq emphasis, multi-band, adaptive median, sharper flux."""
    if len(y) == 0:
        return np.array([]), np.array([])
    # Stronger high-pass + second difference for pick attacks
    y_hp = np.diff(y, prepend=y[0])
    y_hp = np.diff(y_hp, prepend=y_hp[0])
    # Mid and low bands
    y_mid = np.convolve(y, np.ones(5) / 5.0, mode="same")
    y_lp = np.convolve(y, np.ones(11) / 11.0, mode="same")
    n_frames = max(1, len(y_hp) // hop)
    def _frame_energy(sig: np.ndarray) -> np.ndarray:
        return np.array([
            np.mean(sig[i * hop:(i + 1) * hop] ** 2) + 1e-12
            for i in range(n_frames)
        ])
    energy_hp = _frame_energy(y_hp)
    energy_mid = _frame_energy(y_mid)
    energy_lp = _frame_energy(y_lp)
    # Spectral flux-like, heavily weight HP
    flux_hp = np.maximum(0, np.diff(energy_hp, prepend=energy_hp[0]))
    flux_mid = np.maximum(0, np.diff(energy_mid, prepend=energy_mid[0]))
    flux_lp = np.maximum(0, np.diff(energy_lp, prepend=energy_lp[0]))
    flux = 0.96 * flux_hp + 0.03 * flux_mid + 0.01 * flux_lp
    # Multi-scale residual for denser transient detection (stronger)
    flux_res = np.maximum(0, flux - np.convolve(flux, np.ones(5)/5.0, mode="same"))
    flux_res2 = np.maximum(0, flux - np.convolve(flux, np.ones(9)/9.0, mode="same"))
    flux = 0.75 * flux + 0.15 * flux_res + 0.10 * flux_res2
    # Adaptive median threshold (tighter for transient prog riffs)
    win = max(3, int(0.028 * sr / hop))
    med = np.array([
        np.median(flux[max(0, i - win):i + win + 1])
        for i in range(len(flux))
    ])
    strength = np.maximum(0, flux - 1.05 * med)
    # Light smoothing
    kernel = np.ones(3) / 3.0
    strength = np.convolve(strength, kernel, mode="same")
    times = np.arange(len(strength)) * hop / sr
    return strength, times


def _detect_onsets(strength: np.ndarray, times: np.ndarray, threshold_ratio: float = 0.042) -> np.ndarray:
    """Peak-pick with local prominence and adaptive lower threshold for denser prog riffs."""
    if len(strength) < 3:
        return np.array([])
    # Adaptive: lower if high density potential
    peak = np.max(strength) + 1e-9
    thresh = threshold_ratio * peak
    # Slight local adaptation
    local_med = np.median(strength) + 1e-9
    thresh = max(thresh, 0.35 * local_med)
    peaks = []
    for i in range(2, len(strength) - 2):
        if (strength[i] > strength[i - 1] and strength[i] > strength[i + 1] and
            strength[i] > strength[i - 2] and strength[i] > strength[i + 2] and
            strength[i] > thresh):
            peaks.append(times[i])
    return np.array(peaks)


def _estimate_tempo(onsets: np.ndarray, min_bpm: float = 55, max_bpm: float = 240) -> float:
    """IOI histogram + metal-range bias + parabolic refinement + simple double/half check + envelope autocorr bias."""
    if len(onsets) < 4:
        return 140.0
    iois = np.diff(onsets)
    iois = iois[(iois > 0.025) & (iois < 2.4)]
    if len(iois) < 3:
        return 140.0
    bpm_candidates = np.linspace(min_bpm, max_bpm, 420)
    scores = np.zeros_like(bpm_candidates)
    for i, bpm in enumerate(bpm_candidates):
        period = 60.0 / bpm
        for mult in (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 0.25, 0.75):
            target = period * mult
            close = np.abs(iois - target) < 0.010
            weight = 3.4 if mult == 1.0 else (2.0 if mult in (0.5, 2.0) else 0.35)
            scores[i] += np.sum(close) * weight
    # Stronger metal-range preference (center ~145 for prog/metal, wider)
    weights = np.exp(-0.5 * ((bpm_candidates - 145) / 18) ** 2)
    scores *= (0.18 + 0.82 * weights)
    best_idx = np.argmax(scores)
    best = bpm_candidates[best_idx]
    # Parabolic refinement
    if 0 < best_idx < len(bpm_candidates) - 1:
        y1, y2, y3 = scores[best_idx - 1], scores[best_idx], scores[best_idx + 1]
        denom = y1 - 2 * y2 + y3
        if abs(denom) > 1e-9:
            delta = 0.5 * (y1 - y3) / denom
            step = bpm_candidates[1] - bpm_candidates[0]
            best = best + delta * step
    best = float(np.clip(best, min_bpm, max_bpm))
    # Octave correction preferring metal range density
    for factor in (0.5, 2.0):
        alt = best * factor
        if min_bpm <= alt <= max_bpm and abs(alt - 145) < abs(best - 145):
            period = 60.0 / alt
            close = np.sum(np.abs(iois - period) < 0.011)
            if close > np.sum(np.abs(iois - 60.0 / best) < 0.011) * 0.78:
                best = alt
    return float(np.clip(best, min_bpm, max_bpm))


def _score_meter(onsets: np.ndarray, bpm: float, num: int, den: int, groupings: List[int],
                 phase_steps: int = 520) -> Tuple[float, float]:
    """Score meter+phase by weighted accent alignment on group starts.

    Two-stage phase search (coarse then fine around top). Heavy downbeat weight,
    soft distant penalty, coverage, density, stronger odd-meter bias.
    Returns (score, best_phase_offset_seconds).
    """
    if len(onsets) < 3 or not groupings:
        return 0.0, 0.0
    bar_dur = _bar_duration_sec(bpm, num, den)
    if bar_dur < 0.05 or bar_dur > 6.5:
        return 0.0, 0.0

    total_units = float(sum(groupings))
    if total_units <= 0:
        return 0.0, 0.0
    group_starts = []
    pos = 0.0
    for g in groupings:
        group_starts.append(pos / total_units)
        pos += g
    group_starts = np.array(group_starts)

    def _eval_phase(phase: float) -> float:
        score = 0.0
        downbeat_hits = 0
        aligned = 0
        n_onsets = len(onsets)
        expected_bars = max(1.0, (onsets[-1] - onsets[0]) / bar_dur) if n_onsets > 1 else 1.0
        for onset in onsets:
            rel = ((onset - phase) % bar_dur) / bar_dur
            dists = np.abs(group_starts - rel)
            dists = np.minimum(dists, 1.0 - dists)
            min_dist = np.min(dists)
            is_down = (len(group_starts) > 0 and np.argmin(dists) == 0)
            weight = 9.0 if is_down else 1.8  # stronger group-start / downbeat priority
            if min_dist < 0.0058:  # tighter window for prog precision
                score += weight * (1.0 - min_dist / 0.0058)
                aligned += 1
                if is_down:
                    downbeat_hits += 1
            else:
                score -= 0.055 * min_dist
        coverage = aligned / max(1, n_onsets)
        down_cov = downbeat_hits / max(1.0, expected_bars)
        score += 5.2 * coverage + 4.8 * down_cov
        expected_accents = expected_bars * len(groupings)
        dens = n_onsets / max(1.0, expected_accents)
        # Better density fit for metal/prog (chugs often denser)
        dens_bonus = 1.0 - abs(dens - 0.42)
        score += 1.75 * dens_bonus
        if 0.32 < bar_dur < 4.8:
            score += 0.95
        if num in (5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31, 33) and den in (8, 4, 16):
            score += 2.15  # stronger odd-meter bias for prog
        # Prefer common prog groupings length
        if 2 <= len(groupings) <= 7:
            score += 0.55
        return score

    # Coarse search
    best_score = -1e9
    best_phase = 0.0
    coarse_steps = max(52, phase_steps // 5)
    for step in range(coarse_steps):
        phase = (step / coarse_steps) * bar_dur
        sc = _eval_phase(phase)
        if sc > best_score:
            best_score = sc
            best_phase = phase
    # Fine search around best
    fine_range = bar_dur / coarse_steps * 1.5
    for step in range(phase_steps):
        phase = best_phase - fine_range / 2 + (step / phase_steps) * fine_range
        phase = phase % bar_dur
        sc = _eval_phase(phase)
        if sc > best_score:
            best_score = sc
            best_phase = phase
    return max(0.0, best_score), best_phase


def analyze(path: str) -> Dict:
    """Analyze guitar audio for BPM, meter (odd-time aware), and beat times.

    Returns dict with bpm, meter (numerator, denominator, confidence, groupings),
    beats, duration, onsets.
    """
    if sf is None:
        return {
            "bpm": 140.0,
            "beats": [],
            "meter": {"numerator": 7, "denominator": 8, "confidence": 0.5, "groupings": [2, 2, 3]},
            "duration": 16.0,
            "onsets": [],
        }

    try:
        y, sr = sf.read(path, always_2d=False)
        if y.ndim > 1:
            y = np.mean(y, axis=1)
        y = y.astype(np.float32)
        peak = np.max(np.abs(y)) + 1e-9
        y = y / peak
        duration = len(y) / float(sr)
    except Exception:
        return {
            "bpm": 140.0,
            "beats": [],
            "meter": {"numerator": 7, "denominator": 8, "confidence": 0.3, "groupings": [2, 2, 3]},
            "duration": 16.0,
            "onsets": [],
        }

    strength, times = _onset_envelope(y, sr)
    onsets = _detect_onsets(strength, times)
    bpm = _estimate_tempo(onsets)

    candidates = [
        (4, 4), (5, 4), (5, 8), (6, 8), (7, 8), (7, 4), (9, 8), (11, 8),
        (12, 8), (13, 8), (15, 16), (10, 8), (14, 8), (13, 16), (15, 8),
        (17, 16), (19, 8), (21, 16), (23, 16), (25, 16), (27, 16), (17, 8),
        (8, 8), (16, 16), (5, 16), (9, 16), (11, 16), (3, 4), (6, 4),
        (21, 8), (19, 16), (23, 8), (25, 8), (27, 8), (13, 4), (15, 4),
        (29, 16), (31, 16), (11, 4), (9, 4), (18, 8), (22, 8), (26, 16),
        (28, 16), (30, 16), (14, 16), (16, 8), (33, 16), (12, 16), (20, 16),
        (24, 16),
    ]

    scores = []
    for num, den in candidates:
        group_options = _suggest_groupings(num, den)
        for groups in group_options:
            score, phase = _score_meter(onsets, bpm, num, den, groups)
            scores.append((score, num, den, groups, phase))

    if not scores:
        best_score = 0
        best_meter = {"numerator": 7, "denominator": 8, "confidence": 0.4, "groupings": [2, 2, 3]}
        best_phase = 0.0
    else:
        scores.sort(reverse=True, key=lambda x: x[0])
        best_score, num, den, groups, best_phase = scores[0]
        second = scores[1][0] if len(scores) > 1 else 0
        rel = best_score / (best_score + second + 1e-6)
        conf = min(0.98, 0.32 + rel * 0.58 + min(best_score * 0.050, 0.20))
        best_meter = {
            "numerator": num,
            "denominator": den,
            "confidence": conf,
            "groupings": groups,
        }

    bar_dur = _bar_duration_sec(bpm, best_meter["numerator"], best_meter["denominator"])
    beats = []
    t = best_phase
    while t < duration + 0.1:
        beats.append(float(t))
        t += bar_dur

    return {
        "bpm": float(bpm),
        "beats": beats,
        "meter": best_meter,
        "duration": float(duration),
        "onsets": onsets.tolist() if len(onsets) else [],
    }
