#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test invalid RTC dates, stale samples, and time disagreement."""
from datetime import datetime, timedelta, timezone
import importlib.util
from pathlib import Path
import struct
import unittest
from unittest.mock import Mock, patch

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


class ClockPolicyTests(unittest.TestCase):
    def test_boot_never_moves_time_backward(self):
        with patch.object(rtc.time, 'clock_settime') as set_clock:
            for value in (900, 1000, 1002):
                self.assertFalse(rtc.advance_system_clock(value, 1000))
            set_clock.assert_not_called()

    def test_newer_rtc_advances_system_clock(self):
        with patch.object(rtc.time, 'clock_settime') as set_clock:
            self.assertTrue(rtc.advance_system_clock(1003, 1000))
            set_clock.assert_called_once_with(rtc.time.CLOCK_REALTIME, 1003)

    def test_unsynchronized_system_never_writes_rtc(self):
        with patch.object(rtc.fcntl, 'ioctl') as ioctl:
            self.assertFalse(rtc.sync_hardware_time(Mock(), datetime.now(timezone.utc), False))
            ioctl.assert_not_called()

    def test_calendar_range_rejects_unsupported_dates(self):
        for year in (1999, 2128):
            with self.assertRaises(ValueError):
                rtc.encode_time(datetime(year, 1, 1, tzinfo=timezone.utc))

    def test_leap_date_and_sunday_encoding(self):
        value=datetime(2028, 2, 29, 13, 17, 24, tzinfo=timezone.utc)
        data=rtc.encode_time(value)
        self.assertEqual(rtc.decode_time(data), value)
        sunday=datetime(2026, 12, 27, tzinfo=timezone.utc)
        self.assertEqual(struct.unpack('9i', rtc.encode_time(sunday))[6], 0)

    def test_sync_requires_matching_readback(self):
        value=datetime(2026, 12, 29, tzinfo=timezone.utc)
        with patch.object(rtc.fcntl,'ioctl'), patch.object(rtc,'read_time',return_value=value+timedelta(seconds=4)):
            with self.assertRaises(ValueError):
                rtc.sync_hardware_time(Mock(),value,True)

    def test_sync_accepts_verified_readback(self):
        value=datetime(2026, 12, 29, tzinfo=timezone.utc)
        with patch.object(rtc.fcntl,'ioctl') as ioctl, patch.object(rtc,'read_time',return_value=value):
            self.assertTrue(rtc.sync_hardware_time(Mock(),value,True))
            ioctl.assert_called_once()


if __name__ == '__main__':
    unittest.main()
