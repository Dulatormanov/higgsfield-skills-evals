#!/usr/bin/env python3
"""Free drift checks over the skills checkout (no model, no credits). Exit 1 on a hard failure.

  python3 drift.py [--strict] [--portable]

  --strict     catalog-id warnings become failures
  --portable   run ONLY the checks that need nothing but the skills checkout (2 and 4), so the same
               script can run as a CI step inside higgsfield-ai/skills. Checks 1 and 3 are skipped
               there because they depend on this harness's captured catalog and YAML scenarios.

1. model ids the skills invoke must exist in the captured catalog          -> warn (fixture may lag) / fail with --strict
2. cross-skill routes (`higgsfield-<x>`) must name an existing skill dir    -> fail            [portable]
3. scenario expectations vs the skill's routing text                       -> report   TODO(human): the scenario->section map
4. README badge / CLAUDE.md / marketplace.json / evals README counts         -> fail            [portable]
"""
import json, os, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent
SKILLS = pathlib.Path(os.environ.get("HF_SKILLS_DIR", str(pathlib.Path.home() / "projects/higgsfield-skills")))
strict = "--strict" in sys.argv
portable = "--portable" in sys.argv
problems, warnings = [], []


def md_files():
    return [p for p in SKILLS.rglob("*.md") if ".git" not in p.parts]


def catalog():
    m = json.loads((ROOT / "fixtures/cli/models.json").read_text())["models"]
    s = json.loads((ROOT / "fixtures/cli/static.json").read_text()).get("models supplement", [])
    return {x["id"]: x.get("source", "catalog") for x in m + s}


# 1. model ids
ids = {} if portable else catalog()
seen = {}
for p in md_files():
    for i, line in enumerate(p.read_text().splitlines(), 1):
        for m in re.finditer(r"(?:generate (?:create|cost)|model get|--model)\s+`?([a-z][a-z0-9_]+)`?", line):
            seen.setdefault(m.group(1), []).append(f"{p.relative_to(SKILLS)}:{i}")
        if p.name == "model-catalog.md" and line.startswith("| "):
            first_cell = line.split("|")[1]                     # "Nano Banana Pro (`nano_banana_pro`; alias `nano_banana_2`)"
            for m in re.finditer(r"`([a-z][a-z0-9_]+)`", first_cell):
                seen.setdefault(m.group(1), []).append(f"{p.relative_to(SKILLS)}:{i}")
SKIP = {"workflow", "<jst>", "<model>", "<job_type>", "<id>", "<model_id>", "list"}
for mid, where in (() if portable else sorted(seen.items())):
    if mid in SKIP or mid.startswith("<"): continue
    if mid not in ids:
        (problems if strict else warnings).append(f"[ids] `{mid}` not in captured catalog — {where[0]}" + (f" (+{len(where)-1})" if len(where) > 1 else ""))
    elif ids[mid] == "skill-text":
        warnings.append(f"[ids] `{mid}` exists only as a skill-text supplement (not in cli/MODELS.md) — {where[0]}")

# 2. cross-skill routes
dirs = {d.name for d in SKILLS.glob("higgsfield-*") if (d / "SKILL.md").exists()}
for p in md_files() + [SKILLS / "setup"]:
    if not p.exists(): continue
    for i, line in enumerate(p.read_text(errors="replace").splitlines(), 1):
        # a route is a whole backticked token or prose "use/to higgsfield-x"; paths and imports are not routes
        for m in re.finditer(r"`higgsfield-([a-z][a-z-]*[a-z])`|(?:use|to|via|through|see)\s+higgsfield-([a-z][a-z-]*[a-z])\b", line):
            name = "higgsfield-" + (m.group(1) or m.group(2))
            if name in dirs or name in {"higgsfield-ai", "higgsfield-skills", "higgsfield-cli"}: continue
            problems.append(f"[routes] `{name}` is not a skill directory — {p.relative_to(SKILLS)}:{i}")

# 3. scenario expectations vs skill text (explicit, crude)
import yaml
for sp in (() if portable else sorted((ROOT / "scenarios").glob("*.yaml"))):
    sc = yaml.safe_load(sp.read_text())
    skill_md = SKILLS / sc["skill"] / "SKILL.md"
    if not skill_md.exists(): problems.append(f"[rubric] scenario {sc['id']} routes to missing skill {sc['skill']}"); continue
    text = skill_md.read_text() + "".join(q.read_text() for q in (SKILLS / sc["skill"] / "references").glob("*.md"))
    for key, rules in (sc.get("expect", {}).get("calls") or {}).items():
        for mid in rules.get("arg_in", []) or []:
            if mid not in text: warnings.append(f"[rubric] scenario {sc['id']} expects `{mid}` but {sc['skill']} never mentions it")
# TODO(human): replace the "mentions it" test with a scenario -> SKILL.md section map so a *default* can be checked, not just a mention.

# 4. counts
readme = (SKILLS / "README.md").read_text()
m = re.search(r"badge/skills-(\d+)-", readme)
if m and int(m.group(1)) != len(dirs): problems.append(f"[counts] README badge says {m.group(1)} skills, repo has {len(dirs)}")
claude_md = (SKILLS / "CLAUDE.md").read_text()
words = {"six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
m = re.search(r"\b(six|seven|eight|nine|ten) skills\b", claude_md, re.I)
if m and words[m.group(1).lower()] != len(dirs): problems.append(f"[counts] CLAUDE.md says '{m.group(0)}', repo has {len(dirs)}")
for d in dirs:
    if d not in claude_md: warnings.append(f"[counts] CLAUDE.md repository-structure tree omits {d}")
mp = json.loads((SKILLS / ".claude-plugin/marketplace.json").read_text())
listed = {s.strip("./") for s in mp["plugins"][0]["skills"]}
if listed != dirs: problems.append(f"[counts] marketplace.json skills {sorted(listed ^ dirs)} differ from directories")
ev = (SKILLS / "evals/README.md").read_text()
n_sc = len(re.findall(r"^## Scenario \d+", (SKILLS / "evals/scenarios.md").read_text(), re.M))
m = re.search(r"(\d+) user requests", ev)
if m and int(m.group(1)) != n_sc: warnings.append(f"[counts] evals/README.md says {m.group(1)} user requests, scenarios.md has {n_sc}")

for w in warnings: print("WARN ", w)
for p in problems: print("FAIL ", p)
print(f"\n{len(problems)} failures, {len(warnings)} warnings  (skills @ {SKILLS}{', portable subset' if portable else ''})")
sys.exit(1 if problems else 0)
