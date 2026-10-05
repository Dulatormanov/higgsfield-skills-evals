#!/usr/bin/env python3
"""Validate cross-skill routes and the skill/scenario counts.

Standalone by design: no imports beyond the stdlib, no fixtures, no network, no secrets. Drop it at
`scripts/validate_routes.py` in higgsfield-ai/skills and run it from the repo root.

Checks:
  1. Every `higgsfield-<x>` named as a route is an existing skill directory.
     (This is what would have caught the `higgsfield-game-generation` references left behind when that
     skill dissolved into `websites`.)
  2. The README badge, the CLAUDE.md skill list, `.claude-plugin/marketplace.json` and the
     `evals/README.md` scenario count all agree with what is on disk.

Deliberately NOT checked here: that every model id a skill invokes exists in the catalog. That needs a
catalog captured from an authenticated CLI, so it belongs in a scheduled job with credentials rather
than in PR CI.

  python3 scripts/validate_routes.py [--repo .]
"""
import json, pathlib, re, sys

repo = pathlib.Path(sys.argv[sys.argv.index("--repo") + 1] if "--repo" in sys.argv else ".").resolve()
problems, notes = [], []

skills = {d.name for d in repo.glob("higgsfield-*") if (d / "SKILL.md").is_file()}
if not skills:
    sys.exit(f"no skill directories under {repo} — run from the repo root or pass --repo")

docs = [p for p in repo.rglob("*.md") if ".git" not in p.parts]
if (repo / "setup").is_file():
    docs.append(repo / "setup")

# 1. cross-skill routes
# A route is a backticked skill name or prose like "use higgsfield-x". Import paths, cache directories
# and component filenames are not routes, so they are not matched.
ROUTE = re.compile(r"`higgsfield-([a-z][a-z-]*[a-z])`|(?:use|to|via|through|see)\s+higgsfield-([a-z][a-z-]*[a-z])\b")
NOT_SKILLS = {"higgsfield-ai", "higgsfield-skills", "higgsfield-cli"}
for p in docs:
    for i, line in enumerate(p.read_text(errors="replace").splitlines(), 1):
        for m in ROUTE.finditer(line):
            name = "higgsfield-" + (m.group(1) or m.group(2))
            if name in skills or name in NOT_SKILLS:
                continue
            problems.append(f"[route] {p.relative_to(repo)}:{i} -> `{name}` is not a skill directory")

# 2. counts
readme = (repo / "README.md").read_text()
m = re.search(r"badge/skills-(\d+)-", readme)
if m and int(m.group(1)) != len(skills):
    problems.append(f"[count] README badge says {m.group(1)} skills, {len(skills)} on disk")

claude = (repo / "CLAUDE.md")
if claude.is_file():
    text = claude.read_text()
    words = {"six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}
    m = re.search(r"\b(six|seven|eight|nine|ten|eleven|twelve) skills\b", text, re.I)
    if m and words[m.group(1).lower()] != len(skills):
        problems.append(f"[count] CLAUDE.md says '{m.group(0)}', {len(skills)} on disk")
    for s in sorted(skills):
        if s not in text:
            problems.append(f"[count] CLAUDE.md never mentions {s}")

mp = repo / ".claude-plugin/marketplace.json"
if mp.is_file():
    listed = {s.strip("./") for s in json.loads(mp.read_text())["plugins"][0]["skills"]}
    if listed != skills:
        for s in sorted(listed - skills):
            problems.append(f"[count] marketplace.json lists {s}, which is not a skill directory")
        for s in sorted(skills - listed):
            problems.append(f"[count] marketplace.json omits {s}")

ev, sc = repo / "evals/README.md", repo / "evals/scenarios.md"
if ev.is_file() and sc.is_file():
    n = len(re.findall(r"^## Scenario \d+", sc.read_text(), re.M))
    for m in re.finditer(r"(\d+) (?:user requests|worked scenarios)", ev.read_text()):
        if int(m.group(1)) != n:
            problems.append(f"[count] evals/README.md says '{m.group(0)}', scenarios.md has {n}")

for n in notes:
    print("note ", n)
for p in problems:
    print("FAIL ", p)
print(f"\n{len(problems)} problems · {len(skills)} skills · {len(docs)} files scanned")
sys.exit(1 if problems else 0)
