#!/usr/bin/env python3
import argparse
import json
import statistics
from pathlib import Path


METRICS = [
    ("lexical", "mattr_100", "MATTR-100"),
    ("lexical", "mean_word_length", "Word length"),
    ("lexical", "mean_sentence_length", "Sentence length"),
    ("lexical", "long_word_pct", "Long-word %"),
    ("lexical", "question_density", "Question density"),
    ("rhythmic", "syllables_per_word", "Syllables / word"),
    ("rhythmic", "known_stresses_per_word", "Stress / word"),
    ("rhythmic", "stress_per_known_syllable", "Stress / syllable"),
    ("phonetic", "f1_hz", "F1"),
    ("phonetic", "f2_hz", "F2"),
    ("phonetic", "f3_hz", "F3"),
]


def load(directory):
    docs = []
    for path in sorted(Path(directory).glob("*.json")):
        try:
            data = json.loads(path.read_text())
            data["_file"] = str(path)
            docs.append(data)
        except Exception as e:
            print(f"⚠ Skipping {path}: {e}")
    return docs


def value(doc, group, key):
    return float(doc[group][key])


def stats(docs, group, key):
    vals = [value(d, group, key) for d in docs]
    mean = statistics.mean(vals)
    sd = statistics.stdev(vals) if len(vals) > 1 else 0
    return mean, sd


def zscore(x, mean, sd):
    return (x - mean) / sd if sd else 0


def zbar(z):
    width = 12
    n = min(width, round(abs(z) * 4))
    bar = "█" * n
    return ("+" if z >= 0 else "-") + bar


def main():
    ap = argparse.ArgumentParser(
        description="Build statistics from Bookworm fingerprints"
    )
    ap.add_argument(
        "directory",
        nargs="?",
        default="fingerprints"
    )
    args = ap.parse_args()

    docs = load(args.directory)

    if len(docs) < 2:
        raise SystemExit("Need at least two fingerprints.")

    print()
    print("📚 BOOKWORM CORPUS")
    print("=" * 76)
    print(f"Documents: {len(docs)}")

    print("\n📊 Corpus Baseline")
    print(
        f"{'Metric':<24}"
        f"{'Mean':>12}"
        f"{'SD':>12}"
        f"{'Min':>12}"
        f"{'Max':>12}"
    )
    print("-" * 72)

    corpus_stats = {}

    for group, key, label in METRICS:
        vals = [value(d, group, key) for d in docs]
        mean, sd = stats(docs, group, key)

        corpus_stats[(group, key)] = (mean, sd)

        print(
            f"{label:<24}"
            f"{mean:>12.3f}"
            f"{sd:>12.3f}"
            f"{min(vals):>12.3f}"
            f"{max(vals):>12.3f}"
        )

    for doc in docs:
        print()
        print("=" * 76)
        print(f"📖 {doc['name']}")
        print("=" * 76)

        print(
            f"{'Metric':<24}"
            f"{'Value':>12}"
            f"{'Z':>9}   Signature"
        )
        print("-" * 72)

        for group, key, label in METRICS:
            x = value(doc, group, key)
            mean, sd = corpus_stats[(group, key)]
            z = zscore(x, mean, sd)

            print(
                f"{label:<24}"
                f"{x:>12.3f}"
                f"{z:>+9.2f}   "
                f"{zbar(z)}"
            )

    print()
    print("ℹ Z-score interpretation")
    print("  0.00 = corpus average")
    print(" ±1.00 = one standard deviation from corpus mean")
    print(" ±2.00 = unusually distant within this corpus")
    print()
    print("These scores describe position within this Bookworm corpus.")
    print("They are not population norms or measures of writing quality.")


if __name__ == "__main__":
    main()
