#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check thermal limits, sensor failures, and recovery hysteresis."""
from pathlib import Path
import importlib.util
import unittest

path = Path(__file__).with_name('cpu-guard.py')
spec = importlib.util.spec_from_file_location('cpu_guard', path)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


class ThermalPolicy(unittest.TestCase):
    def test_sensor_read_failure_selects_limits(self):
        for current in (False, True):
            for temperatures, battery in ((None, 300), ([45000] * 3, None), ([], 300)):
                self.assertTrue(guard.limited_state(current, temperatures, battery))

    def test_each_bad_cpu_sensor_selects_limits(self):
        for index in range(3):
            for value in (14999, 125001):
                readings = [45000] * 3
                readings[index] = value
                self.assertTrue(guard.limited_state(False, readings, 300))

    def test_bad_battery_sensor_selects_limits(self):
        for value in (-1, 601):
            self.assertTrue(guard.limited_state(False, [45000] * 3, value))

    def test_each_hot_cpu_selects_limits(self):
        for index in range(3):
            readings = [45000] * 3
            readings[index] = 70000
            self.assertTrue(guard.limited_state(False, readings, 300))

    def test_hot_battery_selects_limits(self):
        self.assertTrue(guard.limited_state(False, [45000] * 3, 400))

    def test_all_sensors_must_cool_before_release(self):
        for index in range(3):
            readings = [45000] * 3
            readings[index] = 60001
            self.assertTrue(guard.limited_state(True, readings, 380))
        self.assertTrue(guard.limited_state(True, [60000] * 3, 381))
        self.assertFalse(guard.limited_state(True, [60000] * 3, 380))

    def test_hysteresis_keeps_both_prior_states(self):
        for current in (False, True):
            self.assertEqual(guard.limited_state(current, [65000] * 3, 390), current)

    def test_sensor_recovery_uses_cool_thresholds(self):
        limited = guard.limited_state(False, None, 300)
        self.assertTrue(guard.limited_state(limited, [65000] * 3, 300))
        self.assertFalse(guard.limited_state(limited, [45000] * 3, 300))


if __name__ == '__main__':
    unittest.main()
