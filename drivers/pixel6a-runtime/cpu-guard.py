#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Apply bounded CPU limits with stock dependencies and sensor checks."""
from pathlib import Path
import os
import socket
import subprocess
import time


def limited_state(limited, temperatures, battery):
    if temperatures is None or battery is None or len(temperatures) != 3:
        return True
    if any(t < 15000 or t > 125000 for t in temperatures) or not 0 <= battery <= 600:
        return True
    if max(temperatures) >= 70000 or battery >= 400:
        return True
    if max(temperatures) <= 60000 and battery <= 380:
        return False
    return limited


def notify(message):
    address = os.environ.get('NOTIFY_SOCKET')
    if not address:
        return
    if address.startswith('@'):
        address = '\0' + address[1:]
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as client:
        client.connect(address)
        client.sendall(message.encode())


def main():
    assert Path('/.pixel6a-fedora-root').is_file()
    assert os.uname().release in {'7.3.0-pixel6a.37.fc45.aarch64',
                                '7.3.0-pixel6a.38.fc45.aarch64',
                                '7.3.0-pixel6a.40.fc45.aarch64',
                                '7.3.0-pixel6a.50.fc45.aarch64',
                                '7.3.0-pixel6a.51.fc45.aarch64'}
    policies = sorted(Path('/sys/devices/system/cpu/cpufreq').glob('policy*'))
    assert {p.name for p in policies} == {'policy0', 'policy4', 'policy6'}
    limits = {}
    for policy in policies:
        minimum = int((policy / 'cpuinfo_min_freq').read_text())
        frequencies = [int(x) for x in (policy / 'scaling_available_frequencies').read_text().split()]
        cap = max(f for f in frequencies if f <= 1500000)
        assert minimum < cap
        if policy.name == 'policy0':
            assert 1098000 in frequencies and 1098000 <= cap
        assert 'schedutil' in (policy / 'scaling_available_governors').read_text().split()
        limits[policy] = minimum, cap
    zones = [z for z in Path('/sys/class/thermal').glob('thermal_zone*')
             if (z / 'type').read_text().strip() in {'gs101-big', 'gs101-mid', 'gs101-little'}]
    assert len(zones) == 3
    subprocess.run(['/usr/libexec/pixel6a/cpu-limit.sh'], check=True)
    limited = True
    first = True
    released = False
    cooling = {(d / 'type').read_text().strip(): d
               for d in Path('/sys/class/thermal').glob('cooling_device*')}
    while True:
        try:
            temperatures = [int((z / 'temp').read_text()) for z in zones]
            battery = int(Path('/sys/class/power_supply/max170xx_battery/temp').read_text())
        except (OSError, ValueError):
            temperatures, battery = None, None
        next_limited = limited_state(limited, temperatures, battery)
        # Raise LITTLE first. Lower MID and BIG before lowering LITTLE.
        order = ['policy6', 'policy4', 'policy0'] if next_limited else ['policy0', 'policy4', 'policy6']
        for name in order if first or next_limited != limited else []:
            policy = next(p for p in policies if p.name == name)
            minimum, cap = limits[policy]
            if next_limited:
                (policy / 'scaling_governor').write_text('powersave')
                (policy / 'scaling_min_freq').write_text(str(minimum))
                (policy / 'scaling_max_freq').write_text(str(minimum))
            else:
                if not released:
                    cpu = {'policy0': 0, 'policy4': 4, 'policy6': 6}[name]
                    (cooling['cpufreq-cpu' + str(cpu)] / 'cur_state').write_text('0')
                (policy / 'scaling_max_freq').write_text(str(cap))
                floor = 1098000 if name == 'policy0' else minimum
                (policy / 'scaling_min_freq').write_text(str(floor))
                (policy / 'scaling_governor').write_text('schedutil')
                if name == 'policy0':
                    for _ in range(20):
                        if int((policy / 'scaling_cur_freq').read_text()) >= floor:
                            break
                        time.sleep(0.01)
                    assert int((policy / 'scaling_cur_freq').read_text()) >= floor
        if not released and not next_limited:
            released = True
        if first or next_limited != limited:
            print('CPU limits: ' + ('minimum.' if next_limited else 'adaptive, at most 1500 MHz.'), flush=True)
        limited = next_limited
        if first:
            notify('READY=1')
        first = False
        notify('WATCHDOG=1')
        time.sleep(0.1)


if __name__ == '__main__':
    main()
