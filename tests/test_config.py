import tempfile
import unittest
from pathlib import Path

from flakewarden.config import Config, ConfigError, load


def load_text(text):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "c.toml"
        path.write_text(text)
        return load(path)


class ConfigTests(unittest.TestCase):
    def test_defaults_without_file(self):
        self.assertEqual(load(Path("/nonexistent")), Config())

    def test_overrides(self):
        self.assertEqual(load_text("keep_runs = 10\nslow_ratio = 3").keep_runs, 10)

    def test_rejects_bad_input(self):
        for text in ("nope = 1", "keep_runs = 'x'", "keep_runs = 0", "keep_runs = ["):
            with self.subTest(text=text), self.assertRaises(ConfigError):
                load_text(text)


if __name__ == "__main__":
    unittest.main()
