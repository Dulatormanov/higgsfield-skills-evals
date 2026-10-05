# PR 2 draft — higgsfield-ai/skills

**Branch:** `ci/validate-routes`
**Title:** ci: check cross-skill routes and skill counts on every PR
**Files:** `.github/workflows/validate-routes.yml`, `scripts/validate_routes.py`

---

`validate-skills.yml` already checks frontmatter, version sync and `references/*.md` links. This adds
two checks it does not cover, both of which have caught something real in this repo:

1. **Cross-skill routes.** Every `` `higgsfield-<x>` `` mentioned as a route must be an existing skill
   directory. This is the check that would have caught the `higgsfield-game-generation` references left
   behind when that skill dissolved into `websites` — they survived six files until a manual sweep.
2. **Counts agree.** The README badge, the `CLAUDE.md` skill list, `marketplace.json` and the
   `evals/README.md` scenario count are all compared against what is on disk. On `f83af0b` this finds
   the stale "10 user requests" in `evals/README.md` (there are 14), which PR #<n> fixes, so this check
   passes on merge.

Runs on `pull_request` for markdown, `setup`, the plugin manifests and `VERSION`. Standard library only, no secrets, no network, a few seconds.

**What this deliberately does not include.** A model-id check — every id a skill invokes must exist in
the catalog — is the more valuable check, and I left it out. It needs a catalog captured from an
authenticated CLI, so it belongs in a scheduled job with credentials rather than in PR CI. A check that
cannot run without secrets gets disabled, and a disabled check is worse than no check. Happy to add it
as a nightly workflow if you want it, and I can supply the capture script.

<!--
Before sending:
- Two files: contrib/validate_routes.py -> scripts/validate_routes.py, contrib/validate-routes.yml ->
  .github/workflows/validate-routes.yml. Both are ready; the script is stdlib-only and vendored, so
  there is no third-party fetch for a reviewer to object to.
- Verified 2026-10-05: exits 1 on main (the two stale evals/README counts), 8 skills, 100 files scanned.
- Send after PR 1, so the count check is already green on merge.
-->
