#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check charge thresholds, invalid readings, and failed control writes."""
from pathlib import Path
import subprocess
import tempfile
import unittest

POLICY = Path(__file__).with_name('charge-policy')


def run(function, *arguments):
    return subprocess.run(
        ['bash', '-c', 'source "$1"; shift; "$@"', 'charge-test', str(POLICY),
         function, *map(str, arguments)], capture_output=True, text=True)


class ChargePolicyTests(unittest.TestCase):
    def select(self, capacity=70, temperature=250, present=1, health='Good',
               voltage=4000000, current='[auto] inhibit-charge'):
        result = run('select_behaviour', capacity, temperature, present, health,
                     voltage, current)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_stop_at_80_percent(self):
        for capacity in (80, 81, 100):
            self.assertEqual(self.select(capacity=capacity), 'inhibit-charge')

    def test_restart_at_78_percent(self):
        for capacity in (0, 77, 78):
            self.assertEqual(self.select(capacity=capacity,
                                        current='auto [inhibit-charge]'), 'auto')

    def test_79_percent_keeps_the_selected_state(self):
        self.assertEqual(self.select(capacity=79), 'auto')
        self.assertEqual(self.select(capacity=79,
                                    current='auto [inhibit-charge]'), 'inhibit-charge')

    def test_temperature_limits(self):
        for temperature in (-1, 0, 99, 400, 600, 1000):
            self.assertEqual(self.select(temperature=temperature), 'inhibit-charge')
        for temperature in (100, 250, 399):
            self.assertEqual(self.select(temperature=temperature), 'auto')

    def test_voltage_limits(self):
        for voltage in (0, 2999999, 4450001, 9999999):
            self.assertEqual(self.select(voltage=voltage), 'inhibit-charge')
        for voltage in (3000000, 4000000, 4450000):
            self.assertEqual(self.select(voltage=voltage), 'auto')

    def test_presence_and_health(self):
        for present in ('unknown', '', 0, 2):
            self.assertEqual(self.select(present=present), 'inhibit-charge')
        for health in ('unknown', '', 'Overheat', 'Dead', 'Over voltage'):
            self.assertEqual(self.select(health=health), 'inhibit-charge')

    def test_invalid_readings_inhibit_without_arithmetic_errors(self):
        for value in ('unknown', '', '1\n2', '-1', '1.5', '1+1', '999999999999999999999999'):
            for field in ('capacity', 'temperature', 'voltage'):
                self.assertEqual(self.select(**{field: value}), 'inhibit-charge')
        self.assertEqual(self.select(capacity=101), 'inhibit-charge')

    def test_leading_zero_values_use_decimal(self):
        self.assertEqual(self.select(capacity='078', temperature='099'), 'inhibit-charge')
        self.assertEqual(self.select(capacity='078', temperature='100'), 'auto')

    def test_invalid_control_state_inhibits(self):
        for current in ('unknown', '', 'auto inhibit-charge',
                        '[auto] [inhibit-charge]', 'auto inhibit-charge [force-discharge]'):
            self.assertEqual(self.select(current=current), 'inhibit-charge')

    def test_failed_sensor_read_is_unknown(self):
        with tempfile.TemporaryDirectory() as root:
            result = run('read_field', Path(root) / 'missing')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'unknown')

    def test_sensor_read_error_discards_partial_data(self):
        result = subprocess.run([
            'bash', '-c', 'source "$1"; cat() { printf "70"; return 1; }; read_field /sensor',
            'charge-test', str(POLICY)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'unknown')

    def test_failed_readback_requests_inhibit(self):
        with tempfile.TemporaryDirectory() as root:
            control = Path(root) / 'control'
            control.write_text('[auto] inhibit-charge\n')
            result = run('write_behaviour', control, 'auto')
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(control.read_text(), 'inhibit-charge\n')
            self.assertIn('Charge inhibit was requested.', result.stderr)

    def test_valid_readback_succeeds(self):
        with tempfile.TemporaryDirectory() as root:
            control = Path(root) / 'control'
            result = subprocess.run([
                'bash', '-c', 'source "$1"; read_field() { printf "[auto] inhibit-charge"; }; write_behaviour "$2" auto',
                'charge-test', str(POLICY), str(control)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(control.read_text(), 'auto\n')

    def test_failed_control_write_is_reported(self):
        result = run('write_behaviour', '/dev/null/charge-control', 'auto')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Cannot request charge inhibit', result.stderr)


if __name__ == '__main__':
    unittest.main()
