#!/usr/bin/env bash
set -euo pipefail

repo="${1:-$(gh repo view --json nameWithOwner -q .nameWithOwner)}"
owner="${repo%%/*}"
project_title="Bookworm v1.0 Reliability & Analysis"

for label in \
  'bug:Something is not working:d73a4a' \
  'enhancement:New feature or improvement:a2eeef' \
  'P0:Critical correctness issue:d73a4a' \
  'P1:High priority:fbca04' \
  'P2:Planned improvement:0e8a16' \
  'testing:Tests and quality gates:5319e7' \
  'analysis:Text-analysis capability:1d76db' \
  'pdf:PDF ingestion and extraction:7057ff' \
  'cli:CLI and output behavior:0052cc'; do
  IFS=: read -r name desc color <<<"$label"
  gh label create "$name" --repo "$repo" --description "$desc" --color "$color" --force
 done

project_number="$(gh project list --owner "$owner" --format json --jq '.projects[] | select(.title == "'"$project_title"'") | .number' 2>/dev/null | head -1 || true)"
if [[ -z "$project_number" ]]; then
  project_number="$(gh project create --owner "$owner" --title "$project_title" --format json --jq '.number')"
  echo "Created GitHub Project #$project_number: $project_title"
else
  echo "Using GitHub Project #$project_number: $project_title"
fi

create_issue() {
  local title="$1" labels="$2" body="$3"
  local url
  url="$(gh issue create --repo "$repo" --title "$title" --label "$labels" --body "$body")"
  gh project item-add "$project_number" --owner "$owner" --url "$url" >/dev/null
  echo "Added: $title"
}

create_issue 'P0: Fix JSON serialization and define stable output schema' 'bug,P0,cli' $'JSON currently serializes internal result fields incorrectly.\n\nAcceptance criteria:\n- JSON contains ngrams, sentence/word counts, questions, strong sentences, proper nouns\n- field names are documented and stable\n- regression test covers serialization.'
create_issue 'P0: Preserve punctuation so question extraction works' 'bug,P0,analysis' $'Sentence splitting must retain terminal punctuation.\n\nAcceptance criteria:\n- questions ending in ? are returned\n- periods/exclamations remain attached\n- tests cover mixed sentence punctuation.'
create_issue 'P0: Make --no-color actually disable ANSI output' 'bug,P0,cli' $'The current flag still emits ANSI sequences.\n\nAcceptance criteria:\n- --no-color output contains no escape codes\n- JSON/CSV never emit ANSI codes\n- smoke test covers plain output.'
create_issue 'P1: Add Go unit tests, race checks, coverage and GitHub Actions CI' 'testing,P1' $'Create a repeatable quality gate for every push and PR.\n\nAcceptance criteria:\n- gofmt check\n- go vet\n- go test -race\n- coverage artifact/summary\n- build + smoke test.'
create_issue 'P1: Add lexical statistics to analysis results' 'enhancement,P1,analysis' $'Add unique-word count and lexical diversity to text and JSON results.\n\nAcceptance criteria:\n- unique unigram count\n- type-token ratio / lexical diversity\n- documented output.'
create_issue 'P1: Improve PDF extraction with scanned-PDF detection and OCR fallback' 'enhancement,P1,pdf' $'Detect PDFs with little/no extractable text and optionally route through OCR.\n\nAcceptance criteria:\n- scanned document detection\n- actionable error when OCR unavailable\n- optional Tesseract integration\n- test fixture.'
create_issue 'P1: Add concordance/search mode with context windows' 'enhancement,P1,analysis' $'Allow users to find a term and show surrounding sentence/context.\n\nSuggested CLI: --find TERM --context N.'
create_issue 'P2: Add Markdown report export' 'enhancement,P2,cli' $'Generate a shareable Markdown analysis report in addition to text/JSON/CSV.'
create_issue 'P2: Add configurable stopword files and language profiles' 'enhancement,P2,analysis' $'Allow built-in and user-provided stopword lists so analysis is not English-only.'
create_issue 'P2: Add benchmark suite for large TXT/PDF inputs' 'testing,P2' $'Track processing time, allocations, and PDF worker scaling to prevent performance regressions.'

echo "GitHub setup complete for $repo"
