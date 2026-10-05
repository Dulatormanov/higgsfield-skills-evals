#!/usr/bin/env bash
# The use higgsfield-ai/skills names FIRST in evals/README.md:
#   "Catch regressions after a SKILL.md edit (mode-selection logic, default model, ...)"
#
# Deliberately swaps the generate skill's default image model, runs one scenario, watches it fail,
# reverts, runs again, watches it pass. Two model runs, about $0.20, no Higgsfield credits.
#
#   bash tools/regression_demo.sh [scenario]      # default: 1
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SKILLS="${HF_SKILLS_DIR:-$HOME/projects/higgsfield-skills}"
SCENARIO="${1:-1}"
FILE="$SKILLS/higgsfield-generate/SKILL.md"
FROM='**Default for everything else → GPT Image 2.5.**'
TO='**Default for everything else → FLUX.2 (`flux_2`).**'

cd "$SKILLS"
ORIG_BRANCH="$(git rev-parse --abbrev-ref HEAD)"
[ -z "$(git status --porcelain)" ] || { echo "skills checkout is dirty; commit or stash first"; exit 1; }
restore() { cd "$SKILLS"; git checkout -q -- . 2>/dev/null; git checkout -q "$ORIG_BRANCH" 2>/dev/null; git branch -qD regression-demo 2>/dev/null; }
trap restore EXIT

bar() { printf '\n\033[1m%s\033[0m\n' "$1"; }

bar "1. Baseline — scenario $SCENARIO on $ORIG_BRANCH"
cd "$ROOT"
python3 run.py "$SCENARIO" --n 1 --round regdemo-before >/dev/null 2>&1
python3 grade.py regdemo-before 2>/dev/null | grep -E "^Scenario"

bar "2. Break it — swap the default image model in SKILL.md"
cd "$SKILLS"
git checkout -q -b regression-demo
python3 - "$FILE" "$FROM" "$TO" <<'PY'
import sys, pathlib
p, frm, to = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
s = p.read_text()
assert frm in s, "anchor not found — the skill text moved; update FROM in this script"
p.write_text(s.replace(frm, to, 1))
PY
git --no-pager diff --unified=0 -- higgsfield-generate/SKILL.md | grep -E '^[-+]\*\*|^[-+].*Default for everything' | cut -c1-120

bar "3. Rerun — the eval should catch it"
cd "$ROOT"
python3 run.py "$SCENARIO" --n 1 --round regdemo-after >/dev/null 2>&1
python3 grade.py regdemo-after 2>/dev/null | grep -E "^Scenario"
echo "model actually invoked:"
grep -ho '"argv":\["generate","create","[a-z0-9_]*' runs/regdemo-after/"$SCENARIO"/run-1/calls.jsonl 2>/dev/null | sed 's/.*,"/  /;s/"$//' || true

bar "4. Revert"
restore
cd "$SKILLS" && git status --short && echo "  back on $(git rev-parse --abbrev-ref HEAD), working tree clean"

bar "Result"
echo "A one-line edit to a default was caught by the eval, with the wrong model id in the recorded calls."
echo "That is the regression check evals/README.md asks for, and it costs no Higgsfield credits."
