"""The sleep keys of both data shapes, and every zone token, must be understood."""
import re
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"


class DemoDataShapeTests(unittest.TestCase):
    def test_both_sleep_key_spellings_are_read(self):
        source = (APP / "garmin_engine.py").read_text(encoding="utf-8")
        for key in ("totalSleepTimeInSeconds", "sleepTimeSeconds", "deepTime", "deepSleepSeconds",
                    "lightTime", "lightSleepSeconds"):
            self.assertIn(f'"{key}"', source, key)

    def test_every_token_used_by_the_templates_is_defined(self):
        source = (APP / "garmin_engine.py").read_text(encoding="utf-8")
        known = set(re.findall(r'"(\[\[[A-Z0-9_]+\]\])"', source))
        used = set()
        for path in APP.rglob("*.py"):
            used |= set(re.findall(r"\[\[[A-Z][A-Z0-9_]+\]\]", path.read_text(encoding="utf-8")))
        self.assertEqual(sorted(used - known), [])


if __name__ == "__main__":
    unittest.main()
