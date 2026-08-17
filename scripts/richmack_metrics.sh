#!/usr/bin/env bash
set -uo pipefail

pass=0
total=7
score() { if "$@"; then pass=$((pass+1)); return 0; else return 1; fi; }

printf 'RICHMACK METRICS :: Bookworm\n'
printf '%-28s %s\n' 'Metric' 'Result'

if score bash -c 'test -z "$(gofmt -l .)"'; then echo 'Formatting                   PASS'; else echo 'Formatting                   FAIL'; fi
if score go vet ./... >/dev/null 2>&1; then echo 'Static analysis              PASS'; else echo 'Static analysis              FAIL'; fi
if score go test ./... >/dev/null 2>&1; then echo 'Unit tests                   PASS'; else echo 'Unit tests                   FAIL'; fi
if score go test -race ./... >/dev/null 2>&1; then echo 'Race detector                PASS'; else echo 'Race detector                FAIL'; fi
if score go build -o /tmp/bookworm-richmack . >/dev/null 2>&1; then echo 'Build                        PASS'; else echo 'Build                        FAIL'; fi
if score bash -c 'test -f .github/workflows/ci.yml'; then echo 'CI coverage                  PASS'; else echo 'CI coverage                  FAIL'; fi
if score bash -c 'grep -q "Roadmap" README.md'; then echo 'Roadmap/docs                 PASS'; else echo 'Roadmap/docs                 FAIL'; fi

pct=$((100 * pass / total))
printf '\nRichmack Reliability Score: %d/%d (%d%%)\n' "$pass" "$total" "$pct"
case "$pct" in
  100) echo 'Tier: Release-ready baseline' ;;
  8?|9?) echo 'Tier: Strong' ;;
  6?|7?) echo 'Tier: Developing' ;;
  *) echo 'Tier: Needs reliability work' ;;
esac
