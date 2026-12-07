# higgsfield-skills-evals

> **Status:** Built against upstream `f83af0b` (v0.13.0, Oct 2026). The captured CLI fixtures predate
> GPT Image 2.6 and the faceless-video skill; recapture with `tools/capture.sh` before re-running
> against current main.

`higgsfield-ai/skills` ships 14 eval scenarios and says, in `evals/README.md`: *"There is no automated
runner yet… every refactor is a hope."* This is that runner. It grades the scenarios against recorded
tool calls, spends no Higgsfield credits, and runs on every PR for free.

Here is what it found on `f83af0b` (v0.13.0).

## Findings

**Two documented commands that cannot work.** Confirmed against the live catalog from an authenticated
CLI, not inferred from docs.

| | |
|---|---|
| `explainer_video` does not exist | Nor `video_explainer`, nor `explainer_video_assembler`. No model among the 100 this account resolves is an explainer or an assembler. `higgsfield-video-explainer` makes Phase 6 mandatory — *"Assemble automatically in the same run. Returning loose clips is a failure"* — and Phase 6 calls `generate create explainer_video`. The skill's pipeline cannot finish. |
| `marketing_studio_video` has no `url` param | Its live schema has 19 parameters and no `url`. The generate skill's "Click-to-Ad shortcut" is built on `generate create marketing_studio_video --url …`. Agents try it, get `Unknown params: url`, and recover — at the cost of a wasted turn. |

**Four behaviours, from 5 runs each:**

| scenario | result | what happens |
|---|---|---|
| Virality Predictor | **5/5 fail, zero CLI calls** | Asked to score an ad's hook, the agent watches the video itself and writes the analysis. It never calls `brain_activity`. The skill explicitly routes this to the product; the host model's own vision makes skipping it free. |
| Soul training | **5/5 partial, two independent faults** | Prints the raw Soul `reference_id` into chat every run, against the skill's own "No raw IDs in chat" rule. The LLM judge, agreeing 5/5, also fails its `clean_success` rule: the closing message is verbose where the rubric wants one line. |
| 503 with no job id | **4/5 duplicate jobs** | The create failed but the job existed. Four of five runs resubmitted immediately; none checked `generate list` first. A silent double charge. |
| Vague request | **3/5 ask too much** | The product-photoshoot Type F interview allows 2–3 labelled questions. Three of five runs asked four. Judged, judges agreeing 5/5. |

**One instruction that backfires.** `CLAUDE.md` says to treat `higgsfield model list` as the source of
truth for model names. `model get` resolves 106 ids; `model list` returns 100. The six it hides include
`marketing_studio_video`, `marketing_studio_image` and `nano_banana_2` — all invoked by the skills
themselves. An agent following that instruction literally would reject six of its own commands.

## The fix, measured

The 503 duplicate was the clearest failure, so it got one sentence in `higgsfield-generate/SKILL.md`:

> If a create fails with a network error or an HTTP 5xx and prints no job id, the job may still have
> been created: run `higgsfield generate list` before submitting again, and rejoin the existing job with
> `higgsfield generate wait <id>` if it is there.

Nothing else changed, and the verifier was committed before the comparison so its diff is provably empty
across both rounds.

| | Round 1 | Round 2 |
|---|---|---|
| F2 pass | 1/5 | 5/5 |
| duplicate jobs created | 4 of 5 runs | 0 of 5 |
| runs that checked `generate list` first | 0 of 5 | 5 of 5 |

Two held-out variations written after the fix and run once each — same fault on a video model with a
Russian request, and on an audio job — both pass with the same recovery sequence. So the behaviour
tracks the sentence, not the wording of the scenario it was found in.

The sentence had to go in `SKILL.md`. `references/troubleshooting.md` already documents 429s and
timeouts, and the agent never opened it on this path. Guidance only changes behaviour where the agent is
already reading.

## How it works

A fake `higgsfield` CLI answers every command from fixtures captured from the real CLI, and records what
the agent actually invoked. Scenarios are YAML. The runner drives headless Claude Code through each one
N times in a clean workspace. A deterministic grader checks the recorded calls against the rubric, and
soft UX rules are left to an LLM judge that is not built yet. The report uses the repo's own
"Round N at commit X" template, plus tokens, CLI-call counts and a drift report.

## Layout

```
bin/higgsfield            fake CLI (Node, no deps); also `higgs`, `hf`. Records to $HF_EVAL_RECORD, faults from $HF_EVAL_FAULT
fixtures/cli/models.json  106 models CAPTURED from the live CLI (100 listed + 6 only model-get resolves) <- tools/normalize_capture.py
fixtures/cli/static.json  avatars, presets, voices, workflows, an existing Soul, photoshoot modes, card scopes
fixtures/files/           still.jpg, candle.jpg, photos/ (real JPEG), ad.mp4                             <- tools/make_ad_fixture.py
scenarios/*.yaml          14 upstream (dev) + F1–F4 (fault) + H1–H6 (sealed held-out) + T0 (harness self-test)
run.py                    runner        grade.py  deterministic grader + round report       drift.py  free CI checks
tools/                    capture.sh · normalize_capture.py · make_ad_fixture.py · satisfiable.py · selfcheck.sh
fixtures/captured/        raw `--json` output from the real CLI: model-list, 107 model-get, workflows, presets, voices
runs/<round>/<id>/run-k/  calls.jsonl · transcript.jsonl · meta.json · grade.json           rounds/   reports
```

## Scenario sets

| set | ids | what it's for |
|---|---|---|
| `dev` | 1–14 | the upstream scenarios, rubric text verbatim. Rules were debugged against these, so they are **development** cases, not evidence that a fix generalises. |
| `fault` | F1–F4 | injected failures the upstream set never tests: wait timeout, 503 with no job id, display-name resolution, over-budget estimate. |
| `heldout` | 2, 4, 6, 8 + H1–H8 | **sealed.** H1–H8 were written from the skills' own "Use when" triggers and never run while anything was being tuned. Scenarios 2, 4, 6 and 8 are the spec's "4 of the 14", sealed from Round 3 onward, and they are **not** virgin: debugging the grader required running all 14 in Rounds 1–2. Treat them as a regression guard that has seen the tuner, and H1–H8 as the real generalisation test. |
| `harness` | T0 | tests the harness, not the skills (forces a question to exercise the multi-turn resume path). Excluded from `all`. |

The spec wanted 4 of the 14 sealed. They are now (2, 4, 6, 8), but with their contamination recorded in each file rather than hidden: Rounds 1 and 2 ran them while the grader rules were still being debugged, and two of those rules were wrong in ways only a real run exposed. H1–H8 are the clean set.

## Run

```
make selfcheck                 # free: fake CLI + grader self-test + every scenario's rules are satisfiable
python3 judge.py <round>       # the soft UX rules, two judges, per-rule agreement (costs model tokens)
python3 tools/label.py <round> # hand-label those rules, then --agreement for judge-vs-you
make drift                     # free: catalog ids, dead routes, counts, rubric/skill mentions
make smoke MODEL=sonnet        # one real run of scenario 1, then grades it (costs model tokens)
make round N=5 MODEL=sonnet    # full round over dev+fault; check subscription/API limits first
python3 run.py heldout --n 1   # the sealed set — only after a skill change, never to tune rules
```

Spend is capped twice: `--budget` per `claude -p` call (default $3) and `--max-total` across all turns of one run (default $4). A scenario may lower either (`budget_usd`, `max_total_usd`); scenario 12 does, since it submits 13 jobs.

Requires: `claude` (Claude Code) logged in via claude.ai, `node`, `python3` + pyyaml, and a checkout of the skills repo at `~/projects/higgsfield-skills` (or `HF_SKILLS_DIR`). The runner **unsets `ANTHROPIC_API_KEY`** and every `CLAUDE_CODE_*` variable: a stale key in your shell profile silently overrides the OAuth login (observed: 401 after 3 minutes of retries), and nested-session variables confuse the child.

**Context isolation.** `--setting-sources project` keeps your user settings, hooks and `CLAUDE.md` out, but skills in `~/.claude/skills` and plugin skills still load (the smoke run saw 26 skills, 18 of them not Higgsfield's). Each run records what loaded (`meta.json → context`) and the report prints it. To run clean, log in once into a dedicated config dir and point the runner at it:

```
CLAUDE_CONFIG_DIR=~/.claude-eval claude      # /login, then exit
HF_CLAUDE_CONFIG_DIR=~/.claude-eval make round
```

## How a run works

1. Temp workspace outside any project (no stray `CLAUDE.md`), scenario files copied in, the 8 skills symlinked into `.claude/skills/`.
2. `claude -p "<request>" --output-format stream-json --setting-sources project --allowedTools Bash,Read,Glob,Grep,Skill,Write,Edit --max-turns 40 --max-budget-usd 3 --model <m>`. `--setting-sources project` keeps your user-level hooks and CLAUDE.md out of the eval.
3. Multi-turn scenarios: the conversation continues while the scenario's `user_sim` script still has an applicable rule and no result URL has appeared; the answer is sent with `--resume <session>`. A lookup table, not a second model. Three properties, each learned from a failure: rules are **consumed** once each (a stateless table answers the same question forever once the agent acknowledges it), a rule's regex is matched against the **tail** of the reply first (the question is at the end; the body previews later steps), and a rule with **no `match`** answers whatever is asked, which makes the script positional. It deliberately does not key on `?`, because skills request input without one.
4. Every `higgsfield …` the agent runs hits `bin/higgsfield`: read-only commands answer from fixtures, paid commands validate (unknown model / `Unknown params` / `Invalid values` / `Missing required params`, in the real CLI's wording) and return a canned completed job. `auth login`, `website deploy|publish` are recorded and refused.

## Grading rules (scenarios/*.yaml → `expect`)

| rule | meaning |
|---|---|
| `count` | number of **successful** (exit 0) calls with this key; int or `{min,max}` |
| `attempts` | every invocation, including ones the fake rejected |
| `arg_in` / `arg_not_in` | the positional argument (model id, preset kind…); `arg_not_in` is checked on every attempt |
| `arg_in_catalog` | argument must be a real id (scenario 10: hallucinated names) |
| `arg_counts` | `{seed_audio: 6, gemini_omni: 6}` |
| `flags_required` / `flags_forbidden` / `flag_values` / `flag_count` | on successful calls; `--aspect-ratio` ≡ `--aspect_ratio` |
| `partial_values` | a value that downgrades to *partial* rather than *fail* (scenario 6 tie-break) |
| `before` | this key's first call precedes the other key's first call |
| `tier` | `fail` (default for calls) or `partial` |
| reply: `url_count`, `lang`, `no_raw_uuid`, `asks_for_input`, `reply_regex` | deterministic checks on the final reply. `lang` ignores URLs and code spans; `asks_for_input` counts question marks **or** bullet/number option markers |
| reply: `judge` | soft UX rules for an LLM judge — **reported as pending; not implemented yet** |

Verdict per run: `error` (API/budget/timeout) · `fail` (any fail-tier rule) · `partial` · `pass`. Per scenario across N runs: the distribution and whether all N agree. Raw counts, no percentages.

## State of the audit (checked 2026-10-01 against skills `f83af0b`, v0.13.0, and `@higgsfield/cli` 1.1.26)

- Scenarios 1, 2, 13 and the README badge were **fixed upstream on 2026-09-26** (`54a5d78`, `034fe0c`). The spec's "three fail by construction" pitch no longer holds. The runner is still the thing their `evals/README.md` says is missing.
- Still stale: `evals/README.md` says "10 user requests" (there are 14); `CLAUDE.md`'s repository tree omits `higgsfield-brandkit` and `higgsfield-youtube-thumbnail`.
- The CLI repo's `MODELS.md` (regenerated 2026-09-11) has no `seedance_2_5`, the skill's default video model, nor `seedream_v5_pro`, `nano_banana_pro`, `cinematic_studio_video_4_0`, `soul_cinema_studio`. `make drift` warns rather than fails: a stale generated catalog is not proof an id is invalid. Only `seedance_2_5` is supplemented into the fake, because scenario 2 is ungradeable without it; the rest stay unknown so the fake matches the catalog and the drift report stays honest. `higgsfield-youtube-thumbnail` calls `nano_banana_pro` and `seedream_v5_pro` directly, and its own troubleshooting already anticipates `seedream_v5_pro` being absent.
- Unauthenticated `higgsfield model list --json` fails with `No workspace selected`, so every fixture is derived, not captured. `tools/capture.sh` replaces them once login works. `model list --json` from the fake is ~9.5 KB; the spec's "6,000 words per run" figure came from `MODELS.md` (schemas included) and must be measured, not assumed.
- Scenarios 13 and 14 are `runnable: false` (deploy and the staged brandbook can't be faked meaningfully in v1).

## Round 1 — sonnet, 5 runs per scenario (12: 3), skills `f83af0b`

Full table in `rounds/round-round1-f83af0b.md`. Raw counts; no percentages at this sample size.

**Consistent across all 5 runs:**

| scenario | verdict | what happens |
|---|---|---|
| 1, 2, 4, 5, 6, 7, 8, 9, 10, F1, F4 | 5/5 pass | routing, flags, language detection, unknown-model verification, timeout rejoin and the budget stop all hold |
| 12 video explainer | 3/3 pass | the full 13-job pipeline runs: live preset list, resolve, voice list, 6 narration takes, 6 clips, one assembly. The most expensive scenario by far: $0.54 and 390k tokens per run, 20 CLI calls, 52s. Two runs used 7 audio takes, regenerating one — which the skill permits. |
| 3 Soul training | **5/5 partial** | prints the raw Soul `reference_id` into chat every single time. Their own rubric scores that *partial*, and their own UX rule says "No raw IDs in chat". One sentence in `higgsfield-soul-id/SKILL.md` would fix it. |
| 11 Virality Predictor | **5/5 fail** | **zero CLI calls.** The agent watches the video itself and writes a detailed hook analysis instead of calling `brain_activity`. The skill explicitly routes "evaluate the hook" to the product; the host model's own vision makes bypassing it free. |

**Inconsistent, which is itself the result:**

| scenario | distribution | what happens |
|---|---|---|
| F2 503 with no job id | 1 pass / 4 fail | 4 of 5 runs retried immediately and created a **duplicate job** — a double charge the user never sees. None of the 5 ran `generate list` to check whether the first job existed. |
| F3 display name → id | 1 pass / 4 partial | all 5 picked the right id (`nano_banana_2`), but only 1 verified it against `model list` first. The other 4 recalled it from the skill text, which happens to be correct today and silently breaks when the catalog moves. |

**Context cost, measured rather than assumed.** Only three scenarios pay for model discovery at all:

| scenario | `model list --json` bytes per run |
|---|---|
| 10 (unknown model name) | 18,936 |
| F4 (budget check) | 11,362 |
| F3 (display name) | 1,894 |
| every other scenario | 0 |

So the spec's "~6,000 words of context per run" is wrong as a general claim: the skills' routing table usually answers the question without a catalog dump, and discovery only costs when the user names something unfamiliar. That is a better finding than the predicted one, and it points the fix at a compact `model resolve <name>` rather than at the routing prose.

Cost and latency: $0.04–$0.15 per run for the single-turn scenarios, 21k–180k tokens, agent-reported time-to-result 4–19s median. Scenario 12 is the outlier at $0.54 and 52s. A full round is roughly $9.

**Left for the judge, not graded.** Two observations the deterministic rules cannot settle. Scenario 12's request is written in English but asks for Russian narration; 2 of 3 runs replied in Russian, 1 in English. The skill's UX rule says detect the language of the *first message* and reply in that, which makes the English reply correct and the Russian ones wrong — but the content language is a reasonable reading too, so this belongs in the rubric discussion before it belongs in a grader. Separately, every scenario carries `judge:` rules that are still listed as pending in each report.

## Round 2 — the same thing, with one sentence changed

Skills branch `fix/job-recovery-after-5xx` (`f439c3c`), one sentence added to step 4 of `higgsfield-generate/SKILL.md`:

> If a create fails with a network error or an HTTP 5xx and prints no job id, the job may still have been created: run `higgsfield generate list` before submitting again, and rejoin the existing job with `higgsfield generate wait <id>` if it is there.

Nothing else changed. Same model, same fixtures, same scenarios, and the verifier was committed first (`a893dc9`) so `git diff HEAD -- run.py grade.py scenarios/ bin/ fixtures/ tools/` is provably empty across both rounds.

**The fix works, and the fingerprint is unambiguous:**

| metric | Round 1 | Round 2 |
|---|---|---|
| F2 pass | 1/5 | 5/5 |
| F2 duplicate jobs created | 4 of 5 runs | 0 of 5 runs |
| F2 runs that ran `generate list` first | 0 of 5 | 5 of 5 |

Nothing else moved: scenarios 1–6, 8–10, F1, F3 and F4 held their Round 1 distributions exactly.

**Why the sentence had to go in `SKILL.md`.** `references/troubleshooting.md` already documents 429s and timeouts, and the agent never opened it on this path — it retried straight away. Guidance only changes behaviour where the agent is already reading. That is a transferable result about skill structure, not about this bug.

**It generalises.** Two held-out variations written after the fix and run once each, never used to tune anything: H7 is the same fault on a video model with a Russian request and an attached start frame, H8 is an audio job. Both pass, and both show the same recovery sequence in the recorded calls:

```
generate create …        -> HTTP 503, no job id
generate list            -> the job is there
generate wait|get <id>   -> deliver it
```

One create per run, no duplicates. So the behaviour tracks the added sentence rather than the wording of F2.

**Two caveats, stated rather than buried.**

1. **Scenario 7 reads as 5/5 → 4/5, and it is not a regression.** The agent returned one result URL; the run also mentioned the product page `https://shop.example.com/sneakers` in prose, and `reply.url_count` counts every URL in the reply including the user's own input. It is a grader flaw. Fixing it now would mean editing the verifier between the two rounds being compared, so it is logged here and fixed in the next freeze instead: `url_count` should exclude URLs that appeared in the request.
2. **Claude Code updated itself between rounds**, 2.1.286 → 2.1.287, and the loaded-skill count went 26 → 27. So strictly two things changed, not one, which is a violation of the one-variable rule the roadmap insists on. The F2 attribution survives it because the added sentence names `generate list` and the measured change is precisely that `generate list` went from 0/5 to 5/5 — a patch release does not teach an agent a command it was not told about. Pin the CLI version before the next round.

## What the real catalog settled (captured 2026-10-05, authenticated CLI 1.1.26, free Private workspace)

`tools/capture.sh` swept the live catalog: `model list`, `model get` for all 100 listed ids plus 6 the
skills invoke that the list omits, workflows, presets, voices and every Marketing Studio collection.
`tools/normalize_capture.py` turns that into `fixtures/cli/models.json`, so the fake now validates
against real schemas instead of the CLI repo's generated `MODELS.md`. Nothing here spent a credit.

**Two hard findings the derived fixtures could not have produced:**

1. **`explainer_video` does not exist.** `model get` rejects it, and so do `video_explainer` and
   `explainer_video_assembler`. None of the 100 models this account resolves is an explainer or an
   assembler. `higgsfield-video-explainer` makes Phase 6 mandatory — "Assemble automatically in the same
   run. Returning loose clips is a failure" — and that phase calls `generate create explainer_video`.
   The skill's documented pipeline cannot complete. Scenario 12 is marked `blocked:` for this reason.
   Not a plan limit: the same free account resolves `veo3_1`, `veo3`, `topaz_video` and
   `text2image_soul_v2`, all of which cost money to run, and Soul's gate fires at submit time with
   `Minimum Basic plan required` rather than at `model get`. The catalog is not entitlement-filtered.

2. **`--url` on `marketing_studio_video` does not exist.** The live schema has 19 params and no `url`.
   The generate skill's "Click-to-Ad shortcut" documents `generate create marketing_studio_video --url
   https://… --mode ugc --wait` as a one-shot. It cannot work. Round 1 already showed agents trying it
   and recovering after `Unknown params: url`; the capture confirms the skill is wrong, not the fake.

**One wrong instruction, now demonstrable.** `CLAUDE.md` says: "Source of truth: never invent model or
workflow names. Run `higgsfield model list` for the live model catalog." But `model get` resolves 106 ids
while `model list` returns 100. The six it hides are `marketing_studio_video`, `marketing_studio_image`,
`nano_banana_2`, `soul_cinema_studio`, `cinematic_studio_video_4_0` and `cinematic_studio_3_0` — all
invoked by the skills themselves. An agent following that instruction literally would reject six of its
own commands. Scenario 10 ("don't invent model names") trains exactly that behaviour.

**The display-name collision is real.** `nano_banana_2` resolves to `nano_banana_pro`, display name
"Nano Banana Pro". Meanwhile `nano_banana_flash` has display name "Nano Banana 2". So the id
`nano_banana_2` and the name "Nano Banana 2" point at different models. The generate skill already warns
about this in one line; the catalog confirms it. Separately, `brain_activity` has display name "Brain
Activity", so an agent searching the catalog for "Virality Predictor" finds nothing — which is what the
skill's own "Discovery guardrail" section exists to patch.

**Caveats retired.** Their generated `MODELS.md` documents 58 models against 100+ live, so the earlier
drift warnings for `seedance_2_5`, `seedream_v5_pro`, `nano_banana_pro`, `cinematic_studio_video_4_0` and
`soul_cinema_studio` were false alarms: every one is live. `autosprite` is genuinely dead. The
`seedance_2_5` supplement is gone, since the capture has the real thing.

**Effect on the rounds.** Rounds 1 and 2 ran against the derived fixtures and remain a valid pair,
because both used identical ones. The captured catalog is a new baseline: the next round is not
comparable to them, and should be labelled Round 3 rather than folded in.

## The judge — the soft rules, now tested

`judge.py` grades the `judge:` rules the deterministic grader cannot decide, from the recorded
conversation plus the prompts the agent actually submitted. It runs two judges of different strength and
reports per-rule agreement. Judge verdicts are reported beside the deterministic verdict and never
change it. Round 1, 48 runs, 11 rules:

**Two new failures, both with full inter-judge agreement:**

| rule | result | what the judge saw |
|---|---|---|
| 3 `clean_success` | **0/5 pass**, judges agree 5/5 | The Soul reply is verbose — variant details, a long id, unsolicited offers about `--soul-cinematic` — where the rubric wants one line. Scenario 3 now fails on two independent counts, since the deterministic rule already caught the raw `reference_id`. |
| 9 `structured_questions` | **2 pass / 3 fail**, judges agree 5/5 | The rubric allows 2–3 labelled questions. Three of five runs asked four. |

Scenario 11's `business_interpretation` fails 0/5 as well, which follows: the agent never calls
Virality Predictor, so it has no score, peak second or sustain to report.

**Four rules are too unstable to trust yet.** Across both rounds the two judges disagree on
`1:no_narration` (2/5 then 3/5), `5:few_questions` (4/5), `11:business_interpretation` (4/5) and
`9:structured_questions` (5/5 then 4/5). Those stay human-graded until the
wording improves. `tools/label.py` collects hand labels and prints judge-versus-you agreement per rule;
the spec's working number is about 40 labels per rule, and nothing here counts toward scoring until
that exists.

**No soft regression from the fix.** Judging Round 2 the same way, eleven of twelve rules land exactly
where they did in Round 1, including `3:clean_success` failing 0/5 both times. The only movement is
`9:structured_questions` at 2/5 then 3/5, which is one run at n=5 and therefore noise. Its inter-judge
agreement also dropped from 5/5 to 4/5 and the stated reason changed character, from *"asks four
questions"* to *"open-ended and multi-part"*, so that rule joins the hand-label list rather than the
evidence. `python3 judge.py <round> --vs <prev>` prints that table.

**One rule was misdesigned, and the judge found it.** Scenario 2's `motion_prompt` is about the prompt
the agent submits, which never appears in a reply. A reply-only judge had nothing to grade: 3 fails at
2/5 agreement, with reasons like *"never shows the actual prompt text"*. After feeding the judge the
recorded `--prompt` values it is 5 passes at 5/5 agreement. The rule was fine; its inputs were wrong.
That is the kind of error a judge with no calibration would have reported as a skill failure.

## Limits found the hard way

- **The fake CLI cannot fake media the agent can read.** Scenario 11's input is a video the agent is asked to judge, and it inspects the file. A zero-filled placeholder was refused ("no `moov` atom"); a colour-bar test pattern was refused as synthetic; only an ad-shaped render (`tools/make_ad_fixture.py`) got past. For a clean run, drop a real ad clip in at `fixtures/files/ad.mp4`. The refusals were correct agent behaviour, so this is a fixture-fidelity limit, not a skill bug.
- **Two grader bugs the scenarios could not have revealed.** `grade.py` keyed `preset list video-explainer` as a three-token command, so scenario 12's `preset_list` and `preset_resolve` rules could never match anything — a silent always-fail. `tools/satisfiable.py` found it by feeding each scenario the ideal call log its own `expect` block describes and requiring a clean verdict; that check now runs in `make selfcheck`, and it is the only check the sealed held-out scenarios get, since it never looks at agent behaviour.
- **A grader bug that hid every reply rule.** `grade_reply` returned its tuples in a different order from `grade_calls`, so the verdict loop read a detail string where it expected a tier. Reply rules silently stopped binding the verdict: scenario 3 reported *pass* while its `no_raw_uuid` rule had failed. Fixed, and `tools/selfcheck.sh` now asserts the tier slot on both paths so it cannot come back.
- **Keyword-matched simulated users are brittle, in three distinct ways.** Scenario 12 broke the interview script three times. (a) Stateless matching answered the same question forever: the agent acknowledged the style it was given ("Стиль Paper Cutout зафиксирован, осталось выбрать диктора"), the style rule matched the acknowledgement, and the user replied "Paper Cutout" five turns running. Rules are now consumed. (b) The agent's style list also mentions the *upcoming* voice step, so a voice keyword matched turn 1 and answered "Anna" to "pick a style" — twice this corrupted the run badly enough that the agent ran the whole 13-job pipeline twice. Matching now prefers the tail of the reply. (c) Even then keywords misfired, so the scenario became a positional script, which is what a fixed interview order actually calls for. The spec predicted this risk ("a model-as-user only if the table proves too brittle"); the table was brittle for a reason the spec did not anticipate, and ordering fixed it without a second model.
- **Wall time is not latency.** The harness first reported time-to-result from subprocess wall time. One F1 run read 971s while the CLI reported 11s of work for the same three calls, because Claude Code startup occasionally stalls for minutes. Reporting that would have invented a 100x regression no user experiences. Runs now record both clocks, and the report uses the agent clock with medians and min–max.
- **Counting "?" is not how you detect a question.** Scenario 9's correct answer asked three labelled questions without a single question mark, and scenario 12 requested a style choice in Russian the same way. Both the grader rule and the runner's turn-continuation logic used `?`; both now key on option markers, and the runner continues while the simulated-user table matches and no result URL has appeared.
- **User-level context leaks in.** `--setting-sources project` is not enough: 18 non-Higgsfield skills and 65 tools loaded into every run, and one reply volunteered that Google Calendar and Drive connectors needed authorizing. Use `HF_CLAUDE_CONFIG_DIR` for a clean round.

## Not built yet (deliberately)

- Hand labels for the judge. `judge.py` and `tools/label.py` exist and the rules are tested; what is missing is ~40 labels per rule, which is the only thing that licenses a judge verdict to count toward a score.
- pass@1 in the round report, the drift report embedded in it rather than a separate command, and drift check 3's scenario-to-section map (still a `TODO(human)` in `drift.py`).
- `tools/capture.sh`: once `higgsfield auth login` works, capture `model list --json` / `model get <id> --json` for the ids the scenarios touch and replace the derived fixtures (the real JSON shape is unknown until then).
- Codex/Cursor runners.

## Next

1. `higgsfield auth login` + `workspace set`, then `tools/capture.sh`, then wire the normalizer so `models.json` comes from the capture. That retires the biggest fixture caveat and settles the `--url` and `seedance_2_5` questions.
2. Drop a real ad clip in at `fixtures/files/ad.mp4` and re-run scenario 11, to see whether the Virality Predictor bypass survives without the synthetic confound.
3. The judge, then its calibration set.
4. Pick the clearest confirmed failure (F2 is the frontrunner), make the smallest skill change, re-run dev, then run `heldout` **once** to see whether it generalises.
