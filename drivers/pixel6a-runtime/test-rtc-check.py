#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test invalid RTC dates, stale samples, and time disagreement."""
from datetime import datetime, timedelta, timezone
import importlib.util
from pathlib import Path
import struct
import unittest

spec = importlib.util.spec_from_file_location('rtc_check', Path(__file__).with_name('rtc-check.py'))
rtc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rtc)


class RtcTests(unittest.TestCase):
    def setUp(self):
        self.first = datetime(2026, 12, 27, 12, 17, 24, tzinfo=timezone.utc)
        self.second = self.first + timedelta(seconds=1)

    def test_valid_utc_date(self):
        data = struct.pack('9i', 24, 17, 12, 27, 11, 126, 0, 360, 0)
        self.assertEqual(rtc.decode_time(data), self.first)

    def test_invalid_calendar_date(self):
        data = struct.pack('9i', 0, 0, 0, 30, 1, 126, 0, 60, 0)
        with self.assertRaises(ValueError):
            rtc.decode_time(data)

    def test_invalid_weekday(self):
        data = struct.pack('9i', 24, 17, 12, 27, 11, 126, 7, 360, 0)
        with self.assertRaises(ValueError):
            rtc.decode_time(data)

    def test_valid_advancing_samples(self):
        self.assertEqual(rtc.verify_samples(self.first, self.second, int(self.second.timestamp())), 1)

    def test_stale_or_backward_time(self):
        for second in (self.first, self.first - timedelta(seconds=1)):
            with self.assertRaises(ValueError):
                rtc.verify_samples(self.first, second, int(second.timestamp()))

    def test_sysfs_disagreement(self):
        for offset in (-1, 3):
            with self.assertRaises(ValueError):
                rtc.verify_samples(self.first, self.second, int(self.second.timestamp()) + offset)


if __name__ == '__main__':
    unittest.main()
