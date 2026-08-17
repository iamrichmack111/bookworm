#!/usr/bin/env python3

import argparse
import sys
from pathlib import Path

# Allow importing analyze.py when launched from project root.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from analyze import words, cmu, analyze


def fingerprint(path, wpm=150):
    text = Path(path).read_text(errors="ignore")
    tokens = words(text)
    d = cmu()
    ac = analyze(tokens, d, wpm)

    return {
        "source": str(path),
        "words": len(tokens),
        "coverage": ac["coverage"],
        "f1": ac["f1"],
        "f2": ac["f2"],
        "f3": ac["f3"],
        "syllables_per_word": ac["syllables_per_word"],
        "stress_per_word": ac["known_stresses_per_recognized_word"],
        "stress_per_syllable": ac["stress_per_known_syllable"],
        "estimated_words": ac["estimated_words"],
        "noise": ac["excluded_noise_words"],
    }


def pct(a, b):
    return ((b - a) / a * 100) if a else 0


def signed(value, digits=1):
    return f"{value:+.{digits}f}"


def main():
    p = argparse.ArgumentParser(
        description="Compare two Bookworm document fingerprints"
    )
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--name-a")
    p.add_argument("--name-b")
    p.add_argument("--wpm", type=float, default=150)
    args = p.parse_args()

    A = fingerprint(args.a, args.wpm)
    B = fingerprint(args.b, args.wpm)

    name_a = args.name_a or Path(args.a).stem
    name_b = args.name_b or Path(args.b).stem

    print()
    print("📚 BOOKWORM COMPARE")
    print("=" * 72)
    print(f"A: {name_a}")
    print(f"B: {name_b}")

    print("\n🧬 Intrinsic Rhythm")
    print(f"{'Metric':<28}{'A':>12}{'B':>12}{'Δ':>16}")
    print("-" * 68)

    print(
        f"{'Syllables / word':<28}"
        f"{A['syllables_per_word']:>12.3f}"
        f"{B['syllables_per_word']:>12.3f}"
        f"{signed(pct(A['syllables_per_word'], B['syllables_per_word'])):>15}%"
    )

    print(
        f"{'Known stresses / word':<28}"
        f"{A['stress_per_word']:>12.3f}"
        f"{B['stress_per_word']:>12.3f}"
        f"{signed(pct(A['stress_per_word'], B['stress_per_word'])):>15}%"
    )

    print(
        f"{'Stress / known syllable':<28}"
        f"{A['stress_per_syllable']:>12.3f}"
        f"{B['stress_per_syllable']:>12.3f}"
        f"{signed(pct(A['stress_per_syllable'], B['stress_per_syllable'])):>15}%"
    )

    print("\n🎶 Acoustic Profile")
    print(f"{'Metric':<28}{'A':>12}{'B':>12}{'Δ':>16}")
    print("-" * 68)

    for key, label in [
        ("f1", "F1 centroid"),
        ("f2", "F2 centroid"),
        ("f3", "F3 centroid"),
    ]:
        delta = B[key] - A[key]
        print(
            f"{label:<28}"
            f"{A[key]:>10.1f} Hz"
            f"{B[key]:>10.1f} Hz"
            f"{delta:>+13.1f} Hz"
        )

    print("\n🔬 Analysis Quality")
    print(f"{name_a:<28} {A['coverage']:>5.1f}% pronunciation coverage")
    print(f"{name_b:<28} {B['coverage']:>5.1f}% pronunciation coverage")

    print("\n🧹 Input Cleanup")
    print(
        f"{name_a:<28} "
        f"{A['estimated_words']:,} estimated | "
        f"{A['noise']:,} noise excluded"
    )
    print(
        f"{name_b:<28} "
        f"{B['estimated_words']:,} estimated | "
        f"{B['noise']:,} noise excluded"
    )

    print("\n📐 Interpretation")
    if B["syllables_per_word"] > A["syllables_per_word"]:
        print(f"• {name_b} has greater syllabic density.")
    elif B["syllables_per_word"] < A["syllables_per_word"]:
        print(f"• {name_a} has greater syllabic density.")
    else:
        print("• Syllabic density is effectively identical.")

    if B["stress_per_syllable"] > A["stress_per_syllable"]:
        print(f"• {name_b} has a greater proportion of stressed syllables.")
    elif B["stress_per_syllable"] < A["stress_per_syllable"]:
        print(f"• {name_a} has a greater proportion of stressed syllables.")
    else:
        print("• Stress density is effectively identical.")

    print()
    print("No overall similarity score is calculated.")
    print("Individual dimensions are reported directly.")
    print()


if __name__ == "__main__":
    main()
