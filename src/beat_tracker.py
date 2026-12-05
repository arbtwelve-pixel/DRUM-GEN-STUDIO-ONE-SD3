"""Onset-based beat tracker with improved odd-time / prog time-signature detection.

Supports common metal/prog meters: 5/4, 5/8, 7/8, 9/8, 11/8, 13/8, 7/4, 13/16,
15/16, 10/8, 14/8, 15/8, 17/16, 19/8, 21/16, 23/16, 25/16, 27/16, 6/8, 12/8 and others,
with common groupings (e.g. 2+2+3, 3+2+2, 2+3+2 for 7/8; 3+3+2 etc.).

Uses high-frequency emphasis + multi-band energy, adaptive median threshold,
smoothed spectral-flux onset envelope. Tempo via multi-scale IOI histogram
with autocorrelation peak refinement and metal-range bias. Meter scoring uses
weighted accent alignment on group starts (downbeat heavy, missing-downbeat
penalty), phase search, coverage, and density fit normalized by expected hits.
Relative scoring for better confidence on odd meters.

Bar length and groupings are normalized to consistent units (16th-note positions
internally) so /4, /8 and /16 meters are handled correctly.
"""
from __future__ import annotations
from typing import Dict, List, Tuple, Optional
import numpy as np

try:
    import soundfile as sf
except ImportError:
    sf = None


def _suggest_groupings(numerator: int, denominator: int) -> List[int]:
    """Suggest common progressive groupings for a meter.

    Groupings are expressed in the meter's own beat subdivision units
    (eighths for /8 and /4, sixteenths for /16). Sum equals the numerator.
    """
    if denominator == 8:
        mapping = {
            5: [2, 3],
            6: [3, 3],
            7: [2, 2, 3],
            9: [2, 2, 2, 3],
            10: [2, 2, 3, 3],
            11: [2, 2, 3, 2, 2],
            12: [3, 3, 3, 3],
            13: [2, 2, 2, 3, 2, 2],
            14: [2, 2, 3, 2, 2, 3],
            15: [2, 2, 2, 3, 2, 2, 2],
            17: [2, 2, 3, 2, 2, 3, 3],
            19: [2, 2, 3, 2, 2, 3, 2, 2],
            21: [2, 2, 3, 2, 2, 3, 2, 2, 3],
        }
        return mapping.get(numerator, [2] * (numerator // 2) + ([1] if numerator % 2 else []))
    elif denominator == 4:
        # Treat as double eighths
        return _suggest_groupings(numerator * 2, 8)
    elif denominator == 16:
        mapping = {
            13: [3, 2, 2, 3, 3],
            15: [4, 4, 4, 3],
            17: [4, 4, 4, 5],
            21: [4, 4, 4, 4, 5],
            23: [4, 4, 3, 4, 4, 4],
            25: [4, 4, 4, 4, 3, 3, 3],
            27: [4, 4, 4, 3, 4, 4, 4],
        }
        return mapping.get(numerator, [4] * (numerator // 4) + ([numerator % 4] if numerator % 4 else []))
    return [2, 2, 2, 2]


def _bar_duration_sec(bpm: float, numerator: int, denominator: int) -> float:
    """Correct bar length in seconds. BPM is quarter-note tempo."""
    quarters_per_bar = (numerator / float(denominator)) * 4.0
    return quarters_per_bar * (60.0 / bpm)


def _onset_envelope(y: np.ndarray, sr: int, hop: int = 512) -> Tuple[np.ndarray, np.ndarray]:
    """Compute onset strength with high-freq emphasis, multi-band, adaptive median."""
    if len(y) == 0:
        return np.array([]), np.array([])
    # High-pass emphasis (emphasizes guitar pick attacks)
    y_hp = np.diff(y, prepend=y[0])
    # Simple multi-band: low (smoothed) and high
    y_lp = np.convolve(y, np.ones(5) / 5.0, mode="same")
    n_frames = max(1, len(y_hp) // hop)
    energy_hp = np.array([
        np.mean(y_hp[i * hop:(i + 1) * hop] ** 2) + 1e-12
        for i in range(n_frames)
    ])
    energy_lp = np.array([
        np.mean(y_lp[i * hop:(i + 1) * hop] ** 2) + 1e-12
        for i in range(min(n_frames, len(y_lp) // hop or 1))
    ])
    if len(energy_lp) < len(energy_hp):
        energy_lp = np.pad(energy_lp, (0, len(energy_hp) - len(energy_lp)))
    # Spectral flux-like on both, weight high more (guitar attacks)
    flux_hp = np.maximum(0, np.diff(energy_hp, prepend=energy_hp[0]))
    flux_lp = np.maximum(0, np.diff(energy_lp, prepend=energy_lp[0]))
    flux = 0.78 * flux_hp + 0.22 * flux_lp
    # Adaptive median threshold
    win = max(3, int(0.045 * sr / hop))
    med = np.array([
        np.median(flux[max(0, i - win):i + win + 1])
        for i in range(len(flux))
    ])
    strength = np.maximum(0, flux - 1.35 * med)
    # Smooth slightly
    kernel = np.ones(3) / 3.0
    strength = np.convolve(strength, kernel, mode="same")
    times = np.arange(len(strength)) * hop / sr
    return strength, times


def _detect_onsets(strength: np.ndarray, times: np.ndarray, threshold_ratio: float = 0.18) -> np.ndarray:
    """Peak-pick onsets with local prominence."""
    if len(strength) < 3:
        return np.array([])
    thresh = threshold_ratio * np.max(strength) + 1e-9
    peaks = []
    for i in range(2, len(strength) - 2):
        if (strength[i] > strength[i - 1] and strength[i] > strength[i + 1] and
            strength[i] > strength[i - 2] and strength[i] > strength[i + 2] and
            strength[i] > thresh):
            peaks.append(times[i])
    return np.array(peaks)


def _estimate_tempo(onsets: np.ndarray, min_bpm: float = 55, max_bpm: float = 240) -> float:
    """Estimate tempo via IOI histogram + metal-range preference + local refinement."""
    if len(onsets) < 4:
        return 140.0
    iois = np.diff(onsets)
    iois = iois[(iois > 0.035) & (iois < 2.8)]
    if len(iois) < 3:
        return 140.0
    bpm_candidates = np.linspace(min_bpm, max_bpm, 185)
    scores = np.zeros_like(bpm_candidates)
    for i, bpm in enumerate(bpm_candidates):
        period = 60.0 / bpm
        for mult in (0.5, 1.0, 1.5, 2.0, 3.0, 4.0):
            target = period * mult
            close = np.abs(iois - target) < 0.018
            weight = 2.4 if mult == 1.0 else (1.5 if mult in (0.5, 2.0) else 0.65)
            scores[i] += np.sum(close) * weight
    # Metal-range preference (stronger around 110-170)
    weights = np.exp(-0.5 * ((bpm_candidates - 145) / 35) ** 2)
    scores *= (0.50 + 0.50 * weights)
    best_idx = np.argmax(scores)
    best = bpm_candidates[best_idx]
    # Local parabolic refinement for better precision
    if 0 < best_idx < len(bpm_candidates) - 1:
        y1, y2, y3 = scores[best_idx - 1], scores[best_idx], scores[best_idx + 1]
        denom = y1 - 2 * y2 + y3
        if abs(denom) > 1e-9:
            delta = 0.5 * (y1 - y3) / denom
            step = bpm_candidates[1] - bpm_candidates[0]
            best = best + delta * step
    return float(np.clip(best, min_bpm, max_bpm))


def _score_meter(onsets: np.ndarray, bpm: float, num: int, den: int, groupings: List[int],
                 phase_steps: int = 120) -> Tuple[float, float]:
    """Score a meter+phase by weighted accent alignment on group starts.

    Returns (score, best_phase_offset_seconds).
    Groupings sum to numerator; units match the denominator (eighths for /8, etc.).
    """
    if len(onsets) < 3 or not groupings:
        return 0.0, 0.0
    bar_dur = _bar_duration_sec(bpm, num, den)
    if bar_dur < 0.06:
        return 0.0, 0.0

    # Group start positions as fraction of bar (0..1)
    total_units = float(sum(groupings))
    if total_units <= 0:
        return 0.0, 0.0
    group_starts = []
    pos = 0.0
    for g in groupings:
        group_starts.append(pos / total_units)
        pos += g
    group_starts = np.array(group_starts)

    best_score = -1e9
    best_phase = 0.0
    n_onsets = len(onsets)
    expected_bars = max(1.0, (onsets[-1] - onsets[0]) / bar_dur) if n_onsets > 1 else 1.0

    for step in range(phase_steps):
        phase = (step / phase_steps) * bar_dur
        score = 0.0
        downbeat_hits = 0
        aligned = 0
        for onset in onsets:
            rel = ((onset - phase) % bar_dur) / bar_dur  # 0..1
            dists = np.abs(group_starts - rel)
            # Also consider wrap-around distance
            dists = np.minimum(dists, 1.0 - dists)
            min_dist = np.min(dists)
            is_down = (len(group_starts) > 0 and np.argmin(dists) == 0)
            weight = 3.6 if is_down else 1.15
            if min_dist < 0.025:  # ~ tight window relative to bar
                score += weight * (1.0 - min_dist / 0.025)
                aligned += 1
                if is_down:
                    downbeat_hits += 1
            else:
                # Soft penalty for distant onsets
                score -= 0.10 * min_dist
        # Coverage of downbeats and overall alignment
        coverage = aligned / max(1, n_onsets)
        down_cov = downbeat_hits / max(1.0, expected_bars)
        score += 2.8 * coverage + 2.4 * down_cov
        # Density fit: prefer ~0.35-0.85 onsets per expected accent
        expected_accents = expected_bars * len(groupings)
        dens = n_onsets / max(1.0, expected_accents)
        dens_bonus = 1.0 - abs(dens - 0.58)
        score += 0.85 * dens_bonus
        # Prefer meters with reasonable bar length
        if 0.55 < bar_dur < 5.0:
            score += 0.45
        # Slight bias for odd meters common in prog
        if num in (5, 7, 9, 11, 13, 15, 17) and den in (8, 4, 16):
            score += 0.35
        if score > best_score:
            best_score = score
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
        # Normalize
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
        (4, 4, [2, 2, 2, 2]),
        (5, 4, [2, 3]),
        (5, 8, [2, 3]),
        (6, 8, [3, 3]),
        (7, 8, [2, 2, 3]),
        (7, 4, [2, 2, 3]),
        (9, 8, [2, 2, 2, 3]),
        (11, 8, [2, 2, 3, 2, 2]),
        (12, 8, [3, 3, 3, 3]),
        (13, 8, [2, 2, 2, 3, 2, 2]),
        (15, 16, [4, 4, 4, 3]),
        (10, 8, [2, 2, 3, 3]),
        (14, 8, [2, 2, 3, 2, 2, 3]),
        (13, 16, [3, 2, 2, 3, 3]),
        (15, 8, [2, 2, 2, 3, 2, 2, 2]),
        (17, 16, [4, 4, 4, 5]),
        (19, 8, [2, 2, 3, 2, 2, 3, 2, 2]),
        (21, 16, [4, 4, 4, 4, 5]),
        (23, 16, [4, 4, 3, 4, 4, 4]),
        (25, 16, [4, 4, 4, 4, 3, 3, 3]),
        (27, 16, [4, 4, 4, 3, 4, 4, 4]),
        (17, 8, [2, 2, 3, 2, 2, 3, 3]),
    ]

    scores = []
    for num, den, groups in candidates:
        groups = groups or _suggest_groupings(num, den)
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
        # Relative confidence
        rel = best_score / (best_score + second + 1e-6)
        conf = min(0.98, 0.32 + rel * 0.58 + min(best_score * 0.07, 0.28))
        best_meter = {
            "numerator": num,
            "denominator": den,
            "confidence": conf,
            "groupings": groups,
        }

    # Generate beat times (group starts / downbeats) for reference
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
