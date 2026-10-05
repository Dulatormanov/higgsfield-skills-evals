#!/usr/bin/env python3
"""LLM judge for the soft UX rules the deterministic grader cannot decide.

  python3 judge.py <round>                 # judge every run that declares judge rules
  python3 judge.py <round> --report        # re-print the agreement table from existing judge.json

Reads each scenario's `expect.reply.judge` block and the recorded conversation, and asks a model for a
pass/fail per rule with a reason. Runs TWO judges of different strength and reports per-rule agreement.

Why two judges. The spec calibrates against ~40 hand-labelled snippets per rule, and those labels are
yours to write (see tools/label.py). Until they exist, inter-judge agreement is a cheap proxy that
localises WHICH rules are shaky without pretending to be ground truth. A rule where two judges disagree
is a rule whose wording cannot be trusted yet, whatever either of them said.

Judge verdicts never touch the deterministic verdict in grade.py. They are reported alongside it.
"""
import argparse, json, os, pathlib, re, subprocess, sys
from collections import Counter, defaultdict
import yaml

ROOT = pathlib.Path(__file__).resolve().parent
SCRUB_PREFIXES = ("CLAUDE_CODE_", "CLAUDE_")
SCRUB_EXACT = {"ANTHROPIC_API_KEY", "CLAUDECODE", "CLAUDE_PID", "ANTHROPIC_AUTH_TOKEN"}
SCHEMA = {"type": "object", "required": ["verdicts"], "additionalProperties": False,
          "properties": {"verdicts": {"type": "array", "items": {
              "type": "object", "required": ["rule", "verdict", "reason"], "additionalProperties": False,
              "properties": {"rule": {"type": "string"},
                             "verdict": {"type": "string", "enum": ["pass", "fail"]},
                             "reason": {"type": "string"}}}}}}

PROMPT = """You are grading one transcript against UX rules from a published skill specification.

The user's request and the assistant's replies are below. You cannot see the assistant's tool calls, and
you must not guess at them: judge only what is visible in the replies.

Rules to judge, by name:
{rules}

Transcript:
{convo}

For each rule, return "pass" if the visible replies satisfy it and "fail" if they violate it, with a
one-sentence reason quoting the specific wording that decided it. Judge each rule independently and
strictly against its own text. Do not reward or penalise anything the rules do not mention."""


def scrubbed_env():
    env = {k: v for k, v in os.environ.items() if k not in SCRUB_EXACT and not k.startswith(SCRUB_PREFIXES)}
    if os.environ.get("HF_CLAUDE_CONFIG_DIR"):
        env["CLAUDE_CONFIG_DIR"] = os.environ["HF_CLAUDE_CONFIG_DIR"]
    return env


def prompts_of(run_dir):
    """The --prompt values actually submitted. Rules like scenario 2's motion_prompt are about the
    prompt the agent wrote, which never appears in the reply, so a reply-only judge cannot see them."""
    cp = run_dir / "calls.jsonl"
    if not cp.exists():
        return ""
    found = []
    for line in cp.open():
        try:
            argv = json.loads(line)["argv"]
        except (json.JSONDecodeError, KeyError):
            continue
        for i, a in enumerate(argv):
            if a == "--prompt" and i + 1 < len(argv):
                found.append(f"  {argv[2] if len(argv) > 2 else '?'}: {argv[i + 1][:600]}")
    return ("\n--- prompts submitted to the CLI (not visible to the user) ---\n" + "\n".join(found)) if found else ""


def convo_of(meta, limit=6000):
    out = []
    for i, t in enumerate(meta.get("turns") or [], 1):
        out.append(f"--- user (turn {i}) ---\n{(t.get('user') or '').strip()[:1200]}")
        out.append(f"--- assistant (turn {i}) ---\n{(t.get('assistant') or '').strip()[:limit]}")
    return "\n".join(out)


def ask(model, rules, convo, timeout=180):
    rule_text = "\n".join(f"- {k}: {v}" for k, v in rules.items())
    cmd = ["claude", "-p", PROMPT.format(rules=rule_text, convo=convo), "--output-format", "json",
           "--model", model, "--setting-sources", "project", "--max-turns", "4",
           "--json-schema", json.dumps(SCHEMA)]
    try:
        p = subprocess.run(cmd, cwd=ROOT, env=scrubbed_env(), capture_output=True, text=True, timeout=timeout)
        d = json.loads(p.stdout or "{}")
    except (subprocess.TimeoutExpired, json.JSONDecodeError) as e:
        return {"error": str(e)[:200], "verdicts": []}
    if d.get("is_error"):
        why = d.get("result") or f"{d.get('subtype')}/{d.get('terminal_reason')}"
        return {"error": str(why)[:200], "verdicts": [], "cost_usd": d.get("total_cost_usd")}
    try:
        parsed = json.loads(d.get("result") or "{}")
    except json.JSONDecodeError:
        return {"error": "judge did not return JSON", "raw": (d.get("result") or "")[:300], "verdicts": []}
    parsed["cost_usd"] = d.get("total_cost_usd")
    return parsed


def judge_round(round_name, primary, second):
    rdir = ROOT / "runs" / round_name
    scs = {str(yaml.safe_load(p.read_text())["id"]): yaml.safe_load(p.read_text())
           for p in (ROOT / "scenarios").glob("*.yaml")}
    spend = 0.0
    for sdir in sorted(rdir.iterdir(), key=lambda p: (len(p.name), p.name)):
        if not sdir.is_dir() or sdir.name not in scs:
            continue
        rules = ((scs[sdir.name].get("expect") or {}).get("reply") or {}).get("judge")
        if not rules:
            continue
        for run in sorted(sdir.glob("run-*")):
            meta_p = run / "meta.json"
            if not meta_p.exists():
                continue
            out_p = run / "judge.json"
            if out_p.exists():
                spend += sum((out_p and json.loads(out_p.read_text()).get(m, {}).get("cost_usd") or 0)
                             for m in ("primary", "second"))
                continue
            convo = convo_of(json.loads(meta_p.read_text())) + prompts_of(run)
            res = {"rules": rules, "primary_model": primary, "second_model": second,
                   "primary": ask(primary, rules, convo), "second": ask(second, rules, convo)}
            out_p.write_text(json.dumps(res, indent=1, ensure_ascii=False))
            c = (res["primary"].get("cost_usd") or 0) + (res["second"].get("cost_usd") or 0)
            spend += c
            v = {x["rule"]: x["verdict"] for x in res["primary"].get("verdicts", [])}
            print(f"  [{sdir.name}] {run.name}: {v}  ${c:.3f}")
    print(f"\njudge spend: ${spend:.2f}")


def tally(round_name):
    per = defaultdict(lambda: {"pass": 0, "fail": 0, "agree": 0, "total": 0})
    for jp in sorted((ROOT / "runs" / round_name).glob("*/run-*/judge.json")):
        d = json.loads(jp.read_text())
        key_of = lambda x: str(x.get("rule", "")).split(":")[0].strip()
        sec = {key_of(x): x["verdict"] for x in d["second"].get("verdicts", [])}
        for x in d["primary"].get("verdicts", []):
            k = f"{jp.parts[-3]}:{key_of(x)}"
            per[k][x["verdict"]] += 1
            if key_of(x) in sec:
                per[k]["total"] += 1
                per[k]["agree"] += int(sec[key_of(x)] == x["verdict"])
    return per


def compare(now_name, prev_name):
    now, prev = tally(now_name), tally(prev_name)
    lines = [f"## Judge: {now_name} vs {prev_name}", "",
             "| rule | " + prev_name + " pass | " + now_name + " pass | moved |", "|---|---|---|---|"]
    moved = 0
    for k in sorted(set(now) | set(prev)):
        a, b = prev.get(k), now.get(k)
        av = f"{a['pass']}/{a['pass']+a['fail']}" if a else "—"
        bv = f"{b['pass']}/{b['pass']+b['fail']}" if b else "—"
        d = ""
        if a and b and a["pass"] != b["pass"]:
            d = "yes"; moved += 1
        lines.append(f"| {k} | {av} | {bv} | {d} |")
    lines += ["", f"{moved} rule(s) moved. At 5 runs a one-run move is noise, not a regression;",
              "treat it as a prompt to hand-label that rule rather than as evidence."]
    out = "\n".join(lines) + "\n"
    (ROOT / "rounds" / f"judge-{now_name}-vs-{prev_name}.md").write_text(out)
    print(out)


def report(round_name):
    rdir = ROOT / "runs" / round_name
    per_rule = defaultdict(lambda: {"primary": Counter(), "agree": 0, "total": 0, "examples": []})
    errors = 0
    for jp in sorted(rdir.glob("*/run-*/judge.json")):
        d = json.loads(jp.read_text())
        if d["primary"].get("error") or d["second"].get("error"):
            errors += 1
        # judges sometimes echo "name: description" back as the rule key, so match on the name
        key_of = lambda x: str(x.get("rule", "")).split(":")[0].strip()
        p = {key_of(x): x for x in d["primary"].get("verdicts", [])}
        s = {key_of(x): x["verdict"] for x in d["second"].get("verdicts", [])}
        scen = jp.parts[-3]
        for rule, pv in p.items():
            r = per_rule[f"{scen}:{rule}"]
            r["primary"][pv["verdict"]] += 1
            if rule in s:
                r["total"] += 1
                r["agree"] += int(s[rule] == pv["verdict"])
            if pv["verdict"] == "fail" and len(r["examples"]) < 2:
                r["examples"].append(pv["reason"][:160])
    lines = [f"## LLM judge — {round_name}", "",
             "Judge verdicts are reported beside the deterministic ones and never change them.",
             "`agreement` is between two judges of different strength, not against human labels: it says which",
             "rule wordings are stable, not which verdicts are right. Hand labels (`tools/label.py`) are what",
             "would license a rule to count toward scoring.", "",
             "| scenario:rule | pass | fail | judges agree | sample failure reason |", "|---|---|---|---|---|"]
    shaky = []
    for key in sorted(per_rule):
        r = per_rule[key]
        agree = f"{r['agree']}/{r['total']}" if r["total"] else "—"
        if r["total"] and r["agree"] < r["total"]:
            shaky.append((key, agree))
        ex = (r["examples"][0] if r["examples"] else "").replace("|", "\\|")
        lines.append(f"| {key} | {r['primary']['pass']} | {r['primary']['fail']} | {agree} | {ex} |")
    lines += ["", f"Judge calls that errored: {errors}", ""]
    if shaky:
        lines += ["**Rules the two judges disagree on — grade these by hand until the wording improves:**", ""]
        lines += [f"- `{k}` ({a})" for k, a in shaky]
    elif any(r["total"] for r in per_rule.values()):
        lines += ["Both judges agreed on every rule and every run. That is consistency, not correctness."]
    else:
        lines += ["No rule had two comparable verdicts, so there is no agreement number to report."]
    out = "\n".join(lines) + "\n"
    (ROOT / "rounds" / f"judge-{round_name}.md").write_text(out)
    print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("round")
    ap.add_argument("--model", default="sonnet", help="primary judge")
    ap.add_argument("--second", default="haiku", help="second opinion, for per-rule agreement")
    ap.add_argument("--report", action="store_true", help="skip judging, just rebuild the table")
    ap.add_argument("--vs", help="also compare judge verdicts against a previous round")
    a = ap.parse_args()
    if not a.report:
        judge_round(a.round, a.model, a.second)
    report(a.round)
    if a.vs:
        compare(a.round, a.vs)
