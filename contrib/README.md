# Contribution artifacts

Drafted, **not submitted**. Opening issues and PRs against Higgsfield's repos is the repo owner's call.

Verified against `higgsfield-ai/skills` at `f83af0b` (v0.13.0) and `@higgsfield/cli` 1.1.26 on
2026-10-05. Open upstream PRs #6, #7, #8 and #12 touch none of these files.

## Send in this order

| # | file | kind | why this order |
|---|---|---|---|
| 1 | `pr-1-stale-eval-counts.md` | PR | Smallest, uncontroversial, and it carries the question: *is there already an internal runner?* Their answer changes how the harness gets pitched, so ask early. |
| 2 | `issue-2-marketing-studio-url-param.md` | issue | A documented command that cannot run, provable in one `model get`. Easy to confirm, no judgement call. |
| 3 | `issue-1-explainer-video-missing.md` | issue | The bigger finding. No longer blocked on anything: the plan-gating hypothesis is ruled out below. |
| 4 | `pr-2-validate-routes-ci.md` + `validate_routes.py` + `validate-routes.yml` | PR | Send after PR 1, so the count check is already green on merge. |

## Before sending

**Issue 1 is ready to send.** The obvious objection is "you are on a free plan", and it does not hold:
the same free account resolves `veo3_1`, `veo3`, `topaz_video` and `text2image_soul_v2`, all paid to
run. Soul requires Basic+ and that gate fires at submit time with `Minimum Basic plan required`, not at
`model get`. So the catalog is not entitlement-filtered and the issue states that pre-emptively.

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
