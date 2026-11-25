import unittest

from iphone_button_remote.live_wheel import WheelMotion


class WheelMotionTests(unittest.TestCase):
    def test_small_deltas_accumulate(self):
        motion = WheelMotion()
        motion.push(0, 10.0)
        self.assertEqual(motion.take_step(32), 0)
        for index in range(10):
            motion.push(1, 10.02 + index * 0.02)
        self.assertEqual(motion.take_step(32), 1)
        self.assertEqual(motion.take_step(32), 0)

    def test_quick_turn_builds_more_motion_and_releases_sooner(self):
        motion = WheelMotion()
        motion.push(120, 10.0)
        self.assertEqual(motion.take_step(60), 14)
        self.assertAlmostEqual(motion.idle_at, 10.18)
        motion.push(120, 10.02)
        self.assertEqual(motion.take_step(60), 35)
        self.assertAlmostEqual(motion.idle_at, 10.10)

    def test_pending_motion_is_bounded_and_cleared_on_reverse(self):
        motion = WheelMotion()
        motion.push(1200, 10.0)
        self.assertEqual(motion.pending_counts, 60)
        self.assertEqual(motion.take_step(7), 7)
        motion.push(-120, 10.02)
        self.assertEqual(motion.take_step(32), -14)
        self.assertEqual(motion.take_step(32), 0)

    def test_pause_discards_old_counts(self):
        motion = WheelMotion()
        motion.push(240, 10.0)
        motion.push(120, 10.3)
        self.assertEqual(motion.take_step(60), 14)

    def test_zero_does_not_extend_a_turn(self):
        motion = WheelMotion()
        motion.push(120, 10.0)
        motion.push(0, 10.15)
        self.assertAlmostEqual(motion.idle_at, 10.18)
