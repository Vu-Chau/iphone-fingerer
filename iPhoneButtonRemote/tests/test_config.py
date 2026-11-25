import tempfile
import unittest
from pathlib import Path

from iphone_button_remote.config import Action, Config, Point, Sample, load_config, make_swipe, save_config


class ConfigTests(unittest.TestCase):
    def test_custom_swipe_retains_endpoints_and_timing(self):
        samples = (Sample(0, Point(.25, .25)), Sample(80, Point(.5, .25)), Sample(240, Point(.5, .5)))
        self.assertEqual(make_swipe(samples), Action("recorded_swipe", samples))

    def test_invalid_binding_keeps_previous_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bindings.json"
            original = Config(button2=Action("tap", (Sample(0, Point(.5, .5)),)))
            save_config(path, original)
            before = path.read_bytes()
            for action in (Action("recorded_swipe"), Action("tap", (Sample(0, Point(1.1, .5)),))):
                with self.subTest(action=action), self.assertRaises(ValueError):
                    save_config(path, Config(button2=action))
                self.assertEqual(path.read_bytes(), before)
            self.assertEqual(load_config(path), original)

    def test_reject_incomplete_or_out_of_order_swipe(self):
        start, middle, end = Sample(0, Point(0, 0)), Sample(60, Point(.2, .1)), Sample(10, Point(.2, .3))
        for invalid in ((start,), (start, middle, end)):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                make_swipe(invalid)
