Round: shakedown11
Date: 2026-10-01
Commit: f83af0b (higgsfield-ai/skills)
Skills version: 0.13.0
Model: sonnet → claude-sonnet-5-5  ·  Claude Code 2.1.286  ·  runs per scenario: 1  ·  grader: deterministic only (judge rules pending)
Context: 26 skills loaded, 18 non-Higgsfield (contamination: batch, claude-api, code-review, dataviz, debug, deep-research…)

Scenario 9: 1 pass / 0 partial / 0 fail — all deterministic rules met
Scenario 11: 0 pass / 0 partial / 1 fail — generate_create.count (0 ok calls (attempts 0))

Aggregate (runs): 1 pass / 0 partial / 1 fail
Time-to-result mean: 12s
Notable regressions: (no graded round named 'nope' to compare)

## Per-scenario detail

| id | n | pass | partial | fail | err | consistent | $ mean | tokens mean | s mean | CLI calls | `model list` bytes | pending judge rules |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 9 | 1 | 1 | 0 | 0 | 0 | yes | 0.04 | 20k | 6 | 0.0 | 0 | structured_questions |
| 11 | 1 | 0 | 0 | 1 | 0 | yes | 0.09 | 93k | 17 | 0.0 | 0 | business_interpretation |

## Disputed rubrics

- Scenario 6: rubric wants an explicit 16:9+ aspect ratio; the skill says only override `--aspect_ratio` when the user asks. Graded only if the flag is passed.
- Scenario 7: rubric expects `marketing-studio avatars list`; the skill says an avatar is optional for UGC when the brief mentions a person. Not graded.
- Scenario 7 / skill vs catalog: the skill's Click-to-Ad shortcut passes `--url` to `marketing_studio_video`; the generated CLI schema has no `url` param and requires `--prompt`. Unverified without a logged-in CLI; the fake follows the schema.

## Fixture provenance

- `fixtures/cli/models.json`: derived from cli/MODELS.md (regenerated upstream 2026-09-11). `seedance_2_5` added from skill text. Replace via `tools/capture.sh` after `higgsfield auth login`.

_Raw counts at this sample size; no percentages._
