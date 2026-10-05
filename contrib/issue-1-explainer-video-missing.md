# Issue draft — higgsfield-ai/skills

**Title:** `higgsfield-video-explainer` Phase 6 calls `explainer_video`, which the CLI cannot resolve

---

`higgsfield-video-explainer/SKILL.md` makes assembly mandatory:

> Assemble automatically in the same run. Returning loose clips is a failure.

and Phase 6 does it with:

```bash
higgsfield generate create explainer_video --items @blocks.json --width 1280 --height 720 --wait
```

On CLI `1.1.26`, authenticated, that model does not resolve:

```
$ higgsfield model get explainer_video
Error: No model with job_type "explainer_video".

$ higgsfield model get video_explainer
Error: No model with job_type "video_explainer".
```

`higgsfield model list` returns 100 models for this account and none of them is an explainer or an
assembler. `COOKBOOK.md:239` uses the same id. The skill's Phase 5 → Phase 6 handoff therefore cannot
complete as documented: every block gets generated, and the step that turns them into the deliverable
has nothing to call.

**Caveat I cannot rule out from here.** `model list` is account-scoped and I am on a free Private
workspace. The error reads as a catalog lookup failure rather than an entitlement error — soul training
on a free plan fails differently, with `Minimum Basic plan required` at submit time — but if
`explainer_video` is gated to paid or internal accounts, this is a documentation issue rather than a
missing model, and the skill should say which plan it needs.

**Reproduce:**

```bash
higgsfield auth login && higgsfield workspace set <id>
higgsfield model get explainer_video
higgsfield model list --json | jq -r '.[].job_type' | grep -i -E 'explain|assembl'   # no output
```

Happy to send a PR once you say which way it should go: document the plan requirement, or point Phase 6
at whatever replaced the assembler.

<!-- Found while building an automated runner for evals/scenarios.md. Scenario 12 is the one that
     exercises this path; it currently cannot pass. Link to the harness if they ask, not before. -->
