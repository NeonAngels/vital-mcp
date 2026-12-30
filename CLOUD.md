# Cloud-only Vital workflow

The existing repo already has an init patch, parameter conversion, wavetable and LFO construction, modulation routing, and a real Vital renderer. The new `vital_mcp.cloud` module calls those implementations directly without registering an MCP server.

## Use from Codex Cloud
Select this repository and the cloud branch in a Codex coding task. From the repository root in the remote environment, use Python 3.10+ and NumPy. If NumPy is absent, install it in the remote environment (`python -m pip install numpy`); the normal generation route does not need the MCP SDK, FL Studio, Vital, or a plugin host on the server.

Ask Codex for an original sound, then have it save a recipe in `recipes/`, generate to `output/`, validate, and return a link to the preset on the working branch.

```sh
python -m vital_mcp.cloud generate recipes/demon-screech.json --out /tmp/vital-test
python -m vital_mcp.cloud validate "/tmp/vital-test/Demon Screech 180 BPM.vital"
python -m unittest discover -s tests -p test_cloud.py
```

For new recipes omit the --out flag to save to output/. A preset is not overwritten by default.

## Demo: Demon Screech 180 BPM

Download the committed `output/Demon Screech 180 BPM.vital` using GitHub's raw/download button. Open the preset in Vital (1.5+ per upstream; generated version metadata defaults to 1.6.4). Set FL Studio to 180 BPM. Start with a single C4 note and low monitoring level. The LFO uses eighth-note tempo sync; the synth does not set FL Studio's tempo.

- Aggression: distortion drive.
- Movement: formant amount and pitch-modulation depth.
- Brightness: filter cutoff.
- Space: reverb wet mix.

This is an original sound-design starting point, structurally checked, not yet auditioned in Vital. No copyrighted melodies or external samples are used.

## Optional genuine WAV render
The upstream render path uses DawDreamer and a real Vital VST3. Only enable it in the remote environment if both are available (and you have permission to use the plugin there). If needed, set VITAL_PLUGIN_PATH to the remote plugin path, and install the optional dependencies remotely (dawdreamer and soundfile). Never download a plugin from an unofficial source.

```sh
python -m vital_mcp.cloud render "output/Demon Screech 180 BPM.vital" --bpm 180 --out output/demon-preview.wav
```

The command renders repeated C4 notes, measures the output, and refuses silent/clipping audio rather than writing a misleading preview. A missing renderer returns an error; it does not prevent generation. Structural validation checks schema ranges, indexed values, modulation routes, LFO shape, generated wavetable frames and embedded sample size. It does not prove the plugin loads or sounds as intended.
