#!/usr/bin/env python3
import argparse
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from analyze import (
    words,
    sents,
    cmu,
    analyze,
    lexical_signature,
)


def make_fingerprint(path, name=None, wpm=150):
    path = Path(path)
    text = path.read_text(errors="ignore")

    tokens = words(text)
    sentences = sents(text)

    acoustic = analyze(tokens, cmu(), wpm)
    lexical = lexical_signature(tokens, sentences, 8, 100)

    return {
        "bookworm_version": "0.3",
        "name": name or path.stem,
        "source": str(path),

        "corpus": {
            "words": len(tokens),
            "sentences": len(sentences),
        },

        "lexical": {
            "mean_word_length": lexical["mean_word_length"],
            "mean_sentence_length": lexical["mean_sentence_length"],
            "long_word_pct": lexical["long_word_pct"],
            "unique_words": lexical["unique_words"],
            "raw_unique_word_pct": lexical["unique_word_pct"],
            "hapax_pct": lexical["hapax_pct"],
            "mattr_100": lexical["mattr"],
            "question_density": lexical["question_density"],
        },

        "rhythmic": {
            "syllables_per_word": acoustic["syllables_per_word"],
            "known_stresses_per_word":
                acoustic["known_stresses_per_recognized_word"],
            "stress_per_known_syllable":
                acoustic["stress_per_known_syllable"],
        },

        "phonetic": {
            "f1_hz": acoustic["f1"],
            "f2_hz": acoustic["f2"],
            "f3_hz": acoustic["f3"],
        },

        "quality": {
            "pronunciation_coverage_pct": acoustic["coverage"],
            "estimated_words": acoustic["estimated_words"],
            "excluded_noise_words": acoustic["excluded_noise_words"],
        },
    }


def print_fingerprint(f):
    l = f["lexical"]
    r = f["rhythmic"]
    p = f["phonetic"]
    q = f["quality"]

    print()
    print("📚 BOOKWORM FINGERPRINT")
    print("=" * 52)
    print(f"Document: {f['name']}")
    print(f"Words:    {f['corpus']['words']:,}")

    print("\n📝 LEXICAL")
    print(f"MATTR-100 ................ {l['mattr_100']:.3f}")
    print(f"Mean word length ......... {l['mean_word_length']:.2f}")
    print(f"Long-word rate ........... {l['long_word_pct']:.2f}%")
    print(f"Mean sentence length ..... {l['mean_sentence_length']:.2f}")
    print(f"Question density ......... {l['question_density']:.2f}%")
    print(f"Hapax vocabulary ......... {l['hapax_pct']:.2f}%")

    print("\n🥁 RHYTHMIC")
    print(f"Syllables / word ......... {r['syllables_per_word']:.3f}")
    print(f"Known stresses / word .... {r['known_stresses_per_word']:.3f}")
    print(f"Stress / known syllable .. {r['stress_per_known_syllable']:.3f}")

    print("\n🎶 PHONETIC")
    print(f"F1 centroid .............. {p['f1_hz']:.1f} Hz")
    print(f"F2 centroid .............. {p['f2_hz']:.1f} Hz")
    print(f"F3 centroid .............. {p['f3_hz']:.1f} Hz")

    print("\n🔬 QUALITY")
    print(
        f"Pronunciation coverage ... "
        f"{q['pronunciation_coverage_pct']:.1f}%"
    )
    print(f"Estimated words .......... {q['estimated_words']:,}")
    print(f"Noise excluded ........... {q['excluded_noise_words']:,}")


def main():
    ap = argparse.ArgumentParser(
        description="Generate a reusable Bookworm document fingerprint"
    )

    ap.add_argument("file")
    ap.add_argument("--name")
    ap.add_argument("--wpm", type=float, default=150)
    ap.add_argument("--json")
    ap.add_argument("--json-only", action="store_true")

    args = ap.parse_args()

    fp = make_fingerprint(
        args.file,
        name=args.name,
        wpm=args.wpm,
    )

    if args.json:
        out = Path(args.json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(fp, indent=2))

    if args.json_only:
        print(json.dumps(fp, indent=2))
    else:
        print_fingerprint(fp)

        if args.json:
            print(f"\n💾 Fingerprint saved: {args.json}")


if __name__ == "__main__":
    main()
