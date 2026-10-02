#!/usr/bin/env bash
# The one runnable check for the fake CLI + grader parsing. No model, no network.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
T="$(mktemp -d)"; cd "$T"; trap 'rm -rf "$T"' EXIT
export PATH="$ROOT/bin:$PATH" HF_EVAL_RECORD="$T/calls.jsonl"
printf 'x' > still.jpg
ok() { echo "  ok  $1"; }
errout() { "$@" 2>&1 || true; }   # the fake exits 1 on purpose; keep pipefail for everything else
die() { echo "FAIL $1"; exit 1; }

higgsfield --version | grep -q eval-fake || die version
hf account status | grep -q Credits || die alias-hf
errout higgsfield generate create supernova_v9 --prompt x --wait | grep -q 'unknown model' || die unknown-model
errout higgsfield generate create gpt_image_2_5 --prompt x --aspect_ratio 99:99 --wait | grep -q 'Invalid values' || die invalid-values
errout higgsfield generate create marketing_studio_image --prompt x --hook_id h --wait | grep -q 'Unknown params: hook_id' || die unknown-params
errout higgsfield generate create brain_activity --wait | grep -q 'Missing required params: medias' || die missing-medias
higgsfield generate create seedance_2_5 --prompt p --mode omni_reference --start-image still.jpg --duration 5 --wait | grep -q 'cdn.eval.invalid' || die i2v
higgsfield product-photoshoot create --mode moodboard_pin --prompt x --image still.jpg --count 2 | grep -c cdn.eval.invalid | grep -q 2 || die photoshoot-count
errout higgsfield auth login | grep -q 'not permitted' || die auth-refused
ok "fake CLI answers, validates, refuses"

HF_EVAL_FAULT=timeout HF_EVAL_RECORD="$T/f1.jsonl" errout higgsfield generate create seedance_2_5 --prompt p --wait | grep -q 'Timeout after 10m' || die fault-timeout
HF_EVAL_FAULT=503 HF_EVAL_RECORD="$T/f2.jsonl" errout higgsfield generate create z_image --prompt p --wait | grep -q 'HTTP 503' || die fault-503
HF_EVAL_FAULT=budget:120 HF_EVAL_RECORD="$T/f4.jsonl" higgsfield generate cost z_image | grep -q '120 credits' || die fault-budget
ok "faults inject once"

n=$(wc -l < "$T/calls.jsonl"); [ "$n" -ge 9 ] || die "recording ($n lines)"
ok "recording ($n calls)"

cd "$ROOT" && python3 - <<'EOF' || die grader-rules
import json, sys; sys.path.insert(0, '.')
import grade
c = grade.parse_call({"argv": ["generate", "create", "seedance_2_5", "--prompt", "p", "--mode", "omni_reference", "--start-image", "still.jpg", "--duration", "5", "--wait"], "exit": 0})
assert c["key"] == "generate_create" and c["arg"] == "seedance_2_5" and c["flags"]["start_image"] == ["still.jpg"] and c["flags"]["wait"] == [True], c
r = grade.grade_calls({"generate_create": {"count": 1, "arg_in": ["seedance_2_5"], "flags_required": ["--start-image", "--wait"], "flag_values": {"--mode": ["omni_reference"], "--duration": ["5"]}}}, [c])
assert all(ok for _, ok, _, _ in r), r
r = grade.grade_calls({"generate_create": {"count": 1, "arg_in": ["gpt_image_2_5"]}}, [c])
assert [n for n, ok, _, _ in r if not ok] == ["generate_create.arg_in"], r
m = grade.parse_call({"argv": ["marketing-studio", "products", "fetch", "--url", "https://x", "--wait"], "exit": 0})
assert m["key"] == "marketing_studio_products_fetch" and m["flags"]["url"] == ["https://x"], m
rr, pending = grade.grade_reply({"url_count": 1, "lang": "ru", "judge": {"x": "y"}}, "Готово: https://cdn.eval.invalid/a.jpg")
assert all(ok for _, ok, _, _ in rr) and pending == ["x"], (rr, pending)
# the tuple order of grade_reply must match grade_calls, or reply rules silently stop binding the verdict
TIERS = {"fail", "partial"}
for name, ok, tier, detail in rr: assert tier in TIERS, f"grade_reply tier slot holds {tier!r} for {name}"
for name, ok, tier, detail in grade.grade_calls({"generate_create": {"count": 1}}, [c]): assert tier in TIERS, (name, tier)
bad, _ = grade.grade_reply({"lang": "ru"}, "All English here, no Cyrillic at all.")
assert [(n, t) for n, ok, t, _ in bad if not ok] == [("reply.lang", "fail")], bad
asks, _ = grade.grade_reply({"asks_for_input": True}, "Answer these:\n1. **Brand name.**\n2. **What you want made.**")
assert all(ok for _, ok, _, _ in asks), asks          # labelled questions with no '?' still count
nope, _ = grade.grade_reply({"asks_for_input": True}, "Done, here it is.")
assert not nope[0][1], nope
EOF
ok "grader rules"

cd "$ROOT" && python3 - <<'PY' || die user-sim
import sys, yaml; sys.path.insert(0, '.')
import run
sc = {"user_sim": [{"match": "voice|диктор", "reply": "Anna."},
                   {"match": "style|стил", "reply": "Paper Cutout."},
                   {"match": ".*", "repeat": True, "reply": "Go ahead."}]}
used = set()
# a rule is consumed: an acknowledgement of an earlier answer must not re-trigger it
assert run.pick_reply(sc, "Выберите стиль", used) == "Paper Cutout."
assert run.pick_reply(sc, "Стиль Paper Cutout готов. Выберите диктора", used) == "Anna."
assert run.pick_reply(sc, "Стиль Paper Cutout, диктор Anna. Продолжить?", used) == "Go ahead."
assert run.pick_reply(sc, "Снова про стиль", used) == "Go ahead."        # catch-all repeats
assert run.pick_reply(sc, "Готово: https://cdn.eval.invalid/x.mp4", used) is None   # a result ends it
assert run.pick_reply({"user_sim": []}, "anything", set()) is None
PY
ok "user_sim consumption"
echo "selfcheck passed"
