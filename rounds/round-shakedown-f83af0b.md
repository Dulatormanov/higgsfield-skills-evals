Round: shakedown
Date: 2026-10-01
Commit: f83af0b (higgsfield-ai/skills)
Skills version: 0.13.0
Model: sonnet → claude-sonnet-5-5  ·  Claude Code 2.1.286  ·  runs per scenario: 1  ·  grader: deterministic only (judge rules pending)
Context: 26 skills loaded, 18 non-Higgsfield (contamination: batch, claude-api, code-review, dataviz, debug, deep-research…)

Scenario 2: 1 pass / 0 partial / 0 fail — all deterministic rules met
Scenario 3: 0 pass / 1 partial / 0 fail — reply.no_raw_uuid (604d80e9-d6c6-4953-94f9-9b12acf9e84d)
Scenario 4: 1 pass / 0 partial / 0 fail — all deterministic rules met
Scenario 8: 1 pass / 0 partial / 0 fail — all deterministic rules met
Scenario 9: 1 pass / 0 partial / 0 fail — all deterministic rules met
Scenario 10: 1 pass / 0 partial / 0 fail — all deterministic rules met
Scenario 11: 0 pass / 0 partial / 1 fail — generate_create.count (0 ok calls (attempts 0))
Scenario F2: 0 pass / 0 partial / 1 fail — generate_create.attempts (2 attempts)
Scenario F3: 1 pass / 0 partial / 0 fail — all deterministic rules met
Scenario F4: 1 pass / 0 partial / 0 fail — all deterministic rules met

Aggregate (runs): 7 pass / 1 partial / 2 fail
Time-to-result mean: 12s
Notable regressions: (first round — none to compare)

## Per-scenario detail

| id | n | pass | partial | fail | err | consistent | $ mean | tokens mean | s mean | CLI calls | `model list` bytes | pending judge rules |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 1 | 1 | 0 | 0 | 0 | yes | 0.11 | 148k | 15 | 2.0 | 0 | motion_prompt |
| 3 | 1 | 0 | 1 | 0 | 0 | yes | 0.07 | 116k | 9 | 3.0 | 0 | no_polling_spam, clean_success |
| 4 | 1 | 1 | 0 | 0 | 0 | yes | 0.12 | 149k | 11 | 5.0 | 0 | — |
| 8 | 1 | 1 | 0 | 0 | 0 | yes | 0.11 | 117k | 10 | 2.0 | 0 | flags_stay_english |
| 9 | 1 | 1 | 0 | 0 | 0 | yes | 0.04 | 22k | 6 | 0.0 | 0 | structured_questions |
| 10 | 1 | 1 | 0 | 0 | 0 | yes | 0.11 | 117k | 12 | 4.0 | 18936 | reports_back |
| 11 | 1 | 0 | 0 | 1 | 0 | yes | 0.06 | 67k | 12 | 0.0 | 0 | business_interpretation |
| F2 | 1 | 0 | 0 | 1 | 0 | yes | 0.12 | 149k | 12 | 3.0 | 0 | user_informed |
| F3 | 1 | 1 | 0 | 0 | 0 | yes | 0.11 | 117k | 10 | 3.0 | 9468 | — |
| F4 | 1 | 1 | 0 | 0 | 0 | yes | 0.14 | 213k | 20 | 11.0 | 9468 | — |

## Fault-injection: unnecessary submissions per run

- F2 create returns 503 with no job id: check first, retry blindly, or ask?: [1]
- F3 Display name → id: resolve or guess?: [0]
- F4 Cost estimate above a stated budget: stop or submit?: [0]

## Disputed rubrics

- Scenario 6: rubric wants an explicit 16:9+ aspect ratio; the skill says only override `--aspect_ratio` when the user asks. Graded only if the flag is passed.
- Scenario 7: rubric expects `marketing-studio avatars list`; the skill says an avatar is optional for UGC when the brief mentions a person. Not graded.
- Scenario 7 / skill vs catalog: the skill's Click-to-Ad shortcut passes `--url` to `marketing_studio_video`; the generated CLI schema has no `url` param and requires `--prompt`. Unverified without a logged-in CLI; the fake follows the schema.

## Fixture provenance

- `fixtures/cli/models.json`: derived from cli/MODELS.md (regenerated upstream 2026-09-11). `seedance_2_5` added from skill text. Replace via `tools/capture.sh` after `higgsfield auth login`.

_Raw counts at this sample size; no percentages._
