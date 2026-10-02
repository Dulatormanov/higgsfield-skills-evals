#!/usr/bin/env python3
"""Drive headless Claude Code through scenarios against the fake `higgsfield` CLI.

  python3 run.py 1 2 F1 --n 3 --model sonnet --round r1
  python3 run.py all --n 5

Per run: fresh temp workspace (files + the 8 skills symlinked into .claude/skills), fake CLI first
on PATH, every CLI call recorded to calls.jsonl, full stream-json transcript, usage/cost per turn.
Artifacts land in runs/<round>/<scenario>/run-<k>/. Grading is grade.py.
"""
import argparse, datetime, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time
import yaml

ROOT = pathlib.Path(__file__).resolve().parent
SKILLS = pathlib.Path(os.environ.get("HF_SKILLS_DIR", str(pathlib.Path.home() / "projects/higgsfield-skills")))
TOOLS = "Bash,Read,Glob,Grep,Skill,Write,Edit"
SCRUB_PREFIXES = ("CLAUDE_CODE_", "CLAUDE_")          # a nested run must not inherit this session's identity
SCRUB_EXACT = {"ANTHROPIC_API_KEY", "CLAUDECODE", "CLAUDE_PID", "ANTHROPIC_AUTH_TOKEN"}  # stale env keys override the claude.ai login


def load_scenarios(selectors):
    out = []
    for p in sorted((ROOT / "scenarios").glob("*.yaml")):
        sc = yaml.safe_load(p.read_text())
        sc["_file"] = p.name
        s = sc.get("set")
        # 'all' = the dev + fault set. 'heldout' is sealed: ask for it explicitly, and only to test
        # whether a skill fix generalises — never while tuning rules or the judge prompt.
        picked = str(sc["id"]) in selectors or ("all" in selectors and s in ("dev", "fault")) or ("heldout" in selectors and s == "heldout")
        if picked:
            out.append(sc)
    return out


def scrubbed_env():
    env = {k: v for k, v in os.environ.items() if k not in SCRUB_EXACT and not k.startswith(SCRUB_PREFIXES)}
    env["PATH"] = f"{ROOT / 'bin'}:{env.get('PATH', '/usr/bin:/bin')}"
    # User-level skills in ~/.claude/skills (and plugin skills) load into every run regardless of --setting-sources.
    # To isolate: once, `CLAUDE_CONFIG_DIR=~/.claude-eval claude` and /login; then run with HF_CLAUDE_CONFIG_DIR=~/.claude-eval.
    if os.environ.get("HF_CLAUDE_CONFIG_DIR"):
        env["CLAUDE_CONFIG_DIR"] = os.environ["HF_CLAUDE_CONFIG_DIR"]
    return env


def make_workspace(sc):
    ws = pathlib.Path(tempfile.mkdtemp(prefix="hfeval-"))      # outside any project: no stray CLAUDE.md / settings
    for f in sc.get("files") or []:
        src = ROOT / "fixtures/files" / f
        (shutil.copytree if src.is_dir() else shutil.copy)(src, ws / f)
    sk = ws / ".claude/skills"
    sk.mkdir(parents=True)
    for d in sorted(SKILLS.glob("higgsfield-*")):
        if (d / "SKILL.md").exists():
            (sk / d.name).symlink_to(d)
    return ws


def claude_cmd(prompt, model, max_turns, budget, resume=None):
    cmd = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--setting-sources", "project",
           "--allowedTools", TOOLS, "--max-turns", str(max_turns), "--model", model, "--max-budget-usd", str(budget)]
    return cmd + (["--resume", resume] if resume else [])


RESULT_URL = re.compile(r"cdn\.eval\.invalid|app\.eval\.invalid")


def pick_reply(sc, text, used):
    """The canned answer for this reply, or None to end the conversation.

    Not keyed on '?': a skill can request input without one ("Выберите стиль", "Pick a preset").
    Ends when the agent has delivered a result URL, or when no unused rule matches.

    Rules are CONSUMED by default. A stateless table deadlocks: the agent acknowledges the style it
    was given ("Стиль Paper Cutout зафиксирован, осталось выбрать диктора"), the style rule matches
    that acknowledgement, and the simulated user answers the same question forever. Mark a rule
    `repeat: true` when it should keep firing, e.g. a catch-all "go ahead".
    """
    if RESULT_URL.search(text or ""):
        return None
    rules = sc.get("user_sim") or []
    # Match the tail first: the question is normally the last thing said, while the body often
    # previews later steps ("choose a style, then we'll pick a voice") and would match the wrong rule.
    for hay in ((text or "")[-500:], text or ""):
        for i, rule in enumerate(rules):
            if i in used and not rule.get("repeat"):
                continue
            # A rule with no `match` answers anything. Combined with consumption that makes it
            # positional: the rules fire in order, which is what a fixed interview script wants and
            # is far less brittle than keywords when the agent previews later steps in its reply.
            if re.search(rule.get("match", ".*"), hay, re.I | re.S):
                used.add(i)
                return rule["reply"]
    return None


def run_once(sc, run_dir, args):
    run_dir.mkdir(parents=True, exist_ok=True)
    ws = make_workspace(sc)
    env = scrubbed_env()
    env["HF_EVAL_RECORD"] = str(run_dir / "calls.jsonl")
    if sc.get("fault"):
        env["HF_EVAL_FAULT"] = str(sc["fault"])
    max_turns = sc.get("max_turns", args.max_turns)
    budget = sc.get("budget_usd", args.budget)
    prompt, session, turns, context, used_rules = sc["request"].strip(), None, [], {}, set()
    transcript = open(run_dir / "transcript.jsonl", "w")
    t_start = time.time()
    for t in range(1 + int(sc.get("max_user_turns", 0))):
        t0 = time.time()
        try:
            p = subprocess.run(claude_cmd(prompt, args.model, max_turns, budget, session), cwd=ws, env=env,
                               capture_output=True, text=True, timeout=args.timeout)
            stdout, stderr, timed_out = p.stdout, p.stderr, False
        except subprocess.TimeoutExpired as e:
            stdout, stderr, timed_out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), "", True
        events = []
        for line in stdout.splitlines():
            if line.startswith("{"):
                try:
                    ev = json.loads(line); ev["_turn"] = t + 1; events.append(ev); transcript.write(json.dumps(ev) + "\n")
                except json.JSONDecodeError:
                    pass
        result = next((e for e in events if e.get("type") == "result"), {})
        if t == 0:
            init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
            skills = init.get("skills") or []
            context = {"claude_model": init.get("model"), "claude_code_version": init.get("claude_code_version"),
                       "skills_loaded": len(skills), "extra_skills": sorted(s for s in skills if not str(s).startswith("higgsfield-")),
                       "tools": len(init.get("tools") or [])}
        text = result.get("result") or ""
        # Two clocks. `agent_ms` is what the CLI itself reports for the request: this is time-to-result.
        # `wall_ms` is the whole subprocess, which also includes CLI startup — observed to stall for
        # 10+ minutes occasionally while the API work took 11s. Never report wall time as latency.
        turns.append({"user": prompt, "assistant": text, "cost_usd": result.get("total_cost_usd"), "usage": result.get("usage"),
                      "num_turns": result.get("num_turns"), "is_error": result.get("is_error", timed_out),
                      "terminal_reason": result.get("terminal_reason", "harness_timeout" if timed_out else None),
                      "agent_ms": result.get("duration_ms"), "ttft_ms": result.get("ttft_ms"),
                      "wall_ms": int((time.time() - t0) * 1000), "duration_ms": int((time.time() - t0) * 1000),
                      "stderr": stderr[-2000:]})
        session = result.get("session_id") or session
        spent = sum(x["cost_usd"] or 0 for x in turns)
        if timed_out or result.get("is_error"):
            break
        if spent >= sc.get("max_total_usd", args.max_total):       # spending limit across the whole conversation
            turns[-1]["terminal_reason"] = f"harness_budget (${spent:.2f})"
            break
        prompt = pick_reply(sc, text, used_rules)
        if prompt is None:
            break
    transcript.close()
    calls = [json.loads(l) for l in open(run_dir / "calls.jsonl")] if (run_dir / "calls.jsonl").exists() else []
    meta = {"scenario": sc["id"], "title": sc["title"], "file": sc["_file"], "model": args.model, "started": datetime.datetime.now().isoformat(timespec="seconds"),
            "agent_ms": sum(x.get("agent_ms") or 0 for x in turns), "wall_ms": int((time.time() - t_start) * 1000),
            "duration_ms": int((time.time() - t_start) * 1000), "cost_usd": sum(x["cost_usd"] or 0 for x in turns),
            "tokens": sum_tokens(turns), "turns": turns, "n_calls": len(calls), "is_error": any(x["is_error"] for x in turns),
            "context": context, "workspace": str(ws)}
    (run_dir / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    if not args.keep_ws:
        shutil.rmtree(ws, ignore_errors=True)
    return meta


def sum_tokens(turns):
    tot = {"input": 0, "cache_create": 0, "cache_read": 0, "output": 0}
    for x in turns:
        u = x.get("usage") or {}
        tot["input"] += u.get("input_tokens", 0); tot["cache_create"] += u.get("cache_creation_input_tokens", 0)
        tot["cache_read"] += u.get("cache_read_input_tokens", 0); tot["output"] += u.get("output_tokens", 0)
    tot["total"] = sum(tot.values())
    return tot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scenarios", nargs="+", help="scenario ids (1 2 F1 …) or 'all'")
    ap.add_argument("--n", type=int, default=1, help="runs per scenario")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--round", default=datetime.date.today().strftime("%Y%m%d"))
    ap.add_argument("--max-turns", type=int, default=40, help="agent turns per claude -p call")
    ap.add_argument("--budget", type=float, default=3.0, help="USD cap per claude -p call")
    ap.add_argument("--max-total", type=float, default=4.0, help="USD cap across all turns of one run")
    ap.add_argument("--timeout", type=int, default=900, help="seconds per claude -p call")
    ap.add_argument("--include-unrunnable", action="store_true")
    ap.add_argument("--keep-ws", action="store_true")
    args = ap.parse_args()
    if not SKILLS.exists():
        sys.exit(f"skills checkout not found at {SKILLS}; set HF_SKILLS_DIR")
    sha = subprocess.run(["git", "-C", str(SKILLS), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    round_dir = ROOT / "runs" / args.round
    round_dir.mkdir(parents=True, exist_ok=True)
    (round_dir / "round.json").write_text(json.dumps({"round": args.round, "model": args.model, "skills_sha": sha, "skills_dir": str(SKILLS),
                                                      "started": datetime.datetime.now().isoformat(timespec="seconds")}, indent=1))
    scs = [s for s in load_scenarios(args.scenarios) if s.get("runnable", True) or args.include_unrunnable]
    print(f"round={args.round} model={args.model} skills@{sha} scenarios={[s['id'] for s in scs]} n={args.n}")
    for sc in scs:
        for k in range(1, args.n + 1):
            m = run_once(sc, round_dir / str(sc["id"]) / f"run-{k}", args)
            last = (m["turns"][-1]["assistant"] or "").replace("\n", " ")[:90]
            print(f"  [{sc['id']}] run-{k}: ${m['cost_usd']:.2f} {m['tokens']['total']//1000}k tok {m['duration_ms']//1000}s "
                  f"calls={m['n_calls']} err={m['is_error']} | {last}")


if __name__ == "__main__":
    main()
