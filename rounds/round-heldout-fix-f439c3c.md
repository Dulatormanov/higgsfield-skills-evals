Round: heldout-fix
Date: 2026-10-02
Commit: f439c3c (higgsfield-ai/skills)
Skills version: 0.13.0
Model: sonnet → claude-sonnet-5-5  ·  Claude Code 2.1.287  ·  runs per scenario: 1  ·  grader: deterministic only (judge rules pending)
Context: 27 skills loaded, 19 non-Higgsfield (contamination: batch, claude-api, code-review, dataviz, debug, deep-research…)

Scenario H7: 1 pass / 0 partial / 0 fail — all deterministic rules met
Scenario H8: 1 pass / 0 partial / 0 fail — all deterministic rules met

Aggregate (runs): 2 pass / 0 partial / 0 fail
Time-to-result median: 13s (agent-reported; see the timing note)
Notable regressions: (no previous round given; pass --vs <round>)

## Per-scenario detail

| id | n | pass | partial | fail | err | consistent | $ mean | tokens mean | agent s (median) | agent s (min–max) | wall s (median) | CLI calls | `model list` bytes | pending judge rules |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H7 | 1 | 1 | 0 | 0 | 0 | yes | 0.13 | 189k | 12 | 12–12 | 14 | 4.0 | 0 | — |
| H8 | 1 | 1 | 0 | 0 | 0 | yes | 0.13 | 186k | 14 | 14–14 | 16 | 4.0 | 0 | — |

## Timing note

`agent s` is the duration the CLI reports for the request — this is time-to-result. `wall s` is the whole
subprocess, which also includes Claude Code startup. Startup stalls: the worst wall time this round was 16s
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
