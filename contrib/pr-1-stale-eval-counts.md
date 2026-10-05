# PR 1 draft — higgsfield-ai/skills

**Branch:** `docs/sync-eval-counts`
**Title:** docs: sync the eval scenario count and the CLAUDE.md skill tree

---

Two small drifts in the docs. The first is caught automatically by the check in the follow-up CI PR; the second needs a human, which is why it survived.

**`evals/README.md` says ten scenarios; there are fourteen.**

```
- reading 10 worked scenarios is faster than reading 666 lines of `SKILL.md`
- Read scenarios.md — 10 user requests + expected agent behavior
```

`evals/scenarios.md` has 14 (`## Scenario 1` … `## Scenario 14`). Scenarios 11–14 were added with the
Virality Predictor, explainer, game and brandkit work and the README was not updated.

**`CLAUDE.md`'s repository tree omits two skills.** `higgsfield-brandkit/` and
`higgsfield-youtube-thumbnail/` are in `.claude-plugin/marketplace.json` and in `README.md`'s count, but
not in the tree in `CLAUDE.md`. The "Eight skills" line above it is correct; only the tree is behind.

Both are one-line edits. No behaviour changes.

---

**A question, if you have a minute.** I am building an automated runner for `evals/scenarios.md`: a fake
`higgsfield` on `PATH` that answers from fixtures captured from the real CLI and records what the agent
actually invoked, so the scenarios grade without spending generation credits. `evals/README.md` says
there is no automated runner yet — is that still true, or is there an internal one I should align with
rather than duplicate? I would rather match your rubric format than invent a second one.

<!--
Scope notes before sending:
- The CI check in PR 2 catches the evals/README counts but NOT the CLAUDE.md tree omission (both skills
  are mentioned elsewhere in that file). Do not claim otherwise.
- Upstream already fixed scenarios 1, 2 and 13 and the README badge on 2026-09-26 (54a5d78, 034fe0c),
  so the original plan for this PR is obsolete. This is what is actually left.
- Open PRs #6, #7, #8, #12 do not touch these files.
- Keep the two real bugs (explainer_video, --url) as separate issues. Do not bundle them into a docs PR.
-->
