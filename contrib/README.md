# Contribution artifacts

Prepared, **not submitted**. Opening PRs against Higgsfield's repos is a decision for the repo owner.

| file | target | what it does |
|---|---|---|
| `validate-routes.yml` | `higgsfield-ai/skills` → `.github/workflows/` | CI step for the portable drift checks: cross-skill routes must name a real skill directory, and the README badge / `CLAUDE.md` / `marketplace.json` / `evals/README.md` counts must agree. |

Before sending it:

1. Replace `<YOUR_USER>` with wherever `drift.py` is hosted, or vendor the script into their repo instead of curling it. A workflow that fetches code from a third-party raw URL is a supply-chain smell and a reviewer will say so; vendoring ~90 lines is the better ask.
2. Their existing `validate-skills.yml` already checks frontmatter, version sync and `references/*.md` links. Say in the PR description that this adds *routing and count* checks and overlaps with none of it.
3. The checks currently find one real issue on `f83af0b`: `evals/README.md` says "10 user requests" while `evals/scenarios.md` has 14. Fix that in the same PR so the check passes on merge, and the PR demonstrates its own value.
4. Do not bundle the model-id check. It needs a catalog captured from an authenticated CLI; it belongs in a scheduled workflow with credentials.
