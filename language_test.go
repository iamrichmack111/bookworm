package main

import (
	"encoding/json"
	"strings"
	"testing"
)

func TestSplitSentencesPreservesQuestionMark(t *testing.T) {
	got := splitSentences("What is Bookworm? It analyzes text. Why Go?")
	want := []string{"What is Bookworm?", "It analyzes text.", "Why Go?"}
	if len(got) != len(want) {
		t.Fatalf("got %d sentences, want %d: %#v", len(got), len(want), got)
	}
	for i := range want {
		if got[i] != want[i] {
			t.Fatalf("sentence %d = %q, want %q", i, got[i], want[i])
		}
	}
}

func TestProcessTextChunkExtractsQuestions(t *testing.T) {
	filterStopwords = false
	res := processTextChunk("Bookworm works. Does it find questions? Yes!", 2)
	if len(res.questions) != 1 || res.questions[0] != "Does it find questions?" {
		t.Fatalf("questions = %#v", res.questions)
	}
}

func TestCleanToken(t *testing.T) {
	if got := cleanToken("(Bookworm!),"); got != "bookworm" {
		t.Fatalf("cleanToken = %q, want bookworm", got)
	}
}

func TestJSONResultIsStructured(t *testing.T) {
	filterStopwords = false
	res := processTextChunk("Bookworm analyzes books. Does it work?", 1)
	b, err := json.Marshal(res)
	if err != nil {
		t.Fatal(err)
	}
	s := string(b)
	for _, key := range []string{"sentence_count", "word_count", "unique_word_count", "lexical_diversity", "questions", "strong_sentences", "proper_nouns"} {
		if !strings.Contains(s, `"`+key+`"`) {
			t.Fatalf("JSON missing %q: %s", key, s)
		}
	}
}

func TestFreqToNoteRejectsNonPositiveFrequency(t *testing.T) {
	if got := freqToNote(0, 432); got != "N/A" {
		t.Fatalf("freqToNote = %q, want N/A", got)
	}
}

func TestMarshalJSONSortsStrongSentencesDescending(t *testing.T) {
	pr := partialResult{
		ngrams: map[string]int{"test": 1},
		strongSents: []scoredSentence{
			{text: "low", score: 5},
			{text: "high", score: 20},
			{text: "medium", score: 10},
		},
	}

	data, err := json.Marshal(pr)
	if err != nil {
		t.Fatal(err)
	}

	var out struct {
		StrongSentences []struct {
			Text  string `json:"text"`
			Score int    `json:"score"`
		} `json:"strong_sentences"`
	}

	if err := json.Unmarshal(data, &out); err != nil {
		t.Fatal(err)
	}

	if len(out.StrongSentences) != 3 {
		t.Fatalf("expected 3 sentences, got %d", len(out.StrongSentences))
	}

	got := []int{
		out.StrongSentences[0].Score,
		out.StrongSentences[1].Score,
		out.StrongSentences[2].Score,
	}

	want := []int{20, 10, 5}

	for i := range want {
		if got[i] != want[i] {
			t.Fatalf("expected scores %v, got %v", want, got)
		}
	}
}
