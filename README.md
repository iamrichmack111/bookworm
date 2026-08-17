# Bookworm v0.3

Bookworm analyzes a text as language **and** as a predicted spoken signal. It extracts content words, questions, vocabulary candidates, pronunciation-derived vowel/formant statistics, estimated reading cadence, and an optional stereo MP3 sonification.

## What v0.3 does

- Top meaningful content words using a stable English stopword filter.
- Vocabulary lists: long repeated words and long singular (hapax) words; default minimum length is 8 letters.
- Every deduplicated sentence ending in `?` is available in JSON output.
- CMU Pronouncing Dictionary lookup coverage and pronunciation-derived F1/F2/F3 centroids.
- Estimated word, syllable and primary-stress rates at a configurable reading speed.
- Numerical comparison of the syllable rate with conventional EEG band labels.
- Stereo sonification: F1 centroid = carrier; primary-stress rate = binaural frequency difference; syllable rate = amplitude modulation.
- Final audio export as MP3 through ffmpeg.

## Important interpretation

Bookworm's formants are **predictions from dictionary pronunciations and reference vowel values**, not measurements of the reader's voice. A 5 Hz linguistic rhythm being numerically in the theta range does not establish that reading or listening causes theta EEG activity. Likewise, binaural beats are a real psychoacoustic phenomenon, but evidence that they reliably entrain brain oscillations is inconsistent. Bookworm therefore calls these values *correspondences* and treats its audio as a document-derived sonification, not a medical or neurological intervention.

18–19 Hz may be discussed as an infrasound reference in documentation, but Bookworm does not inject a fixed 18/19 Hz stimulus or attempt high-SPL infrasound reproduction.

## Install

Requirements: Python 3.9+, `ffmpeg` for MP3 export, and the Python `cmudict` package.

```bash
cd bookworm-v0.3
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

macOS with Homebrew: `brew install ffmpeg`. Debian/Ubuntu/Pop!_OS: `sudo apt install ffmpeg`.

## Use

```bash
./bookworm-v03 pg20239.txt --top 20 --wpm 150
./bookworm-v03 pg20239.txt --audio --seconds 30
./bookworm-v03 pg20239.txt --audio --mp3 analysis.mp3
./bookworm-v03 pg20239.txt --vocab-min-length 10 --json > analysis.json
```

The default MP3 name is `<source>-bookworm.mp3`.

## Analysis model

For each recognized token, Bookworm uses the first CMUdict pronunciation. Stress-marked phonemes estimate syllable count and primary-stress count. Reference vowel formants are duration-weighted into document-level centroids. At an assumed `WPM`, estimated duration is `words / WPM × 60`; cadence rates are counts divided by that duration.

The stereo generator uses:

- left = `F1 carrier`
- right = `F1 carrier + stress rate`
- binaural difference = `stress rate`
- amplitude envelope = `syllable rate`

This means the output is reproducibly derived from the analyzed text plus the selected WPM assumption.

## Vocabulary

Repeated long words are useful for identifying recurring technical vocabulary. Singular long words identify uncommon/hapax vocabulary. Use `--vocab-min-length N` to change the threshold. JSON output contains the complete lists rather than only a terminal summary.

## Questions

Bookworm preserves the first occurrence of each unique sentence ending in a question mark. JSON output exposes the complete `questions` array for study guides, retrieval pipelines, or later question classification.

## Files

- `bookworm_py/analyze.py` — v0.3 Python analysis engine
- `bookworm-v03` — launcher
- `docs/SOUNDS.md` — detailed sound/frequency interpretation
- `man1/bookworm.1` — manual page
- `requirements.txt` — Python dependency
- existing Go sources — retained from the earlier Bookworm implementation

## Safety

Keep playback at comfortable listening levels. Bookworm does not need high volume to demonstrate stereo beating or amplitude modulation. Do not treat generated audio as a treatment for sleep, anxiety, cognition, pain, or any neurological condition.

## Research note

A 2023 systematic review of binaural-beat EEG studies found inconsistent entrainment evidence: five studies supported the hypothesis, eight contradicted it, and one was mixed. See `docs/SOUNDS.md` for the research URL and interpretation.
