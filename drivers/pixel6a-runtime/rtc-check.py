#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check RTC time reads. Do not set a clock or alarm."""
from datetime import datetime, timezone
import fcntl
from pathlib import Path
import struct
import time

RTC_RD_TIME = 0x80247009


def decode_time(data):
    second, minute, hour, day, month, year, weekday, yearday, _ = struct.unpack('9i', data)
    if not 100 <= year <= 227 or not 0 <= weekday <= 6 or not 0 <= yearday <= 365:
        raise ValueError('The RTC date fields are invalid.')
    return datetime(year + 1900, month + 1, day, hour, minute, second, tzinfo=timezone.utc)


def read_time(device):
    data = bytearray(36)
    fcntl.ioctl(device.fileno(), RTC_RD_TIME, data, True)
    return decode_time(data)


def verify_samples(first, second, sysfs):
    elapsed = (second - first).total_seconds()
    if not 1 <= elapsed <= 5:
        raise ValueError('The RTC time did not advance as expected.')
    if not 0 <= sysfs - int(second.timestamp()) <= 2:
        raise ValueError('RTC ioctl and sysfs time differ.')
    return int(elapsed)


def main():
    with open('/dev/rtc0', 'rb', buffering=0) as device:
        first = read_time(device)
        time.sleep(1.1)
        second = read_time(device)
        sysfs = int(Path('/sys/class/rtc/rtc0/since_epoch').read_text())
        elapsed = verify_samples(first, second, sysfs)
    print(f'RTC time reads passed. UTC={second.isoformat()}. Advance={elapsed} seconds.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, struct.error) as error:
        raise SystemExit(str(error)) from None
