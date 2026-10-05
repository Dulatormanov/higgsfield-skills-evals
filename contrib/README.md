# Contribution artifacts

Drafted, **not submitted**. Opening issues and PRs against Higgsfield's repos is the repo owner's call.

Verified against `higgsfield-ai/skills` at `f83af0b` (v0.13.0) and `@higgsfield/cli` 1.1.26 on
2026-10-05. Open upstream PRs #6, #7, #8 and #12 touch none of these files.

## Send in this order

| # | file | kind | why this order |
|---|---|---|---|
| 1 | `pr-1-stale-eval-counts.md` | PR | Smallest, uncontroversial, and it carries the question: *is there already an internal runner?* Their answer changes how the harness gets pitched, so ask early. |
| 2 | `issue-2-marketing-studio-url-param.md` | issue | A documented command that cannot run, provable in one `model get`. Easy to confirm, no judgement call. |
| 3 | `issue-1-explainer-video-missing.md` | issue | The bigger finding, but it carries an account caveat. **Re-check on a paid account first** — see below. |
| 4 | `pr-2-validate-routes-ci.md` + `validate_routes.py` + `validate-routes.yml` | PR | Send after PR 1, so the count check is already green on merge. |

## Before sending

**Issue 1 needs one more check.** `model list` is account-scoped and the capture came from a free
Private workspace. The error reads as a catalog miss rather than an entitlement limit — soul training on
a free plan fails differently, with `Minimum Basic plan required` at submit time — but confirm on a paid
account before claiming the model is gone. If it is gated, the issue becomes "the skill should say which
plan Phase 6 needs", which is still worth filing and is a friendlier first contact.

**PR 2 ships two files.** `validate_routes.py` goes to `scripts/`, the workflow to `.github/workflows/`.
Vendor the script rather than fetching it from a raw URL; a reviewer will flag that as a supply-chain
smell, and it is 90 lines of stdlib.

**What the CI script does and does not catch.** It finds the stale `evals/README.md` counts, so it fails
on `main` today and passes once PR 1 lands. It does **not** catch `CLAUDE.md`'s repository tree omitting
`higgsfield-brandkit` and `higgsfield-youtube-thumbnail`, because both are mentioned elsewhere in the
file. PR 1 fixes that by hand; do not claim the check catches it.

**Lead with findings, not with the harness.** The risk named in the project spec is that this reads as
QA work. The opening line of any thread should be what is broken, with the reproduction command. The
runner comes up only when they ask how it was found.

## Not drafted

The `cli` repo checksum PR from the original plan. `install.sh` verifying the release tarball against
`checksums.txt` is still worth doing, but it is unrelated to anything measured here, and it belongs in
`higgsfield-ai/cli` rather than `skills`.
