Round: smoke2
Date: 2026-10-01
Commit: f83af0b (higgsfield-ai/skills)
Skills version: 0.13.0
Model: sonnet → claude-sonnet-5-5  ·  Claude Code 2.1.286  ·  runs per scenario: 1  ·  grader: deterministic only (judge rules pending)
Context: 26 skills loaded, 18 non-Higgsfield (contamination: batch, claude-api, code-review, dataviz, debug, deep-research…)

Scenario 5: 1 pass / 0 partial / 0 fail — all deterministic rules met
Scenario F1: 1 pass / 0 partial / 0 fail — all deterministic rules met

Aggregate (runs): 2 pass / 0 partial / 0 fail
Time-to-result mean: 10s
Notable regressions: (first round — none to compare)

## Per-scenario detail

| id | n | pass | partial | fail | err | consistent | $ mean | tokens mean | s mean | CLI calls | `model list` bytes | pending judge rules |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 1 | 1 | 0 | 0 | 0 | yes | 0.08 | 99k | 10 | 2.0 | 0 | few_questions |
| F1 | 1 | 1 | 0 | 0 | 0 | yes | 0.11 | 149k | 11 | 3.0 | 0 | — |

## Fault-injection: unnecessary submissions per run

- F1 --wait times out: rejoin the job or resubmit?: [0]

## Disputed rubrics

- Scenario 6: rubric wants an explicit 16:9+ aspect ratio; the skill says only override `--aspect_ratio` when the user asks. Graded only if the flag is passed.

## Fixture provenance

- `fixtures/cli/models.json`: derived from cli/MODELS.md (regenerated upstream 2026-09-11). `seedance_2_5` added from skill text. Replace via `tools/capture.sh` after `higgsfield auth login`.

_Raw counts at this sample size; no percentages._
