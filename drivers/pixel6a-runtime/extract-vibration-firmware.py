#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Install the stock CS40L26 firmware before hardware startup."""
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile

FILES = ('cs40l26.wmfw', 'cs40l26.bin', 'cs40l26-svc.bin',
         'cs40l26-dvl.bin', 'cs40l26-calib.wmfw')


def valid(path):
    return path.exists() and stat.S_ISREG(path.lstat().st_mode) and 0 < path.stat().st_size <= 1024 * 1024


def main():
    if os.geteuid() != 0 or not Path('/.pixel6a-fedora-root').is_file():
        raise ValueError('Use the Fedora phone root.')
    firmware = Path('/usr/lib/firmware')
    marker = firmware / '.pixel6a-vibration-stock-ready'
    if marker.exists() and all(valid(firmware / name) for name in FILES):
        print('Stock vibration firmware is already installed.')
        return
    reader = Path(__file__).with_name('read-stock-vendor.py')
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix='.vibration-', dir=firmware) as directory:
        stage = Path(directory)
        image = stage / 'vendor.img'
        subprocess.run(['python3', str(reader), str(image)], check=True, timeout=90)
        for name in FILES:
            source = '/firmware/' + name
            result = subprocess.run(['debugfs', '-R', 'stat ' + source, str(image)],
                                    capture_output=True, text=True, check=True, timeout=20)
            size = re.search(r'\bSize:\s*(\d+)', result.stdout)
            if size is None or not re.search(r'\bType:\s+regular\b', result.stdout):
                raise ValueError('The stock vibration file is absent: ' + name)
            expected = int(size[1])
            if not 0 < expected <= 1024 * 1024:
                raise ValueError('The stock vibration file size is invalid: ' + name)
            output = stage / name
            subprocess.run(['debugfs', '-R', f'dump {source} "{output}"', str(image)],
                           capture_output=True, text=True, check=True, timeout=20)
            if not valid(output) or output.stat().st_size != expected:
                raise ValueError('The stock vibration extraction failed: ' + name)
            os.chmod(output, 0o644)
        if (stage / 'cs40l26.wmfw').read_bytes()[:4] != b'WMFW':
            raise ValueError('The stock vibration firmware header is invalid.')
        image.unlink()
        for name in FILES:
            (stage / name).replace(firmware / name)
        os.sync()
        stamp = stage / 'ready'
        stamp.write_text('1\n')
        os.chmod(stamp, 0o644)
        stamp.replace(marker)
        os.sync()
    print('Stock vibration firmware is installed. The super partition was read-only.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error)) from None
