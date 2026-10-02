#!/usr/bin/env python3
"""Derive fixtures/cli/models.json from the CLI repo's generated MODELS.md.

MODELS.md is itself generated from `higgsfield model list` / `model get`, so this
is the closest thing to a captured catalog without a login. The output is marked
`derived`; `tools/capture.sh` replaces it with real captures once you can log in.
"""
import json, re, sys, datetime, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "fixtures/source/MODELS.md"
OUT = ROOT / "fixtures/cli/models.json"

CATEGORY = {"Image": "image", "Video": "video", "Video explainer jobs": "video",
            "3D": "3d", "Audio": "audio"}

def parse(md: str):
    models, cat, cur = [], None, None
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i]
        m = re.match(r"^## (.+?)(?: \(\d+\))?$", ln)
        if m:
            cat = CATEGORY.get(m.group(1), m.group(1).lower()); i += 1; continue
        m = re.match(r"^### (\S+) — (.+)$", ln)
        if m:
            cur = {"id": m.group(1), "name": m.group(2).strip(), "category": cat,
                   "description": "", "params": {}, "constraints": []}
            models.append(cur); i += 1; continue
        if cur is None:
            i += 1; continue
        if ln.startswith("| `--"):
            cells = [c.strip() for c in ln.strip("|").split("|")]
            flag_cell, req, default, values = cells[0], cells[1], cells[2], cells[3]
            names = [n.replace("-", "_") for n in re.findall(r"--([a-z0-9_-]+)", flag_cell)]
            p = {"required": req == "true"}
            if len(names) > 1: p["aliases"] = names[1:]
            if "(repeated)" in flag_cell or re.search(r"\(\d+\.\.\d+\)", flag_cell): p["repeat"] = True
            if "UUID or path" in values: p["media"] = True
            enum = re.findall(r"`([^`]+)`", values)
            # "JSON array via `@file`" is prose about how to pass the value, not a closed set of
            # allowed values. Treating it as an enum made --items @blocks.json fail validation.
            if enum and not p.get("media") and not any(e.startswith("@") for e in enum): p["values"] = enum
            else: p["type"] = values
            d = re.findall(r"`([^`]+)`", default)
            if d: p["default"] = d[0]
            cur["params"][names[0]] = p
        elif ln.startswith("- ") and i > 0 and any(l.strip() == "Constraints:" for l in lines[max(0, i-6):i]):
            cur["constraints"].append(ln[2:].strip())
        elif ln.strip() and not ln.startswith(("|", "```", "-", "#", "higgsfield")) and not cur["params"] and not cur["description"]:
            cur["description"] = ln.strip()
        i += 1
    return models

if __name__ == "__main__":
    models = parse(SRC.read_text())
    out = {"_meta": {"source": "derived", "from": "https://raw.githubusercontent.com/higgsfield-ai/cli/main/MODELS.md",
                     "derived_on": datetime.date.today().isoformat(),
                     "note": "JSON shape is the harness's own; the real `model list --json` shape is unknown until captured."},
           "models": models}
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    by_cat = {}
    for m in models: by_cat[m["category"]] = by_cat.get(m["category"], 0) + 1
    print(f"{len(models)} models -> {OUT.relative_to(ROOT)}  {by_cat}")
    # ponytail: self-check — fails if the table format drifts
    g = next(m for m in models if m["id"] == "gpt_image_2_5")
    assert g["params"]["prompt"]["required"] and "16:9" in g["params"]["aspect_ratio"]["values"], g
    assert "image" in g["params"]["image_references"].get("aliases", []), g["params"]["image_references"]
