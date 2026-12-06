"""CLI entry for DRUM GEN STUDIO ONE SD3."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

from .beat_tracker import analyze
from .drum_generator import generate_variations
from .sd3_midi import export_takes


def main():
    p = argparse.ArgumentParser(description="Guitar audio → odd-time prog/metal drums for SD3")
    p.add_argument("--audio", type=str, default="", help="Path to guitar WAV")
    p.add_argument("--tempo", type=float, default=None, help="Override BPM")
    p.add_argument("--meter", type=str, default=None, help="Force meter e.g. 7/8")
    p.add_argument("--variations", type=int, default=5)
    p.add_argument("--bars", type=int, default=8)
    p.add_argument("--out", type=str, default="drum_takes")
    args = p.parse_args()

    if args.audio and Path(args.audio).exists():
        analysis = analyze(args.audio)
    else:
        # Demo mode
        analysis = {
            "bpm": 140.0,
            "beats": [],
            "meter": {"numerator": 7, "denominator": 8, "confidence": 0.7, "groupings": [2, 2, 3]},
            "duration": 16.0,
        }

    bpm = args.tempo or analysis["bpm"]
    meter = analysis["meter"]
    if args.meter:
        try:
            num, den = args.meter.split("/")
            meter["numerator"] = int(num)
            meter["denominator"] = int(den)
            from .beat_tracker import _suggest_groupings
            groups = _suggest_groupings(int(num), int(den))
            if groups and isinstance(groups[0], list):
                meter["groupings"] = groups[0]
            elif groups:
                meter["groupings"] = groups
            else:
                meter["groupings"] = [2, 2, 3] if int(den) == 8 else ([4] * (int(num) // 4) if int(den) == 16 else [4])
        except Exception:
            pass  # keep detected

    print(f"Detected/using BPM={bpm:.1f} meter={meter['numerator']}/{meter['denominator']} groupings={meter['groupings']} conf={meter.get('confidence', 0):.2f}")
    takes = generate_variations(meter, bpm, n=args.variations, bars=args.bars)
    paths = export_takes(takes, bpm, prefix=args.out, meter=meter)
    print("Exported:", paths)
    # Summary JSON
    summary = {"bpm": bpm, "meter": meter, "files": paths, "variations": len(takes)}
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
