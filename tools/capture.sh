#!/usr/bin/env bash
# Capture real CLI output into fixtures/captured/ once `higgsfield auth login` + `workspace set` work.
# Read-only commands only; nothing here spends credits. The fake CLI still reads fixtures/cli/*.json —
# after capturing, compare shapes and update tools/derive_fixtures.py (TODO: normalizer) so models.json
# comes from the capture instead of MODELS.md, then drop the `models supplement` entry for seedance_2_5.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/fixtures/captured"; mkdir -p "$OUT"
REAL="${REAL_HIGGSFIELD:-$(command -v higgsfield || true)}"
case "$REAL" in *higgsfield-skills-evals/bin/*|"") echo "need the real CLI: npm i -g @higgsfield/cli, or REAL_HIGGSFIELD=/path/to/higgsfield"; exit 1;; esac
echo "capturing from $REAL -> $OUT"
cap() { local name="$1"; shift; if "$REAL" "$@" --json > "$OUT/$name.json" 2> "$OUT/$name.err"; then echo "  ok   $name"; else echo "  FAIL $name ($(head -c 120 "$OUT/$name.err"))"; fi; }
cap account-status account status
cap model-list model list
# Every id in the live list, plus ids the skills invoke that `model list` does not return.
# `model get` resolves more than `model list` shows (aliases like nano_banana_2 -> nano_banana_pro,
# and unlisted ids like marketing_studio_video), so the list alone is not a complete catalog.
EXTRA="nano_banana_2 marketing_studio_video marketing_studio_image soul_cinema_studio cinematic_studio_video_4_0 cinematic_studio_3_0"
IDS=$(python3 -c "import json;print(' '.join(m['job_type'] for m in json.load(open('$OUT/model-list.json'))))")
for id in $IDS $EXTRA; do
  [ -f "$OUT/model-get-$id.json" ] && continue        # resumable: skip what we already have
  cap "model-get-$id" model get "$id"
  sleep 0.2
done
cap workflow-list workflow list
for wf in draw_to_video reframe; do cap "workflow-get-$wf" workflow get "$wf"; done
cap preset-list-video-explainer preset list video-explainer
cap preset-list-soul-v2 preset list soul-v2
cap voices-list voices list
for n in avatars products hooks settings ad-references brand-kits ad-formats; do cap "marketing-studio-$n-list" marketing-studio "$n" list; done
cap soul-id-list soul-id list
"$REAL" --version > "$OUT/version.txt" 2>&1
date -u +%Y-%m-%dT%H:%M:%SZ > "$OUT/captured_at.txt"
echo "done. Next: diff shapes against fixtures/cli/*.json and wire the normalizer."
