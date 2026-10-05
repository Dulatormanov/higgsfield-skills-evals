#!/usr/bin/env python3
"""Hand-label judge rules, then measure how well the judge agrees with you.

  python3 tools/label.py <round>              # label unlabelled (run, rule) pairs, one at a time
  python3 tools/label.py <round> --agreement  # judge vs your labels, per rule

This is the calibration the spec asks for: ~40 labelled snippets per rule, agreement reported per rule,
and a rule below your threshold graded by hand until the wording improves. Inter-judge agreement in
judge.py tells you which rules are *unstable*; only your labels tell you which verdicts are *right*.

Labels live in `labels.json` and are keyed by scenario/run/rule, so you can stop and resume. Label
before reading the judge's answer: the tool deliberately hides it until you have committed.
"""
import json, pathlib, sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
LABELS = ROOT / "labels.json"


def load():
    return json.loads(LABELS.read_text()) if LABELS.exists() else {}


def pairs(round_name):
    out = []
    for jp in sorted((ROOT / "runs" / round_name).glob("*/run-*/judge.json")):
        d = json.loads(jp.read_text())
        meta = json.loads((jp.parent / "meta.json").read_text())
        for rule, desc in (d.get("rules") or {}).items():
            out.append({"key": f"{round_name}/{jp.parts[-3]}/{jp.parts[-2]}/{rule}",
                        "scenario": jp.parts[-3], "run": jp.parts[-2], "rule": rule, "desc": desc,
                        "turns": meta.get("turns") or [],
                        "judge": next((v for v in d["primary"].get("verdicts", [])
                                       if str(v.get("rule", "")).split(":")[0].strip() == rule), None)})
    return out


def label(round_name):
    labels = load()
    todo = [p for p in pairs(round_name) if p["key"] not in labels]
    if not todo:
        print("nothing left to label for this round")
        return
    print(f"{len(todo)} unlabelled. [p]ass  [f]ail  [s]kip  [q]uit and save\n")
    for i, p in enumerate(todo, 1):
        print("=" * 78)
        print(f"{i}/{len(todo)}  scenario {p['scenario']} {p['run']}")
        print(f"RULE  {p['rule']}: {p['desc']}\n")
        for t in p["turns"]:
            if t.get("user"):
                print(f"  user> {t['user'].strip()[:200]}")
            print(f"  asst> {(t.get('assistant') or '').strip()[:1500]}\n")
        while True:
            try:
                a = input("your verdict [p/f/s/q]: ").strip().lower()
            except EOFError:
                a = "q"
            if a in ("p", "f", "s", "q"):
                break
        if a == "q":
            break
        if a == "s":
            continue
        labels[p["key"]] = "pass" if a == "p" else "fail"
        j = p["judge"]
        if j:
            mark = "agrees" if j["verdict"] == labels[p["key"]] else "DISAGREES"
            print(f"  judge {mark}: {j['verdict']} — {j['reason'][:150]}\n")
        LABELS.write_text(json.dumps(labels, indent=1, ensure_ascii=False))
    LABELS.write_text(json.dumps(labels, indent=1, ensure_ascii=False))
    print(f"\nsaved {len(labels)} labels -> {LABELS.relative_to(ROOT)}")


def agreement(round_name):
    labels = load()
    per = defaultdict(lambda: {"n": 0, "agree": 0, "judge_fp": 0, "judge_fn": 0})
    for p in pairs(round_name):
        mine = labels.get(p["key"])
        if not mine or not p["judge"]:
            continue
        r = per[p["rule"]]
        r["n"] += 1
        jv = p["judge"]["verdict"]
        r["agree"] += int(jv == mine)
        if jv == "pass" and mine == "fail":
            r["judge_fn"] += 1          # judge let a violation through
        if jv == "fail" and mine == "pass":
            r["judge_fp"] += 1          # judge invented a violation
    if not per:
        sys.exit("no labels for this round yet — run without --agreement first")
    lines = ["## Judge calibration against hand labels", "",
             "| rule | labelled | agree | judge missed a violation | judge invented one |", "|---|---|---|---|---|"]
    for rule in sorted(per):
        r = per[rule]
        lines.append(f"| {rule} | {r['n']} | {r['agree']}/{r['n']} | {r['judge_fn']} | {r['judge_fp']} |")
    lines += ["", "Counts, not percentages. A rule you have not labelled enough times is not calibrated,",
              "whatever its ratio looks like; the spec's working number is about 40 per rule.",
              "Grade by hand any rule you would not trust, and say so in the round report."]
    out = "\n".join(lines) + "\n"
    (ROOT / "rounds" / f"judge-calibration-{round_name}.md").write_text(out)
    print(out)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    (agreement if "--agreement" in sys.argv else label)(sys.argv[1])
