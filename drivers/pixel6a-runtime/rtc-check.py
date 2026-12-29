#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check RTC reads and apply an explicit clock policy."""
import argparse
from datetime import datetime, timezone
import fcntl
from pathlib import Path
import struct
import subprocess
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



def advance_system_clock(epoch, current):
    if epoch <= current + 2:
        return False
    time.clock_settime(time.CLOCK_REALTIME, epoch)
    return True


def encode_time(value):
    if not 2000 <= value.year <= 2127:
        raise ValueError('The system date is outside the RTC range.')
    return struct.pack('9i', value.second, value.minute, value.hour,
                       value.day, value.month - 1, value.year - 1900,
                       (value.weekday() + 1) % 7, value.timetuple().tm_yday - 1, 0)


def sync_hardware_time(device, value, synchronized):
    if not synchronized:
        return False
    fcntl.ioctl(device.fileno(), 0x4024700A, encode_time(value))
    actual = read_time(device)
    if abs((actual - value).total_seconds()) > 3:
        raise ValueError('The RTC write readback differs from system UTC.')
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--advance-system-time', action='store_true')
    group.add_argument('--sync-hardware-time', action='store_true')
    args = parser.parse_args()
    with open('/dev/rtc0', 'rb', buffering=0) as device:
        first = read_time(device)
        time.sleep(1.1)
        second = read_time(device)
        sysfs = int(Path('/sys/class/rtc/rtc0/since_epoch').read_text())
        elapsed = verify_samples(first, second, sysfs)
        if args.advance_system_time:
            changed = advance_system_clock(second.timestamp(), time.time())
            print('System clock advanced from RTC.' if changed else
                  'System clock kept. RTC is not newer.')
        elif args.sync_hardware_time:
            state = subprocess.check_output(
                ['timedatectl', 'show', '-p', 'NTPSynchronized', '--value'],
                text=True, timeout=5).strip()
            changed = sync_hardware_time(device, datetime.now(timezone.utc), state == 'yes')
            print('RTC synchronized from system UTC.' if changed else
                  'RTC synchronization skipped. NTP is not synchronized.')
        else:
            print(f'RTC time reads passed. UTC={second.isoformat()}. Advance={elapsed} seconds.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, struct.error, subprocess.SubprocessError) as error:
        raise SystemExit(str(error)) from None
