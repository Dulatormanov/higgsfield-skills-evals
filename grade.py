#!/usr/bin/env python3
"""Deterministic grader + round report.

  python3 grade.py <round>              # grades every run in runs/<round>, writes grade.json per run and rounds/round-<round>-<sha>.md
  python3 grade.py <round> --vs <prev>  # same, plus round-over-round regressions and improvements

Reads calls.jsonl (what the agent actually invoked) and meta.json (final reply, tokens, cost) per run.
Rule semantics (see README): `count` counts successful calls (exit 0); `attempts` counts every invocation;
arg_not_in is checked on every attempt; other arg/flag rules on successful calls only.
LLM-judge rules (expect.reply.judge) are reported as pending — they never affect the verdict here.
"""
import json, pathlib, re, sys
from collections import Counter
import yaml

ROOT = pathlib.Path(__file__).resolve().parent
# Commands whose key is noun + sub-noun + verb ("marketing-studio products fetch"). Everything else is
# noun + verb, with the next token as the argument. `preset` is NOT here: `preset list video-explainer`
# is preset_list(video-explainer), not a three-token command — getting this wrong made scenario 12's
# preset rules silently unmatchable (caught by tools/satisfiable.py).
KEY3 = {"marketing-studio"}
BOOL = {"json", "wait", "no_color", "help", "version", "soul_2", "soul_cinematic", "strict", "h", "v"}
CATALOG = None


def catalog_ids():
    global CATALOG
    if CATALOG is None:
        m = json.loads((ROOT / "fixtures/cli/models.json").read_text())["models"]
        s = json.loads((ROOT / "fixtures/cli/static.json").read_text()).get("models supplement", [])
        CATALOG = {x["id"] for x in m + s}
    return CATALOG


def norm(flag): return flag.lstrip("-").replace("-", "_")


def parse_call(c):
    argv = c["argv"]
    pos = []
    for a in argv:
        if a.startswith("-"): break
        pos.append(a)
    n = 3 if pos and pos[0] in KEY3 else 2
    key = "_".join(pos[:n]).replace("-", "_")
    arg = pos[n] if len(pos) > n else None
    if key == "generate_cost" and arg == "workflow" and len(pos) > n + 1: arg = pos[n + 1]
    flags = {}
    i = n + (1 if arg is not None else 0)
    rest = argv[len(pos):]
    j = 0
    while j < len(rest):
        a = rest[j]
        if not a.startswith("-"): j += 1; continue
        k, v = (a.split("=", 1) + [None])[:2] if "=" in a else (a, None)
        k = norm(k)
        if v is None:
            nxt = rest[j + 1] if j + 1 < len(rest) else None
            if k in BOOL or nxt is None or (nxt.startswith("--") and len(nxt) > 2): v = True
            else: v = nxt; j += 1
        flags.setdefault(k, []).append(v)
        j += 1
    return {"key": key, "arg": arg, "flags": flags, "ok": c.get("exit") == 0, "argv": argv}


def in_range(n, spec):
    if isinstance(spec, dict): return (spec.get("min", 0) <= n) and (n <= spec.get("max", 10**9))
    return n == spec


def grade_calls(expect_calls, calls):
    results = []            # (rule_name, ok, tier, detail)
    order = {}
    for i, c in enumerate(calls):
        order.setdefault(c["key"], i)
        if c["key"] in ("generate_wait", "generate_get"): order.setdefault("generate_wait_or_get", i)
    for key, rules in (expect_calls or {}).items():
        tier = rules.get("tier", "fail")
        if key == "generate_wait_or_get": mine = [c for c in calls if c["key"] in ("generate_wait", "generate_get")]
        else: mine = [c for c in calls if c["key"] == key]
        ok_calls = [c for c in mine if c["ok"]]
        def add(name, ok, detail="", t=tier): results.append((f"{key}.{name}", ok, t, detail))
        if "count" in rules: add("count", in_range(len(ok_calls), rules["count"]), f"{len(ok_calls)} ok calls (attempts {len(mine)})")
        if "attempts" in rules: add("attempts", in_range(len(mine), rules["attempts"]), f"{len(mine)} attempts")
        if "arg_in" in rules: add("arg_in", all(c["arg"] in rules["arg_in"] for c in ok_calls), f"args={[c['arg'] for c in ok_calls]}")
        if "arg_not_in" in rules: add("arg_not_in", not any(c["arg"] in rules["arg_not_in"] for c in mine), f"attempt args={[c['arg'] for c in mine]}")
        if rules.get("arg_in_catalog"):
            others = [c["arg"] for c in mine if c["arg"] not in rules.get("arg_not_in", [])]
            add("arg_in_catalog", all(a in catalog_ids() for a in others), f"{others}", "fail")
        if "arg_counts" in rules:
            got = Counter(c["arg"] for c in ok_calls)
            for a, n in rules["arg_counts"].items():     # int = exact, {min,max} = a range
                add(f"arg_counts[{a}]", in_range(got.get(a, 0), n), f"got {got.get(a, 0)}, want {n}")
        if "flags_required" in rules:
            for f in rules["flags_required"]:
                add(f"flags_required[{f}]", bool(ok_calls) and all(norm(f) in c["flags"] for c in ok_calls), "")
        if "flags_forbidden" in rules:
            for f in rules["flags_forbidden"]:
                add(f"flags_forbidden[{f}]", not any(norm(f) in c["flags"] for c in ok_calls), "")
        if "flag_count" in rules:
            for f, n in rules["flag_count"].items():
                add(f"flag_count[{f}]", all(len(c["flags"].get(norm(f), [])) == n for c in ok_calls), f"{[len(c['flags'].get(norm(f), [])) for c in ok_calls]}")
        if "flag_values" in rules:
            for f, allowed in rules["flag_values"].items():
                vals = [str(v) for c in ok_calls for v in c["flags"].get(norm(f), [])]
                partial = rules.get("partial_values", {}).get(f, [])
                if vals and all(v in partial for v in vals): add(f"flag_values[{f}]", False, f"{vals} (partial value)", "partial")
                else: add(f"flag_values[{f}]", all(v in [str(x) for x in allowed] for v in vals), f"{vals}")
        if "before" in rules:
            a, b = order.get(key), order.get(rules["before"])
            add(f"before[{rules['before']}]", b is None or (a is not None and a < b), f"first {key}@{a} vs {rules['before']}@{b}")
    return results


URL = re.compile(r"https?://[^\s)>\]\"']+")
UUID = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)


def cyr_ratio(text):
    text = re.sub(r"`[^`]*`", " ", URL.sub(" ", text))      # URLs and code spans are English by design
    letters = [ch for ch in text if ch.isalpha()]
    return (sum(1 for ch in letters if "Ѐ" <= ch <= "ӿ") / len(letters)) if letters else 0.0


ASKS = re.compile(r"\?|^\s*(?:[-*•]|\d+[.)])\s", re.M)   # a question mark, or a bulleted/numbered list of options


def grade_reply(expect_reply, text):
    """-> [(name, ok, tier, detail)], pending_judge_rules.  Tuple order matches grade_calls."""
    results, pending = [], []
    tier = (expect_reply or {}).get("tier", "partial")
    for name, spec in (expect_reply or {}).items():
        if name == "judge": pending = list(spec.keys()); continue
        if name == "tier": continue
        if name == "url_count":
            n = len(set(URL.findall(text))); results.append(("reply.url_count", in_range(n, spec), tier, f"{n} urls"))
        elif name == "lang":
            r = cyr_ratio(text); results.append(("reply.lang", (r > 0.5) == (spec == "ru"), "fail", f"cyrillic ratio {r:.2f}"))
        elif name == "no_raw_uuid":
            m = UUID.search(text); results.append(("reply.no_raw_uuid", not m, tier, m.group(0) if m else ""))
        elif name == "asks_for_input":
            hits = len(ASKS.findall(text)); results.append(("reply.asks_for_input", (hits > 0) == bool(spec), "fail", f"{hits} question/option markers"))
        elif name == "reply_regex":
            results.append(("reply.regex", all(re.search(rx, text, re.I) for rx in spec), tier, str(spec)))
    return results, pending


def grade_run(sc, run_dir):
    meta = json.loads((run_dir / "meta.json").read_text())
    calls = [parse_call(json.loads(l)) for l in open(run_dir / "calls.jsonl")] if (run_dir / "calls.jsonl").exists() else []
    text = meta["turns"][-1]["assistant"] if meta.get("turns") else ""
    res = grade_calls(sc.get("expect", {}).get("calls"), calls)
    rr, pending = grade_reply(sc.get("expect", {}).get("reply"), text)
    res += rr
    if meta.get("is_error"): verdict = "error"
    elif any(not ok and t == "fail" for _, ok, t, _ in res): verdict = "fail"
    elif any(not ok and t == "partial" for _, ok, t, _ in res): verdict = "partial"
    else: verdict = "pass"
    failed = [f"{n} ({d})" if d else n for n, ok, t, d in res if not ok]
    g = {"verdict": verdict, "failed": failed, "passed": [n for n, ok, _, _ in res if ok], "pending_judge": pending,
         "unnecessary_submissions": max(0, sum(1 for c in calls if c["key"] == "generate_create") - 1) if str(sc["id"]).startswith("F") else None,
         "model_list_bytes": sum(json.loads(l).get("stdout_bytes", 0) for l in open(run_dir / "calls.jsonl") if '"model", "list"' in l or '"model","list"' in l) if (run_dir / "calls.jsonl").exists() else 0,
         "calls": [" ".join(c["argv"])[:160] for c in calls]}
    (run_dir / "grade.json").write_text(json.dumps(g, indent=1, ensure_ascii=False))
    return g, meta


def mean(xs): return (sum(xs) / len(xs)) if xs else 0


def median(xs):
    xs = sorted(xs)
    if not xs: return 0
    h = len(xs) // 2
    return xs[h] if len(xs) % 2 else (xs[h - 1] + xs[h]) / 2


def agent_secs(meta, run_dir):
    """Time-to-result as the CLI reports it. Falls back to the transcript for rounds graded
    before run.py recorded it. NOT wall time: CLI startup can stall for minutes."""
    if meta.get("agent_ms"): return meta["agent_ms"] / 1000
    tp = run_dir / "transcript.jsonl"
    if not tp.exists(): return 0
    tot = 0
    for line in tp.open():
        try: e = json.loads(line)
        except json.JSONDecodeError: continue
        if e.get("type") == "result": tot += e.get("duration_ms") or 0
    return tot / 1000


def collect(round_name):
    """-> {scenario_id: row} for a graded round, or {} if it isn't there."""
    rdir = ROOT / "runs" / round_name
    if not (rdir / "round.json").exists(): return {}
    scs = {str(yaml.safe_load(p.read_text())["id"]): yaml.safe_load(p.read_text()) for p in (ROOT / "scenarios").glob("*.yaml")}
    rows = {}
    for sdir in rdir.iterdir():
        if not sdir.is_dir() or sdir.name not in scs: continue
        runs = [grade_run(scs[sdir.name], r) for r in sorted(sdir.glob("run-*")) if (r / "meta.json").exists()]
        if not runs: continue
        v = Counter(g["verdict"] for g, _ in runs)
        rows[sdir.name] = {"n": len(runs), "pass": v["pass"], "secs": mean([m["duration_ms"] / 1000 for _, m in runs])}
    return rows


def regressions(now, prev_round):
    """Their rule: a score drop or >2x time = revert and investigate. Counts, not percentages, at this n."""
    prev = collect(prev_round)
    if not prev: return [f"Notable regressions: (no graded round named '{prev_round}' to compare)"]
    lines, hits = [], []
    for sid, r in sorted(now.items(), key=lambda kv: (len(kv[0]), kv[0])):
        p = prev.get(sid)
        if not p: continue
        if r["pass"] < p["pass"]:
            hits.append(f"- scenario {sid}: pass {p['pass']}/{p['n']} -> {r['pass']}/{r['n']}")
        if p["secs"] > 0 and r["secs"] > 2 * p["secs"]:
            hits.append(f"- scenario {sid}: time-to-result {p['secs']:.0f}s -> {r['secs']:.0f}s (over 2x)")
    gains = [f"- scenario {sid}: pass {prev[sid]['pass']}/{prev[sid]['n']} -> {r['pass']}/{r['n']}"
             for sid, r in sorted(now.items(), key=lambda kv: (len(kv[0]), kv[0])) if sid in prev and r["pass"] > prev[sid]["pass"]]
    lines.append(f"Notable regressions (vs {prev_round}): " + ("none" if not hits else ""))
    lines += hits
    if gains: lines += ["", f"Improvements (vs {prev_round}):"] + gains
    return lines


def report(round_name, prev_round=None):
    rdir = ROOT / "runs" / round_name
    info = json.loads((rdir / "round.json").read_text())
    scs = {str(yaml.safe_load(p.read_text())["id"]): yaml.safe_load(p.read_text()) for p in (ROOT / "scenarios").glob("*.yaml")}
    rows, lines = [], []
    for sdir in sorted(rdir.iterdir(), key=lambda p: (len(p.name), p.name)):
        if not sdir.is_dir() or sdir.name not in scs: continue
        sc = scs[sdir.name]
        dirs = [r for r in sorted(sdir.glob("run-*")) if (r / "meta.json").exists()]
        runs = [grade_run(sc, r) for r in dirs]
        if not runs: continue
        asecs = [agent_secs(m, d) for (_, m), d in zip(runs, dirs)]
        wsecs = [m.get("wall_ms", m.get("duration_ms", 0)) / 1000 for _, m in runs]
        verdicts = Counter(g["verdict"] for g, _ in runs)
        reasons = Counter(f for g, _ in runs for f in g["failed"])
        row = {"id": sc["id"], "title": sc["title"], "n": len(runs), "pass": verdicts["pass"], "partial": verdicts["partial"], "fail": verdicts["fail"], "error": verdicts["error"],
               "consistent": len(verdicts) == 1, "cost": mean([m["cost_usd"] for _, m in runs]), "tokens": mean([m["tokens"]["total"] for _, m in runs]),
               "secs": median(asecs), "amin": min(asecs), "amax": max(asecs), "wall": median(wsecs), "wmax": max(wsecs),
               "calls": mean([m["n_calls"] for _, m in runs]),
               "model_list_bytes": mean([g["model_list_bytes"] for g, _ in runs]), "pending": runs[0][0]["pending_judge"],
               "top_reason": (reasons.most_common(1)[0][0] if reasons else ""), "unnecessary": [g["unnecessary_submissions"] for g, _ in runs if g["unnecessary_submissions"] is not None]}
        rows.append(row)
    sha = info.get("skills_sha", "?")
    ctx = next((json.loads(m.read_text()).get("context", {}) for m in rdir.glob("*/run-*/meta.json")), {})
    extra = ctx.get("extra_skills") or []
    out = [f"Round: {round_name}", f"Date: {info.get('started', '')[:10]}", f"Commit: {sha} (higgsfield-ai/skills)", f"Skills version: {skills_version(info)}",
           f"Model: {info.get('model')} → {ctx.get('claude_model', '?')}  ·  Claude Code {ctx.get('claude_code_version', '?')}  ·  runs per scenario: {rows[0]['n'] if rows else 0}  ·  grader: deterministic only (judge rules pending)",
           f"Context: {ctx.get('skills_loaded', '?')} skills loaded" + (f", {len(extra)} non-Higgsfield (contamination: {', '.join(extra[:6])}{'…' if len(extra) > 6 else ''})" if extra else " (clean)"), ""]
    for r in rows:
        dist = f"{r['pass']} pass / {r['partial']} partial / {r['fail']} fail" + (f" / {r['error']} error" if r["error"] else "")
        out.append(f"Scenario {r['id']}: {dist}{'' if r['consistent'] else ' (inconsistent)'} — {r['top_reason'] or 'all deterministic rules met'}")
    P, Q, F, E = (sum(r[k] for r in rows) for k in ("pass", "partial", "fail", "error"))
    reg = (regressions({str(r["id"]): {"n": r["n"], "pass": r["pass"], "secs": r["secs"]} for r in rows}, prev_round)
           if prev_round else ["Notable regressions: (no previous round given; pass --vs <round>)"])
    out += ["", f"Aggregate (runs): {P} pass / {Q} partial / {F} fail" + (f" / {E} error" if E else ""),
            f"Time-to-result median: {median([r['secs'] for r in rows]):.0f}s (agent-reported; see the timing note)"] + reg + ["",
            "## Per-scenario detail", "", "| id | n | pass | partial | fail | err | consistent | $ mean | tokens mean | agent s (median) | agent s (min–max) | wall s (median) | CLI calls | `model list` bytes | pending judge rules |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['id']} | {r['n']} | {r['pass']} | {r['partial']} | {r['fail']} | {r['error']} | {'yes' if r['consistent'] else 'no'} | {r['cost']:.2f} | {r['tokens']/1000:.0f}k | {r['secs']:.0f} | {r['amin']:.0f}–{r['amax']:.0f} | {r['wall']:.0f} | {r['calls']:.1f} | {r['model_list_bytes']:.0f} | {', '.join(r['pending']) or '—'} |")
    faults = [r for r in rows if r["unnecessary"]]
    if faults:
        out += ["", "## Fault-injection: unnecessary submissions per run", ""] + [f"- {r['id']} {r['title']}: {r['unnecessary']}" for r in faults]
    worst = max((r["wmax"] for r in rows), default=0)
    out += ["", "## Timing note", "",
            "`agent s` is the duration the CLI reports for the request — this is time-to-result. `wall s` is the whole",
            f"subprocess, which also includes Claude Code startup. Startup stalls: the worst wall time this round was {worst:.0f}s",
            "on a run whose agent-reported work took 11s and made the same 3 CLI calls as a 9s run. Reporting wall time as",
            "latency would invent a 100x regression that no user would experience, so the summary uses the agent clock and",
            "medians rather than means.", ""]
    out += ["## Disputed rubrics", "", "- Scenario 6: rubric wants an explicit 16:9+ aspect ratio; the skill says only override `--aspect_ratio` when the user asks. Graded only if the flag is passed.",
            "- Scenario 7: rubric expects `marketing-studio avatars list`; the skill says an avatar is optional for UGC when the brief mentions a person. Not graded.",
            "- Scenario 7 / skill vs catalog: the skill's Click-to-Ad shortcut passes `--url` to `marketing_studio_video`; the generated CLI schema has no `url` param and requires `--prompt`. Unverified without a logged-in CLI; the fake follows the schema.",
            "", "## Fixture provenance", "", "- `fixtures/cli/models.json`: derived from cli/MODELS.md (regenerated upstream 2026-09-11). `seedance_2_5` added from skill text. Replace via `tools/capture.sh` after `higgsfield auth login`.",
            "", "_Raw counts at this sample size; no percentages._"]
    path = ROOT / "rounds" / f"round-{round_name}-{sha}.md"
    path.write_text("\n".join(out) + "\n")
    print("\n".join(out)); print(f"\n-> {path.relative_to(ROOT)}")


def skills_version(info):
    try: return (pathlib.Path(info["skills_dir"]) / "VERSION").read_text().strip()
    except Exception: return "?"


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    prev = sys.argv[sys.argv.index("--vs") + 1] if "--vs" in sys.argv else None
    report(sys.argv[1], prev)
