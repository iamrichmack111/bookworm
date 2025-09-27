package main

import (
	"bufio"
	"encoding/csv"
	"encoding/json"
	"fmt"
	"math"
	"os"
	"regexp"
	"runtime"
	"sort"
	"strings"
	"sync"
	"unicode"

	"github.com/ledongthuc/pdf"
	"github.com/spf13/cobra"
)

// ---------------- Colors ----------------
const (
	Reset   = "\033[0m"
	Bold    = "\033[1m"
	Red     = "\033[31m"
	Green   = "\033[32m"
	Yellow  = "\033[33m"
	Blue    = "\033[34m"
	Magenta = "\033[35m"
	Cyan    = "\033[36m"
)

var useColor bool
var outputFormat string

func colorize(text, color string) string {
	if !useColor {
		return text
	}
	return color + text + Reset
}

// ---------------- Stopwords ----------------
var stopwords = map[string]struct{}{
	"the": {}, "a": {}, "an": {}, "and": {}, "or": {}, "but": {},
	"is": {}, "are": {}, "was": {}, "were": {}, "be": {}, "been": {}, "being": {},
	"i": {}, "you": {}, "he": {}, "she": {}, "it": {}, "we": {}, "they": {},
	"of": {}, "in": {}, "to": {}, "for": {}, "on": {}, "with": {},
	"as": {}, "by": {}, "at": {}, "from": {}, "that": {}, "this": {}, "these": {}, "those": {},
	"not": {}, "so": {}, "will": {}, "if": {}, "there": {}, "when": {}, "all": {}, "may": {},
}

var filterStopwords bool

// ---------------- Phonetic Categories ----------------
var stops = "pbtdkg"
var fricatives = "fvszʃʒθðh"
var liquids = "lrwy"
var nasals = "mnŋ"

var vowelFormants = map[string][3]float64{
	"i": {300, 2400, 3000},
	"u": {350, 900, 2200},
	"a": {700, 1100, 2500},
	"æ": {700, 1700, 2500},
	"ɔ": {500, 900, 2200},
	"e": {500, 2000, 2500},
	"o": {400, 800, 2200},
}

var notes = []string{"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"}

func freqToNote(f, ref float64) string {
	if f <= 0 {
		return "N/A"
	}
	n := 12 * math.Log2(f/ref)
	midi := int(math.Round(n)) + 69
	note := notes[midi%12]
	oct := midi/12 - 1
	return fmt.Sprintf("%s%d", note, oct)
}

// ---------------- Helpers ----------------
func cleanToken(token string) string {
	token = strings.ToLower(token)
	return strings.TrimFunc(token, func(r rune) bool {
		return !unicode.IsLetter(r) && !unicode.IsNumber(r)
	})
}
func isStopword(word string) bool {
	_, found := stopwords[word]
	return found
}

var sentenceSep = regexp.MustCompile(`(?m)([.!?])\s+`)

func splitSentences(text string) []string {
	parts := sentenceSep.Split(text, -1)
	out := []string{}
	for _, p := range parts {
		t := strings.TrimSpace(p)
		if t != "" {
			out = append(out, t)
		}
	}
	return out
}

// ---------------- Data Structures ----------------
type partialResult struct {
	ngrams      map[string]int
	sentenceCnt int
	wordCnt     int
	questions   []string
	strongSents []scoredSentence
	properNouns map[string]int
}

type scoredSentence struct {
	text  string
	score int
}

// ---------------- Phonetic Scoring ----------------
func scoreWord(word string) (score int, vowels []string) {
	w := strings.ToLower(word)
	for _, r := range w {
		ch := string(r)
		if strings.ContainsRune(stops, r) {
			score += 2
		}
		if strings.ContainsRune(fricatives, r) {
			score += 2
		}
		if strings.ContainsRune(liquids, r) {
			score++
		}
		if strings.ContainsRune(nasals, r) {
			score++
		}
		if _, ok := vowelFormants[ch]; ok {
			vowels = append(vowels, ch)
		}
	}
	return
}

func scoreSentence(sent string) int {
	score := 0
	words := strings.Fields(sent)
	for _, w := range words {
		s, _ := scoreWord(w)
		score += s
	}
	return score
}

// ---------------- Processing ----------------
func processTextChunk(text string, maxN int) partialResult {
	pr := partialResult{
		ngrams:      make(map[string]int),
		properNouns: make(map[string]int),
	}
	sents := splitSentences(text)
	pr.sentenceCnt = len(sents)

	for _, s := range sents {
		trim := strings.TrimSpace(s)
		if trim == "" {
			continue
		}
		if strings.HasSuffix(trim, "?") {
			pr.questions = append(pr.questions, trim)
		}
		pr.strongSents = append(pr.strongSents, scoredSentence{text: trim, score: scoreSentence(trim)})

		words := strings.Fields(trim)
		cleaned := []string{}
		for idx, w := range words {
			c := cleanToken(w)
			if c == "" {
				continue
			}
			if filterStopwords && isStopword(c) {
				continue
			}
			cleaned = append(cleaned, c)

			if idx > 0 && unicode.IsUpper(rune(w[0])) {
				pr.properNouns[w]++
			}
		}
		pr.wordCnt += len(cleaned)

		for n := 1; n <= maxN; n++ {
			for i := 0; i+n <= len(cleaned); i++ {
				ng := strings.Join(cleaned[i:i+n], " ")
				pr.ngrams[ng]++
			}
		}
	}
	return pr
}

func mergeResults(results []partialResult) partialResult {
	merged := partialResult{
		ngrams:      make(map[string]int),
		properNouns: make(map[string]int),
	}
	for _, r := range results {
		merged.sentenceCnt += r.sentenceCnt
		merged.wordCnt += r.wordCnt
		merged.questions = append(merged.questions, r.questions...)
		merged.strongSents = append(merged.strongSents, r.strongSents...)
		for k, v := range r.ngrams {
			merged.ngrams[k] += v
		}
		for k, v := range r.properNouns {
			merged.properNouns[k] += v
		}
	}
	return merged
}

// ---------------- File Handling ----------------
func processPDF(path string, workers, maxN int) (partialResult, error) {
	f, r, err := pdf.Open(path)
	if err != nil {
		return partialResult{}, err
	}
	defer f.Close()

	numPages := r.NumPage()
	pageJobs := make(chan int, workers)
	results := make(chan partialResult, workers)
	var wg sync.WaitGroup

	for i := 0; i < workers; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for p := range pageJobs {
				page := r.Page(p)
				if page.V.IsNull() {
					continue
				}
				texts := page.Content().Text
				var sb strings.Builder
				for _, t := range texts {
					sb.WriteString(t.S)
					sb.WriteRune(' ')
				}
				results <- processTextChunk(sb.String(), maxN)
			}
		}()
	}

	go func() {
		for p := 1; p <= numPages; p++ {
			pageJobs <- p
		}
		close(pageJobs)
		wg.Wait()
		close(results)
	}()

	var parts []partialResult
	for r := range results {
		parts = append(parts, r)
	}
	return mergeResults(parts), nil
}

func processTextFile(path string, maxN int) (partialResult, error) {
	file, err := os.Open(path)
	if err != nil {
		return partialResult{}, err
	}
	defer file.Close()

	var sb strings.Builder
	scanner := bufio.NewScanner(file)
	for scanner.Scan() {
		sb.WriteString(scanner.Text())
		sb.WriteString(" ")
	}
	if err := scanner.Err(); err != nil {
		return partialResult{}, err
	}
	return processTextChunk(sb.String(), maxN), nil
}

// ---------------- Reporting ----------------
func report(res partialResult, topN, maxN int, source string) {
	if outputFormat == "json" {
		json.NewEncoder(os.Stdout).Encode(res)
		return
	}
	if outputFormat == "csv" {
		w := csv.NewWriter(os.Stdout)
		defer w.Flush()
		for k, v := range res.ngrams {
			w.Write([]string{k, fmt.Sprint(v)})
		}
		return
	}

	// ASCII logo
	asciiLogo := `
` + Red + `
   ██████╗  ██████╗  ██████╗ ██╗  ██╗██╗    ██╗ ██████╗ ███╗   ███╗
  ██╔═══██╗██╔═══██╗██╔═══██╗██║ ██╔╝██║    ██║██╔═══██╗████╗ ████║
  ██║   ██║██║   ██║██║   ██║█████╔╝ ██║ █╗ ██║██║   ██║██╔████╔██║
  ██║   ██║██║   ██║██║   ██║██╔═██╗ ██║███╗██║██║   ██║██║╚██╔╝██║
  ╚██████╔╝╚██████╔╝╚██████╔╝██║  ██╗╚███╔███╔╝╚██████╔╝██║ ╚═╝ ██║
   ╚═════╝  ╚═════╝  ╚═════╝ ╚═╝  ╚═╝ ╚══╝╚══╝  ╚═════╝ ╚═╝     ╚═╝
` + Reset
	fmt.Println(asciiLogo)

	fmt.Printf("%s📄 Source:%s %s\n", Cyan, Reset, source)
	fmt.Printf("%s📝 Sentences:%s %d\n", Cyan, Reset, res.sentenceCnt)
	fmt.Printf("%s🔤 Words:%s %d\n", Cyan, Reset, res.wordCnt)

	// Top n-grams
	type kv struct{ Key string; Val int }
	var arr []kv
	for k, v := range res.ngrams {
		arr = append(arr, kv{k, v})
	}
	sort.Slice(arr, func(i, j int) bool { return arr[i].Val > arr[j].Val })

	for n := 1; n <= maxN; n++ {
		fmt.Printf("\n%s🔥 Top %d-grams:%s\n", Bold+Cyan, n, Reset)
		count := 0
		for _, kv := range arr {
			if len(strings.Split(kv.Key, " ")) == n {
				fmt.Printf("  %s%d)%s %s — %s%d%s\n",
					Yellow, count+1, Reset, kv.Key, Magenta, kv.Val, Reset)
				count++
				if count >= topN {
					break
				}
			}
		}
	}

	// Questions
	fmt.Printf("\n%s❓ Questions:%s\n", Bold+Cyan, Reset)
	for i, q := range res.questions {
		fmt.Printf("  %d) %s\n", i+1, q)
	}

	// Strongest sentences
	sort.Slice(res.strongSents, func(i, j int) bool {
		return res.strongSents[i].score > res.strongSents[j].score
	})
	fmt.Printf("\n%s💪 Top 10 Strongest Sentences:%s\n", Bold+Cyan, Reset)
	for i := 0; i < len(res.strongSents) && i < 10; i++ {
		fmt.Printf("  %d) [%s%d%s] %s\n", i+1, Magenta, res.strongSents[i].score, Reset, res.strongSents[i].text)
	}

	// Proper nouns
	fmt.Printf("\n%s🔠 Proper Nouns (not sentence-initial):%s\n", Bold+Cyan, Reset)
	var pn []kv
	for k, v := range res.properNouns {
		pn = append(pn, kv{k, v})
	}
	sort.Slice(pn, func(i, j int) bool { return pn[i].Val > pn[j].Val })
	for i, kv := range pn {
		if i >= topN {
			break
		}
		fmt.Printf("  %s%s%s — %s%d%s\n", Green, kv.Key, Reset, Yellow, kv.Val, Reset)
	}

	// Phonetic details for top words
	fmt.Printf("\n%s🎶 Phonetic Notes (sample top words):%s\n", Bold+Cyan, Reset)
	for i := 0; i < len(arr) && i < 10; i++ {
		word := arr[i].Key
		score, vowels := scoreWord(word)
		fmt.Printf("Word: %s (score=%s%d%s)\n", word, Magenta, score, Reset)
		for _, v := range vowels {
			f1, f2, f3 := vowelFormants[v][0], vowelFormants[v][1], vowelFormants[v][2]
			fmt.Printf("  Vowel [%s]: F1=%.0fHz(%s/%s), F2=%.0fHz(%s/%s), F3=%.0fHz(%s/%s)\n",
				v,
				f1, freqToNote(f1, 432), freqToNote(f1, 444),
				f2, freqToNote(f2, 432), freqToNote(f2, 444),
				f3, freqToNote(f3, 432), freqToNote(f3, 444),
			)
		}
	}
}

// ---------------- Main CLI ----------------
func main() {
	var textPath, pdfPath string
	var topN, workers, ngrams int

	rootCmd := &cobra.Command{
		Use:   "bookworm",
		Short: "📚 Advanced Text + Phonetic Analyzer",
		Long: `📚 Bookworm: Deep Text, N-gram & Phonetic Analysis

Features:
  🔹 Extract unigrams, bigrams, trigrams (--ngrams)
  🔹 Show most frequent n-grams (--top N)
  🔹 Extract ❓ questions
  🔹 Rank 💪 strongest sentences
  🔹 List 🔠 proper nouns
  🔹 Map vowels → 🎶 formants → notes (432Hz, 444Hz)
  🔹 Works with 📄 text & 📑 PDFs (parallelized)

Examples:
  ▶ bookworm --text notes.txt --ngrams 3 --top 15
  ▶ bookworm --pdf manual.pdf --workers 8 --ngrams 2 --top 25
  ▶ bookworm --text book.txt --no-stopwords=false
  ▶ bookworm --text speech.txt --output json
`,
		RunE: func(cmd *cobra.Command, args []string) error {
			if textPath == "" && pdfPath == "" {
				return fmt.Errorf("please provide either --text or --pdf")
			}
			if textPath != "" && pdfPath != "" {
				return fmt.Errorf("choose only one: --text or --pdf")
			}

			var res partialResult
			var err error
			if textPath != "" {
				res, err = processTextFile(textPath, ngrams)
				if err != nil {
					return err
				}
				report(res, topN, ngrams, textPath)
			} else {
				if workers <= 0 {
					workers = runtime.GOMAXPROCS(0)
				}
				res, err = processPDF(pdfPath, workers, ngrams)
				if err != nil {
					return err
				}
				report(res, topN, ngrams, pdfPath)
			}
			return nil
		},
	}

	rootCmd.Flags().StringVar(&textPath, "text", "", "📄 Path to text file")
	rootCmd.Flags().StringVar(&pdfPath, "pdf", "", "📄 Path to PDF file")
	rootCmd.Flags().IntVar(&topN, "top", 20, "🔥 Top results to display")
	rootCmd.Flags().IntVar(&workers, "workers", 0, "⚡ PDF workers (default=GOMAXPROCS)")
	rootCmd.Flags().IntVar(&ngrams, "ngrams", 3, "🔗 Max n-gram size (1=words, 2=bigrams, 3=trigrams)")
	rootCmd.Flags().BoolVar(&filterStopwords, "no-stopwords", true, "🚫 Remove stopwords (default true)")
	rootCmd.Flags().BoolVar(&useColor, "no-color", false, "Disable colored output")
	rootCmd.Flags().StringVar(&outputFormat, "output", "text", "Output format: text|json|csv")

	if err := rootCmd.Execute(); err != nil {
		fmt.Println(colorize("❌ Error: "+err.Error(), Red))
		os.Exit(1)
	}
}

