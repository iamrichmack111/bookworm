Got it 👍 — I’ll update the `README.md` so it has your handle (`richmack111`) instead of the placeholder. Here’s the revised version:

---

# 📚 Bookworm

**Advanced Text + Phonetic Analyzer**

Bookworm is a command-line tool written in **Go** that lets you analyze **text files** 📄 and **PDF documents** 📑 for:

* 🔹 **Unigrams, bigrams, trigrams** (or larger n-grams)
* 🔹 **Top frequency words/phrases**
* 🔹 **Questions** (sentences ending in `?`)
* 🔹 **Strongest sentences** ranked by **phonetic energy**
* 🔹 **Proper nouns** that are **not** sentence-initial
* 🔹 **Phonetic formant analysis** (F1/F2/F3 for vowels)
* 🔹 Mapping **formants → musical notes** at **A=432 Hz** and **A=444 Hz** tunings

---

## 🔧 Installation

### 1. Clone and build

```bash
git clone https://github.com/richmack111/bookworm.git
cd bookworm
go mod tidy
go build -o bookworm main.go
```

### 2. Run

```bash
./bookworm --help
```

---

## 🚀 Usage

### Analyze a text file

```bash
./bookworm --text notes.txt --ngrams 3 --top 15
```

### Analyze a PDF (8 workers, bigrams only)

```bash
./bookworm --pdf manual.pdf --workers 8 --ngrams 2 --top 25
```

### Disable stopword filtering

```bash
./bookworm --text book.txt --no-stopwords=false
```

### Export JSON or CSV

```bash
./bookworm --pdf research.pdf --output json > results.json
./bookworm --text corpus.txt --output csv > results.csv
```

### Disable color output

```bash
./bookworm --text notes.txt --no-color
```

---

## 🎨 Features & Flags

| Flag             | Description                                                  |
| ---------------- | ------------------------------------------------------------ |
| `--text FILE`    | Input plain text file                                        |
| `--pdf FILE`     | Input PDF file                                               |
| `--workers N`    | Number of PDF workers (default = CPU cores)                  |
| `--ngrams N`     | Max n-gram size (1 = words, 2 = bigrams, 3 = trigrams, etc.) |
| `--top N`        | Number of top results to display (default = 20)              |
| `--no-stopwords` | Remove stopwords (default = true)                            |
| `--no-color`     | Disable ANSI color output                                    |
| `--output fmt`   | Output format: `text` (default), `json`, or `csv`            |

---

## 📊 Example Output (Text Mode)

```
📄 Source: notes.txt
📝 Sentences: 120
🔤 Words: 4,352

🔥 Top 2-grams:
  1) grand lodge — 45
  2) free mason — 31

❓ Questions:
  1) What is the nature of the Lodge?

💪 Top 10 Strongest Sentences:
  1) [14] The Grand Master spoke in thunderous tones...
  2) [12] Strength and wisdom shall endure...

🔠 Proper Nouns (not sentence-initial):
  Solomon — 42
  Athens — 31

🎶 Phonetic Notes (sample top words):
Word: strength (score=8)
  Vowel [e]: F1=500Hz (B4/C5), F2=2000Hz (B6/C7), F3=2500Hz (E7/F7)
```

---

## 🔊 About Formants

Formants are the **resonant frequencies of the vocal tract** that shape vowel sounds.
Each vowel has typical frequency bands (F1, F2, F3):

| Vowel          | F1 (Hz) | F2 (Hz) | F3 (Hz) |
| -------------- | ------- | ------- | ------- |
| **i** (see)    | 300     | 2400    | 3000    |
| **u** (food)   | 350     | 900     | 2200    |
| **a** (father) | 700     | 1100    | 2500    |
| **æ** (cat)    | 700     | 1700    | 2500    |
| **ɔ** (law)    | 500     | 900     | 2200    |
| **e** (bed)    | 500     | 2000    | 2500    |
| **o** (go)     | 400     | 800     | 2200    |

Bookworm maps these **formants** to their **nearest musical note** at two tunings:

* 🎵 **A = 432 Hz** (so-called "natural tuning")
* 🎵 **A = 444 Hz** (used in some alternative tunings)

This lets you see words not only as **linguistic units** but also as **musical objects**.

---

## 🧪 JSON Output Example

```json
{
  "ngrams": {
    "grand lodge": 45,
    "free mason": 31
  },
  "sentenceCnt": 120,
  "wordCnt": 4352,
  "questions": [
    "What is the nature of the Lodge?"
  ],
  "strongSents": [
    {"text": "The Grand Master spoke in thunderous tones...", "score": 14}
  ],
  "properNouns": {
    "Solomon": 42,
    "Athens": 31
  }
}
```

---

## 📑 Roadmap

* [ ] Add OCR fallback for scanned PDFs (via Tesseract)
* [ ] Add sentiment analysis
* [ ] Add word cloud generator

---

## 📜 License

MIT License © 2025 **richmack111**

---

