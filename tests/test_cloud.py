import tempfile
import unittest
from pathlib import Path

from vital_mcp import cloud, preset

ROOT = Path(__file__).resolve().parents[1]


class CloudTests(unittest.TestCase):
    def setUp(self):
        self.recipe = cloud.read(ROOT / "recipes/demon-screech.json")

    def test_roundtrip(self):
        patch = cloud.build(self.recipe)
        with tempfile.TemporaryDirectory() as folder:
            path = preset.save(patch, Path(folder) / "test.vital")
            loaded = cloud.read(path)
            self.assertEqual(patch, loaded)
            with self.assertRaises(FileExistsError):
                preset.save(patch, path)
        self.assertEqual(cloud.validate(loaded)["routes"], 8)
        self.assertEqual(loaded["macro4"], "Space")
        self.assertEqual(loaded["settings"]["lfo_1_tempo"], 9)

    def test_committed_demo(self):
        patch = cloud.read(ROOT / "output/Demon Screech 180 BPM.vital")
        self.assertEqual(cloud.validate(patch)["structural_validation"], "passed")
        self.assertEqual(patch["preset_name"], self.recipe["name"])

    def test_clamp_rejected(self):
        self.recipe["parameters"]["polyphony"] = 100
        with self.assertRaisesRegex(ValueError, "clamped"):
            cloud.build(self.recipe)

    def test_nonfinite_rejected(self):
        patch = cloud.build(self.recipe)
        patch["settings"]["volume"] = float("nan")
        with self.assertRaisesRegex(ValueError, "volume"):
            cloud.validate(patch)

    def test_bad_route_rejected(self):
        self.recipe["modulations"][0]["destination"] = "filter_1_model"
        with self.assertRaises(ValueError):
            cloud.build(self.recipe)

    def test_corrupt_wavetable_rejected(self):
        patch = cloud.build(self.recipe)
        patch["settings"]["wavetables"][0]["groups"][0]["components"][0]["keyframes"][0]["wave_data"] = "AAAA"
        with self.assertRaisesRegex(ValueError, "wavetable size"):
            cloud.validate(patch)


if __name__ == "__main__":
    unittest.main()
