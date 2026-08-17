#!/usr/bin/env python3

import argparse
import json
import statistics
from pathlib import Path


METRICS = {
    "mattr": (
        "lexical", "mattr_100",
        "Vocabulary variety",
        "How much the vocabulary changes within typical 100-word passages."
    ),
    "word_length": (
        "lexical", "mean_word_length",
        "Average word size",
        "The average number of letters in each word."
    ),
    "sentence_length": (
        "lexical", "mean_sentence_length",
        "Sentence length",
        "The average number of words in each sentence."
    ),
    "long_words": (
        "lexical", "long_word_pct",
        "Long-word use",
        "How often words contain eight or more letters."
    ),
    "questions": (
        "lexical", "question_density",
        "Question use",
        "How frequently sentences are written as questions."
    ),
    "syllables": (
        "rhythmic", "syllables_per_word",
        "Syllabic density",
        "How many spoken syllables the average word contains."
    ),
    "stress_word": (
        "rhythmic", "known_stresses_per_word",
        "Stress per word",
        "How frequently primary word stress occurs relative to recognized words."
    ),
    "stress_syllable": (
        "rhythmic", "stress_per_known_syllable",
        "Stress concentration",
        "How concentrated primary stresses are among known syllables."
    ),
    "f1": (
        "phonetic", "f1_hz",
        "F1 vowel resonance",
        "Models the first resonance of the text's vowel mixture. It is strongly related to vowel openness."
    ),
    "f2": (
        "phonetic", "f2_hz",
        "F2 vowel resonance",
        "Models the second resonance of the text's vowel mixture and helps describe front-versus-back vowel characteristics."
    ),
    "f3": (
        "phonetic", "f3_hz",
        "F3 vowel resonance",
        "Models a higher resonance of the text's vowel mixture, adding another dimension to its phonetic fingerprint."
    ),
}


def load_json(path):
    return json.loads(Path(path).read_text())


def load_corpus(directory):
    docs = []
    for path in sorted(Path(directory).glob("*.json")):
        try:
            docs.append(load_json(path))
        except Exception:
            pass
    return docs


def value(doc, metric):
    group, key, _, _ = METRICS[metric]
    return float(doc[group][key])


def corpus_z(doc, docs, metric):
    vals = [value(d, metric) for d in docs]
    mean = statistics.mean(vals)
    sd = statistics.stdev(vals) if len(vals) > 1 else 0
    x = value(doc, metric)
    return (x - mean) / sd if sd else 0


def level(z):
    a = abs(z)

    if a < 0.35:
        return "TYPICAL"
    if a < 0.85:
        return "SLIGHTLY HIGH" if z > 0 else "SLIGHTLY LOW"
    if a < 1.35:
        return "HIGH" if z > 0 else "LOW"

    return "VERY HIGH" if z > 0 else "VERY LOW"


def quality_level(coverage):
    if coverage >= 97:
        return "VERY HIGH"
    if coverage >= 94:
        return "HIGH"
    if coverage >= 90:
        return "GOOD"
    if coverage >= 80:
        return "MODERATE"
    return "LIMITED"


def sentence(metric, z):
    if metric == "mattr":
        if z >= 0.85:
            return "Vocabulary changes frequently instead of repeating the same word forms."
        if z <= -0.85:
            return "Vocabulary repeats more often within local passages."
        if z > 0:
            return "Vocabulary is slightly more varied than the current corpus average."
        if z < 0:
            return "Vocabulary is slightly more repetitive than the current corpus average."
        return "Local vocabulary variety is close to the corpus center."

    if metric == "word_length":
        if z >= 0.85:
            return "The text tends to use longer written words."
        if z <= -0.85:
            return "The text tends to favor shorter written words."
        if z > 0:
            return "Words are slightly longer than the current corpus average."
        if z < 0:
            return "Words are slightly shorter than the current corpus average."
        return "Average word size is close to the corpus center."

    if metric == "sentence_length":
        if z >= 0.85:
            return "Ideas are commonly carried through longer sentences."
        if z <= -0.85:
            return "The writing tends to move through shorter sentences."
        if z > 0:
            return "Sentences are slightly longer than the current corpus average."
        if z < 0:
            return "Sentences are slightly shorter than the current corpus average."
        return "Sentence length is close to the corpus center."

    if metric == "long_words":
        if z >= 0.85:
            return "Long vocabulary appears relatively frequently."
        if z <= -0.85:
            return "Long vocabulary appears relatively infrequently."
        if z > 0:
            return "Long words occur slightly more often than the current corpus average."
        if z < 0:
            return "Long words occur slightly less often than the current corpus average."
        return "Long-word use is close to the corpus center."

    if metric == "questions":
        if z >= 0.85:
            return "Questions are unusually frequent."
        if z <= -0.85:
            return "The writing is strongly declarative, with relatively few questions."
        if z > 0:
            return "Questions occur slightly more often than the current corpus average."
        if z < 0:
            return "Questions occur slightly less often than the current corpus average."
        return "Question use is close to the corpus center."

    if metric == "syllables":
        if z >= 0.85:
            return "Words tend to contain more syllables, producing greater syllabic density."
        if z <= -0.85:
            return "Words tend to contain fewer syllables."
        if z > 0:
            return "Words contain slightly more syllables than the current corpus average."
        if z < 0:
            return "Words contain slightly fewer syllables than the current corpus average."
        return "Syllabic density is close to the corpus center."

    if metric == "stress_word":
        if z >= 0.85:
            return "Primary stresses occur relatively frequently per recognized word."
        if z <= -0.85:
            return "Primary stresses occur relatively less often per recognized word."
        if z > 0:
            return "Primary stresses occur slightly more often per recognized word."
        if z < 0:
            return "Primary stresses occur slightly less often per recognized word."
        return "Stress-per-word is close to the corpus center."

    if metric == "stress_syllable":
        if z >= 0.85:
            return "Primary stress is concentrated among a smaller share of syllables, giving the modeled word rhythm stronger stress peaks."
        if z <= -0.85:
            return "Primary stress is spread across a larger syllabic structure."
        if z > 0:
            return "Primary stress is slightly more concentrated among syllables."
        if z < 0:
            return "Primary stress is slightly more spread across the syllabic structure."
        return "Stress concentration is close to the corpus center."

    return ""


def technical_value(doc, metric):
    v = value(doc, metric)

    if metric == "mattr":
        return f"{v:.3f}"
    if metric in ("f1", "f2", "f3"):
        return f"{v:.1f} Hz"
    if metric in ("long_words", "questions"):
        return f"{v:.2f}%"

    return f"{v:.3f}"


def main():
    ap = argparse.ArgumentParser(
        description="Explain a Bookworm fingerprint in plain English"
    )

    ap.add_argument("fingerprint")
    ap.add_argument(
        "--corpus",
        default="fingerprints",
        help="Directory containing reference fingerprints"
    )
    ap.add_argument(
        "--technical",
        action="store_true",
        help="Show underlying measurements and corpus coordinates"
    )
    ap.add_argument(
        "--explain",
        action="store_true",
        help="Explain what each Bookworm measurement means"
    )

    args = ap.parse_args()

    doc = load_json(args.fingerprint)
    docs = load_corpus(args.corpus)

    if len(docs) < 2:
        raise SystemExit("Need at least two corpus fingerprints.")

    z = {
        metric: corpus_z(doc, docs, metric)
        for metric in METRICS
    }

    coverage = doc["quality"]["pronunciation_coverage_pct"]

    print()
    print("📚 BOOKWORM READING PROFILE")
    print("=" * 62)
    print(f"Document: {doc['name']}")
    print(f"Reference corpus: {len(docs)} documents")

    print("\n📝 Vocabulary")
    print(f"Vocabulary variety ........ {level(z['mattr'])}")
    print(f"Average word size ......... {level(z['word_length'])}")
    print(f"Long-word use ............. {level(z['long_words'])}")

    print("\n✍️ Writing Style")
    print(f"Sentence length ........... {level(z['sentence_length'])}")
    print(f"Question use .............. {level(z['questions'])}")

    print("\n🥁 Word Rhythm")
    print(f"Syllabic density .......... {level(z['syllables'])}")
    print(f"Stress per word ........... {level(z['stress_word'])}")
    print(f"Stress concentration ...... {level(z['stress_syllable'])}")

    phonetic_distance = max(
        abs(z["f1"]),
        abs(z["f2"]),
        abs(z["f3"])
    )

    if phonetic_distance < .35:
        phonetic_label = "TYPICAL"
    elif phonetic_distance < .85:
        phonetic_label = "SLIGHTLY DISTINCTIVE"
    elif phonetic_distance < 1.35:
        phonetic_label = "DISTINCTIVE"
    else:
        phonetic_label = "VERY DISTINCTIVE"

    print("\n🎶 Sound Profile")
    print(f"Vowel resonance profile ... {phonetic_label}")
    print(
        f"Pronunciation coverage .. "
        f"{quality_level(coverage)} ({coverage:.1f}%)"
    )

    print("\n📖 In plain English")

    important = sorted(
        [
            "mattr",
            "word_length",
            "sentence_length",
            "long_words",
            "questions",
            "syllables",
            "stress_word",
            "stress_syllable",
        ],
        key=lambda m: abs(z[m]),
        reverse=True
    )

    shown = 0
    for metric in important:
        if abs(z[metric]) >= .50 and shown < 4:
            print(f"• {sentence(metric, z[metric])}")
            shown += 1

    if shown == 0:
        print(
            "• Most measured characteristics are relatively close "
            "to the center of the current reference corpus."
        )

    print(
        "• The sound profile describes modeled vowel and pronunciation "
        "structure; it does not predict an emotional or neurological effect."
    )

    if args.explain:
        print("\n💡 Why These Measurements Matter")

        meanings = [
            ("Vocabulary variety",
             "Shows whether passages continually introduce different words or rely more heavily on repeated vocabulary."),
            ("Average word size",
             "Provides a simple view of how long the text's written vocabulary tends to be."),
            ("Sentence length",
             "Shows how much verbal material the author tends to place inside a sentence."),
            ("Long-word use",
             "Shows how heavily the text relies on words containing eight or more letters."),
            ("Question use",
             "Helps distinguish question-heavy writing from strongly declarative writing."),
            ("Syllabic density",
             "Shows how much spoken material is packed into the average word."),
            ("Stress per word",
             "Shows how frequently modeled primary stress occurs relative to recognized words."),
            ("Stress concentration",
             "Shows how tightly primary stress is concentrated among the analyzed syllables."),
            ("Vowel resonance profile",
             "Provides a modeled phonetic fingerprint of the vowel mixture implied by the text's pronunciations."),
            ("Pronunciation coverage",
             "Shows how much of the analysis comes from known dictionary pronunciations rather than fallback estimates."),
            ("Corpus Z",
             "Answers: Compared with the other books Bookworm knows, how unusual is this characteristic?"),
        ]

        for title, text in meanings:
            print(f"\n{title}:")
            print(f"  {text}")

    if args.technical:
        print("\n🔬 Technical Details")
        print(
            f"{'Measurement':<28}"
            f"{'Value':>14}"
            f"{'Corpus Z':>12}"
        )
        print("-" * 54)

        order = [
            "mattr",
            "word_length",
            "sentence_length",
            "long_words",
            "questions",
            "syllables",
            "stress_word",
            "stress_syllable",
            "f1",
            "f2",
            "f3",
        ]

        for metric in order:
            _, _, label, _ = METRICS[metric]
            print(
                f"{label:<28}"
                f"{technical_value(doc, metric):>14}"
                f"{z[metric]:>+12.2f}"
            )

        print()
        print(
            "Corpus Z = position relative to the currently loaded "
            "Bookworm reference corpus."
        )
        print(
            "Positive values are above its mean; negative values "
            "are below its mean."
        )
        print(
            "These are descriptive coordinates, not population norms "
            "or writing-quality scores."
        )

    if args.explain:
        print("\n❓ What These Measurements Mean")

        for metric in [
            "mattr",
            "word_length",
            "sentence_length",
            "long_words",
            "questions",
            "syllables",
            "stress_word",
            "stress_syllable",
            "f1",
            "f2",
            "f3",
        ]:
            _, _, label, explanation = METRICS[metric]
            print()
            print(f"{label}:")
            print(f"  {explanation}")

        print()
        print("Pronunciation coverage:")
        print(
            "  The percentage of analyzed words for which Bookworm "
            "has a known pronunciation."
        )

        print()
        print("Corpus Z:")
        print(
            "  Shows how far a measurement sits above or below the "
            "average of the loaded reference books."
        )
        print(
            "  A value near 0 is near the corpus average. +1 and -1 "
            "represent one sample standard deviation in either direction."
        )

    print()


if __name__ == "__main__":
    main()
