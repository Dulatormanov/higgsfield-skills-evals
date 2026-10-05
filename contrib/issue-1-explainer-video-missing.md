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

**Why this is not a plan limit.** I am on a free workspace with 10 credits, and the catalog is clearly
not filtered by entitlement: the same account resolves `veo3_1`, `veo3`, `topaz_video` and
`text2image_soul_v2`, all of which cost money to run. Soul in particular requires Basic+, and that gate
fires at submit time with `Minimum Basic plan required`, not at `model get`. So `model get` is a catalog
lookup, and `explainer_video` is absent from the catalog rather than hidden behind a plan.

If it exists on an internal or partner catalog, that is worth saying in the skill, since every public
user following Phase 6 hits this.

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
