#!/usr/bin/env python3
"""Build fixtures/cli/models.json from the REAL captured catalog (fixtures/captured/).

Replaces tools/derive_fixtures.py, which parsed the CLI repo's generated MODELS.md. That file is
stale: it documents 58 models while the live account resolves 100+, and it omits ids the skills
actually invoke. Run tools/capture.sh first.

Media params are objects/arrays in the live schema (`start_image: object|null`,
`image_references: array`), and the CLI exposes them as flags with short aliases, so those are
mapped back to the flag spellings the fake validates.
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CAP = ROOT / "fixtures/captured"
OUT = ROOT / "fixtures/cli/models.json"

# live param name -> short alias the CLI also accepts (from `generate create --help` and media-inputs.md)
ALIAS = {"image_references": ["image"], "video_references": ["video"], "audio_references": ["audio"],
         # `medias` is a generic required media array (e.g. brain_activity). The CLI exposes it through
         # role flags and maps them; the real error for omitting it is "Missing required params: medias".
         "medias": ["video", "image", "audio", "start_image", "end_image",
                    "image_references", "video_references", "audio_references"],
         # higgsfield-soul-id/SKILL.md: "`--soul-id` is sent as the model's `custom_reference_id`"
         "custom_reference_id": ["soul_id"]}
MEDIA = re.compile(r"^(image|video|audio|start_image|end_image|mask|medias)(_references)?$")


def is_media(name, spec):
    if MEDIA.match(name):
        return spec.get("type", "").startswith(("object", "array")) or name.endswith("_references") or name in ("image", "video", "audio")
    return False


def convert(doc):
    params = {}
    for p in doc.get("params") or []:
        name = p["name"]
        out = {"required": bool(p.get("required"))}
        if name in ALIAS:
            out["aliases"] = ALIAS[name]
        if p.get("type", "").startswith("array") or name.endswith("_references"):
            out["repeat"] = True
        if is_media(name, p):
            out["media"] = True
            out["type"] = "UUID or path"
        elif p.get("enum"):
            out["values"] = [str(v) for v in p["enum"]]
        else:
            out["type"] = p.get("type", "string")
        if p.get("default") is not None:
            out["default"] = str(p["default"]).lower() if isinstance(p["default"], bool) else str(p["default"])
        params[name] = out
    return {"id": doc["job_type"], "name": doc.get("display_name") or doc["job_type"],
            "category": doc.get("type", "image"), "description": "",
            "params": params, "constraints": list(doc.get("rules") or [])}


def main():
    if not (CAP / "model-list.json").exists():
        sys.exit("no capture found — run tools/capture.sh with a logged-in CLI first")
    listed = {m["job_type"] for m in json.loads((CAP / "model-list.json").read_text())}
    models, aliases = {}, {}
    for f in sorted(CAP.glob("model-get-*.json")):
        asked = f.name[len("model-get-"):-len(".json")]
        try:
            doc = json.loads(f.read_text())
        except json.JSONDecodeError:
            continue
        if "job_type" not in doc:
            continue
        m = convert(doc)
        if asked != m["id"]:                       # `model get nano_banana_2` -> nano_banana_pro
            aliases[asked] = m["id"]
            alias_entry = dict(m, id=asked, alias_of=m["id"])
            models[asked] = alias_entry
        models.setdefault(m["id"], m)
        m["listed"] = m["id"] in listed
    for a, target in aliases.items():
        models[a]["listed"] = False
    out = {"_meta": {"source": "captured",
                     "cli_version": (CAP / "version.txt").read_text().strip() if (CAP / "version.txt").exists() else "?",
                     "captured_at": (CAP / "captured_at.txt").read_text().strip() if (CAP / "captured_at.txt").exists() else "?",
                     "listed_by_model_list": len(listed), "resolvable_by_model_get": len(models),
                     "aliases": aliases,
                     "note": "`model get` resolves more ids than `model list` returns, so `model list` is not a complete catalog."},
           "models": sorted(models.values(), key=lambda m: m["id"])}
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    unlisted = [m["id"] for m in out["models"] if not m["listed"]]
    print(f"{len(out['models'])} models -> {OUT.relative_to(ROOT)}  (listed {len(listed)}, alias/unlisted {len(unlisted)}: {unlisted})")
    # ponytail: self-check — the ids the scenarios depend on must survive the conversion
    g = models["gpt_image_2_5"]
    assert g["params"]["prompt"]["required"] and "16:9" in g["params"]["aspect_ratio"]["values"], g
    assert "image" in g["params"]["image_references"]["aliases"]
    s = models["seedance_2_5"]
    assert s["params"]["start_image"]["media"] and "omni_reference" in s["params"]["mode"]["values"], s
    assert models["nano_banana_2"]["alias_of"] == "nano_banana_pro"
    b = models["brain_activity"]["params"]["medias"]
    assert b["required"] and b["media"] and "video" in b["aliases"], b
    assert "soul_id" in models["text2image_soul_v2"]["params"]["custom_reference_id"]["aliases"]


if __name__ == "__main__":
    main()
