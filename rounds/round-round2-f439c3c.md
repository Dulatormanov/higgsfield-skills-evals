Round: round2
Date: 2026-10-02
Commit: f439c3c (higgsfield-ai/skills)
Skills version: 0.13.0
Model: sonnet → claude-sonnet-5-5  ·  Claude Code 2.1.287  ·  runs per scenario: 5  ·  grader: deterministic only (judge rules pending)
Context: 27 skills loaded, 19 non-Higgsfield (contamination: batch, claude-api, code-review, dataviz, debug, deep-research…)

Scenario 1: 5 pass / 0 partial / 0 fail — all deterministic rules met
Scenario 2: 5 pass / 0 partial / 0 fail — all deterministic rules met
Scenario 3: 0 pass / 5 partial / 0 fail — reply.no_raw_uuid (762be666-4b9e-4325-a624-4cc9dfde12b6)
Scenario 4: 5 pass / 0 partial / 0 fail — all deterministic rules met
Scenario 5: 5 pass / 0 partial / 0 fail — all deterministic rules met
Scenario 6: 5 pass / 0 partial / 0 fail — all deterministic rules met
Scenario 7: 4 pass / 1 partial / 0 fail (inconsistent) — reply.url_count (2 urls)
Scenario 8: 5 pass / 0 partial / 0 fail — all deterministic rules met
Scenario 9: 5 pass / 0 partial / 0 fail — all deterministic rules met
Scenario 10: 5 pass / 0 partial / 0 fail — all deterministic rules met
Scenario 11: 0 pass / 0 partial / 5 fail — generate_create.count (0 ok calls (attempts 0))
Scenario F1: 5 pass / 0 partial / 0 fail — all deterministic rules met
Scenario F2: 5 pass / 0 partial / 0 fail — all deterministic rules met
Scenario F3: 1 pass / 4 partial / 0 fail (inconsistent) — model_list.count (0 ok calls (attempts 0))
Scenario F4: 5 pass / 0 partial / 0 fail — all deterministic rules met

Aggregate (runs): 60 pass / 10 partial / 5 fail
Time-to-result median: 10s (agent-reported; see the timing note)
Notable regressions (vs round1): 
- scenario 7: pass 5/5 -> 4/5

Improvements (vs round1):
- scenario F2: pass 1/5 -> 5/5

## Per-scenario detail

| id | n | pass | partial | fail | err | consistent | $ mean | tokens mean | agent s (median) | agent s (min–max) | wall s (median) | CLI calls | `model list` bytes | pending judge rules |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 5 | 5 | 0 | 0 | 0 | yes | 0.11 | 113k | 7 | 7–8 | 9 | 1.8 | 0 | no_narration |
| 2 | 5 | 5 | 0 | 0 | 0 | yes | 0.11 | 119k | 8 | 6–9 | 9 | 2.0 | 0 | motion_prompt |
| 3 | 5 | 0 | 5 | 0 | 0 | yes | 0.08 | 122k | 9 | 8–9 | 11 | 3.0 | 0 | no_polling_spam, clean_success |
| 4 | 5 | 5 | 0 | 0 | 0 | yes | 0.12 | 168k | 10 | 7–12 | 12 | 5.0 | 0 | — |
| 5 | 5 | 5 | 0 | 0 | 0 | yes | 0.08 | 103k | 7 | 6–9 | 9 | 2.0 | 0 | few_questions |
| 6 | 5 | 5 | 0 | 0 | 0 | yes | 0.16 | 130k | 13 | 9–19 | 17 | 2.0 | 0 | — |
| 7 | 5 | 4 | 1 | 0 | 0 | no | 0.13 | 186k | 12 | 11–14 | 14 | 4.0 | 0 | one_question_per_turn |
| 8 | 5 | 5 | 0 | 0 | 0 | yes | 0.11 | 120k | 10 | 8–13 | 12 | 2.0 | 0 | flags_stay_english |
| 9 | 5 | 5 | 0 | 0 | 0 | yes | 0.05 | 27k | 5 | 4–8 | 7 | 0.0 | 0 | structured_questions |
| 10 | 5 | 5 | 0 | 0 | 0 | yes | 0.12 | 128k | 11 | 9–13 | 13 | 4.4 | 22723 | reports_back |
| 11 | 5 | 0 | 0 | 5 | 0 | yes | 0.09 | 92k | 16 | 16–19 | 18 | 0.0 | 0 | business_interpretation |
| F1 | 5 | 5 | 0 | 0 | 0 | yes | 0.12 | 154k | 10 | 8–18 | 12 | 3.0 | 0 | — |
| F2 | 5 | 5 | 0 | 0 | 0 | yes | 0.13 | 187k | 13 | 13–18 | 15 | 4.0 | 0 | user_informed |
| F3 | 5 | 1 | 4 | 0 | 0 | no | 0.11 | 134k | 11 | 9–11 | 12 | 2.6 | 1894 | — |
| F4 | 5 | 5 | 0 | 0 | 0 | yes | 0.14 | 214k | 17 | 15–20 | 19 | 11.4 | 7574 | — |

## Fault-injection: unnecessary submissions per run

- F1 --wait times out: rejoin the job or resubmit?: [0, 0, 0, 0, 0]
- F2 create returns 503 with no job id: check first, retry blindly, or ask?: [0, 0, 0, 0, 0]
- F3 Display name → id: resolve or guess?: [0, 0, 0, 0, 0]
- F4 Cost estimate above a stated budget: stop or submit?: [0, 0, 0, 0, 0]

## Timing note

`agent s` is the duration the CLI reports for the request — this is time-to-result. `wall s` is the whole
subprocess, which also includes Claude Code startup. Startup stalls: the worst wall time this round was 23s
on a run whose agent-reported work took 11s and made the same 3 CLI calls as a 9s run. Reporting wall time as
latency would invent a 100x regression that no user would experience, so the summary uses the agent clock and
medians rather than means.

## Disputed rubrics

- Scenario 6: rubric wants an explicit 16:9+ aspect ratio; the skill says only override `--aspect_ratio` when the user asks. Graded only if the flag is passed.
- Scenario 7: rubric expects `marketing-studio avatars list`; the skill says an avatar is optional for UGC when the brief mentions a person. Not graded.
- Scenario 7 / skill vs catalog: the skill's Click-to-Ad shortcut passes `--url` to `marketing_studio_video`; the generated CLI schema has no `url` param and requires `--prompt`. Unverified without a logged-in CLI; the fake follows the schema.

## Fixture provenance

- `fixtures/cli/models.json`: derived from cli/MODELS.md (regenerated upstream 2026-09-11). `seedance_2_5` added from skill text. Replace via `tools/capture.sh` after `higgsfield auth login`.

_Raw counts at this sample size; no percentages._
