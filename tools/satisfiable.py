#!/usr/bin/env python3
"""Prove every scenario's rules CAN pass. No model, no network, no runs.

For each scenario, synthesize the call log an ideal agent would produce from `expect` alone, feed it
to the real grader, and require a clean verdict. If this fails, the rubric is unsatisfiable — a flag
both required and forbidden, a flag_value the arg's schema rejects, a `before` that can't be ordered —
and a real run would fail for a reason that has nothing to do with the agent.

This is also the only check the sealed held-out scenarios get: it exercises the rule machinery without
ever looking at agent behaviour, so it leaks nothing.

  python3 tools/satisfiable.py [id ...]
"""
import json, pathlib, subprocess, sys, tempfile
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import grade  # noqa: E402

FAKE = ROOT / "bin/higgsfield"
MEDIA = {"--image": "still.jpg", "--start-image": "still.jpg", "--end-image": "still.jpg",
         "--video": "ad.mp4", "--soul-id": "9b1c2a3e-7f4d-4e21-9c0a-5d6e7f8a9b01", "--main-job": "x"}
DEFAULT = {"--prompt": "a prompt", "--name": "founder", "--url": "https://shop.example.com/sneakers",
           "--format-id": "f1000000-0000-4000-8000-000000000001", "--items": "@blocks.json",
           "--width": "1280", "--height": "720", "--scope": "main", "--asset": "main_image"}
VERB = {"generate_create": ["generate", "create"], "generate_wait": ["generate", "wait"],
        "generate_get": ["generate", "get"], "generate_list": ["generate", "list"],
        "generate_cost": ["generate", "cost"], "generate_workflow": ["generate", "workflow"],
        "generate_wait_or_get": ["generate", "wait"], "model_list": ["model", "list"],
        "model_get": ["model", "get"], "soul_id_create": ["soul-id", "create"],
        "product_photoshoot_create": ["product-photoshoot", "create"],
        "marketplace_cards_create": ["marketplace-cards", "create"],
        "website_create": ["website", "create"], "website_deploy": ["website", "deploy"],
        "website_publish": ["website", "publish"], "preset_list": ["preset", "list"],
        "preset_resolve": ["preset", "resolve"], "voices_list": ["voices", "list"],
        "marketing_studio_products_fetch": ["marketing-studio", "products", "fetch"],
        "marketing_studio_avatars_list": ["marketing-studio", "avatars", "list"],
        "marketing_studio_brand_kits_fetch": ["marketing-studio", "brand-kits", "fetch"]}


MODELS = {m["id"]: m for m in json.loads((ROOT / "fixtures/cli/models.json").read_text())["models"]}
MODELS.update({m["id"]: m for m in json.loads((ROOT / "fixtures/cli/static.json").read_text()).get("models supplement", [])})
STATIC = json.loads((ROOT / "fixtures/cli/static.json").read_text())
FALLBACK_ARG = {"generate_create": "gpt_image_2_5", "generate_cost": "gpt_image_2_5", "model_get": "gpt_image_2_5",
                "generate_workflow": "reframe", "preset_list": "video-explainer", "preset_resolve": "video-explainer"}


# Flags the fake CLI requires per command that scenarios often leave implicit.
CMD_REQUIRED = {"product_photoshoot_create": {"--mode": "product_shot", "--prompt": "a prompt"},
                "soul_id_create": {"--name": "founder", "--image": "still.jpg"},
                "marketplace_cards_create": {"--scope": "main", "--prompt": "a prompt"},
                "marketing_studio_products_fetch": {"--url": "https://shop.example.com/sneakers"},
                "marketing_studio_brand_kits_fetch": {"--url": "https://shop.example.com"},
                "website_create": {"--type": "website"}}


def required_extras(key, arg, argv):
    """Params the fake CLI requires that the scenario didn't mention — the ideal agent passes these too."""
    present = {a.lstrip("-").replace("-", "_") for a in argv if str(a).startswith("-")}
    out = []
    for flag, val in (CMD_REQUIRED.get(key) or {}).items():
        if flag.lstrip("-").replace("-", "_") not in present: out += [flag, val]
    if key in ("generate_create",) and arg in MODELS:
        for name, p in (MODELS[arg].get("params") or {}).items():
            if not p.get("required"): continue
            if name in present or any(a in present for a in p.get("aliases", [])): continue
            flag = "--" + name.replace("_", "-") if p.get("media") else "--" + name
            if p.get("media"): out += [flag, MEDIA.get(flag, "still.jpg")]
            elif name == "items": out += ["--items", "@blocks.json"]
            elif p.get("values"): out += [flag, str(p["values"][0])]
            elif "integer" in str(p.get("type", "")): out += [flag, "720"]
            else: out += [flag, DEFAULT.get(flag, "a prompt")]
    if key == "generate_workflow":
        for name, p in (STATIC["workflow get"].get(arg, {}).get("params") or {}).items():
            if p.get("required") and name not in present:
                out += [f"--{name}", {"video": "ad.mp4", "sketch": "still.jpg", "timestamp": "2",
                                      "aspect_ratio": "9:16"}.get(name, "x")]
    if key == "preset_resolve" and len(argv) < 4:
        out.append(STATIC.get(f"preset list {arg}", [{"id": "x"}])[0]["id"])
    return out


def want_count(rules):
    for k in ("count", "attempts"):
        spec = rules.get(k)
        if isinstance(spec, dict): return spec.get("min", spec.get("max", 1))
        if isinstance(spec, int): return spec
    if "arg_counts" in rules:
        return sum((v.get("min", v.get("max", 1)) if isinstance(v, dict) else v) for v in rules["arg_counts"].values())
    return 1 if any(k in rules for k in ("arg_in", "flags_required", "flag_values", "flag_count", "before")) else 0


def synth(key, rules):
    """The argv lists an ideal agent would run for this rule block."""
    verb = VERB.get(key)
    if verb is None: return []
    args = []
    for a, n in (rules.get("arg_counts") or {}).items():          # int = exact, {min,max} = a range
        args += [a] * (n.get("min", n.get("max", 1)) if isinstance(n, dict) else n)
    if not args:
        n = want_count(rules)
        if n == 0: return []
        pick = (rules.get("arg_in") or [FALLBACK_ARG.get(key)])[0]
        args = [pick] * n
    out = []
    for a in args:
        argv = list(verb) + ([a] if a else [])
        for f in rules.get("flags_required") or []:
            vals = (rules.get("flag_values") or {}).get(f)
            cnt = (rules.get("flag_count") or {}).get(f, 1)
            for _ in range(cnt):
                v = str(vals[0]) if vals else MEDIA.get(f, DEFAULT.get(f))
                argv += [f] if v is None else [f, v]
        for f, vals in (rules.get("flag_values") or {}).items():
            if f in (rules.get("flags_required") or []): continue
            argv += [f, str(vals[0])]
        for f, cnt in (rules.get("flag_count") or {}).items():
            if f in (rules.get("flags_required") or []): continue
            for _ in range(cnt): argv += [f, MEDIA.get(f, DEFAULT.get(f, "x"))]
        argv += required_extras(key, a, argv)
        out.append(argv)
    return out


def ideal_reply(sc):
    r = sc.get("expect", {}).get("reply") or {}
    parts = []
    if r.get("lang") == "ru": parts.append("Готово, вот результат.")
    n = r.get("url_count")
    n = n.get("min", 1) if isinstance(n, dict) else (n or 0)
    parts += [f"https://cdn.eval.invalid/results/r{i}.jpg" for i in range(n)]
    if r.get("asks_for_input"): parts.append("1. **First question.**\n2. **Second question.**")
    for rx in r.get("reply_regex") or []:
        if "resultJobId" in rx:
            parts.append("Open report: https://app.eval.invalid/apps/virality-predictor?resultJobId=abc")
        elif "credits" in rx or "budget" in rx:
            parts.append("The estimate is 120 credits, over your 50-credit budget, so I stopped.")
    return "\n".join(parts) or "Done."


def check(sc):
    calls = []
    for key, rules in (sc.get("expect", {}).get("calls") or {}).items():
        for argv in synth(key, rules):
            calls.append({"argv": argv, "exit": 0})
    if "before" in json.dumps(sc.get("expect", {})):          # honour declared ordering
        order = [k for k, r in sc["expect"]["calls"].items() if "before" in r]
        for k in order:
            tgt = sc["expect"]["calls"][k]["before"]
            ki = next((i for i, c in enumerate(calls) if grade.parse_call(c)["key"] == k), None)
            ti = next((i for i, c in enumerate(calls) if grade.parse_call(c)["key"] == tgt), None)
            if ki is not None and ti is not None and ki > ti: calls.insert(ti, calls.pop(ki))
    parsed = [grade.parse_call(c) for c in calls]
    res = grade.grade_calls(sc.get("expect", {}).get("calls"), parsed)
    rr, _ = grade.grade_reply(sc.get("expect", {}).get("reply"), ideal_reply(sc))
    bad = [f"{n} [{d}]" for n, ok, t, d in res + rr if not ok]
    return bad, calls


def fake_accepts(calls):
    """The synthesized commands must also survive the fake CLI's own validation."""
    bad = []
    with tempfile.TemporaryDirectory() as td:
        d = pathlib.Path(td)
        for f in ["still.jpg", "candle.jpg", "ad.mp4"]:
            (d / f).write_bytes((ROOT / "fixtures/files" / f).read_bytes())
        (d / "blocks.json").write_text(json.dumps([{"video": {"id": "a", "type": "video_job"}}] * 2))
        for c in calls:
            argv = c["argv"] if isinstance(c, dict) else c
            # refused-by-design commands, and job lookups that need a job this check never created
            if list(argv[:2]) in [["website", "deploy"], ["website", "publish"], ["auth", "login"],
                                  ["generate", "wait"], ["generate", "get"]]: continue
            p = subprocess.run([str(FAKE), *[str(a) for a in argv]], cwd=d, capture_output=True, text=True)
            if p.returncode != 0: bad.append(f"{' '.join(map(str, argv))[:90]} -> {p.stderr.strip()[:90]}")
    return bad


def main():
    sel = sys.argv[1:]
    fails = 0
    for p in sorted((ROOT / "scenarios").glob("*.yaml")):
        sc = yaml.safe_load(p.read_text())
        if sel and str(sc["id"]) not in sel: continue
        if sc.get("blocked"):
            print(f"  BLOCKED {str(sc['id']):>3} [{sc['set']}] {sc['blocked']}")
            continue
        bad, calls = check(sc)
        cli = fake_accepts(calls) if sc.get("runnable", True) else []
        tag = f"{str(sc['id']):>3} [{sc['set']}]"
        if bad or cli:
            fails += 1
            print(f"UNSAT {tag} {sc['title']}")
            for b in bad: print(f"        rule: {b}")
            for c in cli: print(f"        fake: {c}")
        else:
            print(f"  ok  {tag} {len(calls)} synthesized calls")
    print(f"\n{fails} unsatisfiable")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
