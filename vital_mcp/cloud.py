"""Cloud-only recipe generation and structural checks (no MCP server or DAW)."""
import argparse
import base64
import json
import math
from pathlib import Path

import numpy as np

from . import params as P, preset as V, wavetable as W


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(patch):
    """Check the complete generated init-based format, not plugin compatibility."""
    settings = patch["settings"]
    require(isinstance(patch["preset_name"], str) and patch["preset_name"], "Missing preset name")
    require(isinstance(patch["synth_version"], str), "Missing synth version")
    for n, d in P.schema().items():
        value = settings[n]
        require(type(value) in (float, int) and math.isfinite(value)
                and d["min"] <= value <= d["max"], f"Invalid parameter: {n}")
        if d["scale"] == "indexed":
            require(value == int(value), f"Invalid menu index: {n}")
    mods = settings["modulations"]
    require(len(mods) == V.NUM_MODULATIONS, "Wrong modulation slot count")
    pairs = set()
    for mod in mods:
        source, dest = mod["source"], mod["destination"]
        if not source and not dest:
            continue
        require(source in V.MOD_SOURCES and dest in P.schema(), "Invalid modulation route")
        require(P.details(dest)["scale"] != "indexed", "Modulation targets a switch")
        require((source, dest) not in pairs, "Duplicate modulation route")
        pairs.add((source, dest))
    require(len(settings["lfos"]) == V.NUM_LFOS, "Wrong LFO count")
    for lfo in settings["lfos"]:
        count, points, powers = lfo["num_points"], lfo["points"], lfo["powers"]
        require(count >= 2 and len(points) == 2 * count and len(powers) == count, "Invalid LFO size")
        require(all(math.isfinite(x) and 0 <= x <= 1 for x in points), "Invalid LFO points")
        xs = points[::2]
        require(xs[0] == 0 and xs[-1] == 1 and xs == sorted(xs), "Invalid LFO order")
        require(all(math.isfinite(x) for x in powers), "Invalid LFO curve")
    require(len(settings["wavetables"]) == V.NUM_OSCILLATORS, "Wrong wavetable count")
    for table in settings["wavetables"]:
        frames = table["groups"][0]["components"][0]["keyframes"]
        positions = [f["position"] for f in frames]
        require(bool(frames) and positions == sorted(set(positions)) and
                all(0 <= x <= W.MAX_POSITION for x in positions), "Invalid wavetable positions")
        for frame in frames:
            raw = base64.b64decode(frame["wave_data"], validate=True)
            require(len(raw) == W.FRAME_SIZE * 4, "Invalid wavetable size")
            require(np.isfinite(np.frombuffer(raw, dtype="<f4")).all(), "Nonfinite wavetable")
    sample = settings["sample"]
    require(len(base64.b64decode(sample["samples"], validate=True)) == sample["length"] * 2,
            "Invalid embedded sample")
    return {"parameters": len(P.schema()), "routes": len(pairs), "structural_validation": "passed"}


def build(recipe):
    allowed = {"name", "bpm", "author", "style", "comments", "macros", "parameters",
               "modulations", "wavetables", "lfos"}
    require(not (recipe.keys() - allowed), "Unknown recipe keys")
    bpm = recipe.get("bpm", 120)
    require(type(bpm) in (int, float) and math.isfinite(bpm) and 20 <= bpm <= 400, "Invalid BPM")
    patch = V.init_preset(recipe["name"])
    V.set_metadata(patch, author=recipe.get("author"), style=recipe.get("style"),
                   comments=recipe.get("comments"), macro_names=recipe.get("macros"))
    _, warnings = V.apply_parameters(patch, recipe.get("parameters", {}))
    require(not warnings, "; ".join(warnings))
    for number, spec in recipe.get("wavetables", {}).items():
        V.set_wavetable(patch, int(number), spec)
    for number, spec in recipe.get("lfos", {}).items():
        V.set_lfo(patch, int(number), spec)
    V.set_modulations(patch, recipe.get("modulations", []))
    validate(patch)
    return patch


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    generate = subs.add_parser("generate")
    generate.add_argument("recipe", type=Path)
    generate.add_argument("--out", type=Path, default=Path("output"))
    check = subs.add_parser("validate")
    check.add_argument("preset", type=Path)
    render = subs.add_parser("render")
    render.add_argument("preset", type=Path)
    render.add_argument("--bpm", type=float, required=True)
    render.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "generate":
        patch = build(read(args.recipe))
        path = V.save(patch, args.out / (V.safe_filename(patch["preset_name"]) + ".vital"))
        print(path)
        print(json.dumps(validate(read(path))))
    elif args.command == "validate":
        print(json.dumps(validate(read(args.preset))))
    else:
        from . import render as R
        patch = read(args.preset)
        validate(patch)
        try:
            # One repeated note tests rhythmic movement without a musical reference.
            audio, _, info = R.render(patch, notes=[
                {"note": "C4", "start": i, "length": 0.8, "velocity": 100}
                for i in range(4)], bpm=args.bpm, tail=1.5)
            stats = R.analyze(audio, info=info)
            require(np.isfinite(audio).all(), "Nonfinite audio")
            require(not stats["silent"] and not stats["clipped_samples"], "Silent or clipping render")
            path = R.output_path(patch["preset_name"], args.out)
            require(not path.exists(), "Preview already exists")
            R.write_wav(audio, path)
            print(json.dumps(stats))
        except R.RenderError as exc:
            parser.exit(2, f"Render unavailable: {exc}\n")


if __name__ == "__main__":
    main()
