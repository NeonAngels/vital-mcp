# Vital sound design (cloud only)

Goal: produce original, self-contained .vital presets for the user's existing FL Studio/Vital workflow. No local MCP server, DAW automation, desktop installs, or web app.

## Fast path
- Read `recipes/demon-screech.json` as the recipe example, then only the relevant parameter entries in `vital_mcp/schema.json` (use a Python lookup, not the entire schema).
- Reuse `vital_mcp/cloud.py`, `preset.py`, `params.py`, and `wavetable.py`. Do not reimplement the Vital format.
- For a new sound create a small JSON recipe in `recipes/` and run `python -m vital_mcp.cloud generate recipes/<name>.json` from the repo root. Python >=3.10 and numpy are the only requirements for this route. Install numpy in the remote environment only if missing.
- Output to `output/`. Do not overwrite an existing preset; use a new version/name or scratch output for experiments. Keep original user inputs unchanged.
- Validate with `python -m vital_mcp.cloud validate "output/<name>.vital"`. Reject clamping warnings or invalid routes. Run `python -m unittest discover -s tests -p test_cloud.py` when changing the pipeline.
- Prefer tempo-synced rhythmic modulation. BPM is a design/preview setting; Vital follows the DAW host BPM, not metadata.
- Optional rendering: use the existing renderer only with a permitted Vital VST3 and DawDreamer available remotely. Use `python -m vital_mcp.cloud render "output/<name>.vital" --bpm 180 --out output/<name>.wav`. No fake preview. Report unavailable rendering and that audible quality/import remains unverified.
- Avoid full repo scans, huge preset dumps, unnecessary dependency installation, repeated generation, and broad rewrites. Read recipe/schema excerpts, run targeted tests, and summarize only relevant results. Do not claim a sound is good or clipping-free without testing.
- Work on the requested branch. Never merge into main without explicit approval.
