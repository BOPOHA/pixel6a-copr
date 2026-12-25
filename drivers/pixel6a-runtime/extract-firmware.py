#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Install stock firmware on the phone before hardware startup."""
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile


FILES = {
    'aoc.bin': ('aoc.bin',),
    'cs35l41-dsp1-spk-prot.wmfw': ('cs35l41-dsp1-spk-prot.wmfw',),
    'cs35l41-dsp1-spk-prot.bin': ('cs35l41-dsp1-spk-prot.bin',),
    'R-cs35l41-dsp1-spk-prot.bin': ('R-cs35l41-dsp1-spk-prot.bin',),
    'updates/brcm/brcmfmac4389c1-pcie.bin': ('fw_bcmdhd.bin',),
    'updates/brcm/brcmfmac4389c1-pcie.txt': ('bcmdhd.cal',),
    'updates/brcm/brcmfmac4389c1-pcie.clm_blob': ('bcmdhd_clm.blob',),
    'updates/brcm/BCM.hcd': ('brcm/BCM.hcd',),
    'pixel6a-mfc/mfc_fw.bin': ('mfc_fw.bin', 'mfc/mfc_fw.bin'),
}
ALIASES = {
    'updates/brcm/brcmfmac4389c1-pcie.txt_ES21': 'brcmfmac4389c1-pcie.txt',
    'updates/brcm/BCM4389C1.hcd': 'BCM.hcd',
    'updates/brcm/BCM4389C1.google,gs101-bluejay.hcd': 'BCM.hcd',
}
STAMP = '.pixel6a-stock-ready'


def debugfs(image, command):
    # No -w option is used. The temporary vendor image stays read-only.
    return subprocess.run(['debugfs', '-R', command, str(image)],
                          capture_output=True, text=True, check=True, timeout=20).stdout


def extract_files(image, destination):
    for target, sources in FILES.items():
        output = destination / target
        output.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
        for source in sources:
            path = '/firmware/' + source
            info = debugfs(image, 'stat ' + path)
            size = re.search(r'\bSize:\s*(\d+)', info)
            if not re.search(r'\bType:\s+regular\b', info) or size is None:
                continue
            expected = int(size[1])
            if not 0 < expected <= 64 * 1024 * 1024:
                raise ValueError('The stock firmware file size is invalid: ' + source)
            quoted = str(output).replace('\\', '\\\\').replace('"', '\\"')
            debugfs(image, f'dump {path} "{quoted}"')
            if not output.is_file() or output.is_symlink() or output.stat().st_size != expected:
                raise ValueError('The stock firmware extraction failed: ' + source)
            os.chmod(output, 0o644)
            break
        else:
            raise ValueError('Missing stock firmware: ' + ', '.join(sources))
    if (destination / 'pixel6a-mfc/mfc_fw.bin').stat().st_size != 722016:
        raise ValueError('The stock MFC firmware size is incorrect.')
    for name, target in ALIASES.items():
        (destination / name).symlink_to(target)


def install_firmware(image, firmware):
    firmware.mkdir(mode=0o755, parents=True, exist_ok=True)
    if (firmware / STAMP).exists():
        return
    with tempfile.TemporaryDirectory(prefix='.pixel6a-extract-', dir=firmware) as temporary:
        stage = Path(temporary)
        extract_files(image, stage)
        # Publish only after all nine source files pass their checks.
        for name in (*FILES, *ALIASES):
            target = firmware / name
            target.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
            (stage / name).replace(target)
        for name in FILES:
            if not stat.S_ISREG((firmware / name).lstat().st_mode):
                raise ValueError('The installed firmware file is not regular: ' + name)
        for name, target in ALIASES.items():
            if os.readlink(firmware / name) != target or not (firmware / name).is_file():
                raise ValueError('The installed firmware alias is invalid: ' + name)
        marker = stage / STAMP
        marker.write_text('1\n')
        os.chmod(marker, 0o644)
        # Flush the files before publishing the completion stamp.
        os.sync()
        marker.replace(firmware / STAMP)
        os.sync()


def main():
    os.umask(0o077)
    firmware = Path('/usr/lib/firmware')
    if (firmware / STAMP).exists():
        return
    if os.geteuid() != 0 or not Path('/.pixel6a-fedora-root').is_file():
        raise ValueError('Use the Fedora firmware startup service.')
    with tempfile.TemporaryDirectory(prefix='pixel6a-vendor-', dir='/run') as temporary:
        image = Path(temporary) / 'vendor.img'
        reader = Path(__file__).with_name('read-stock-vendor.py')
        subprocess.run([sys.executable, str(reader), str(image)], check=True, timeout=90)
        install_firmware(image, firmware)
    print('Stock firmware is installed. The three duplicate names are symlinks.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error)) from None
