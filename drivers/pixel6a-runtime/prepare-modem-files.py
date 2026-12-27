#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Prepare private modem files from read-only stock inputs."""
import hashlib
import os
import re
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

ROOT = Path("/run/pixel6a-modem")
BASE = Path("/var/lib/pixel6a/modem")
NAMES = ("carrierconfig", "uecapconfig", "confpack")


def private_dir(path):
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink() or not path.is_dir():
        raise ValueError("The private modem directory is invalid.")
    path.chmod(0o700)


def validate_tree(path):
    files = list(path.rglob("*"))
    if len(files) > 20000:
        raise ValueError("The stock modem file count is too large.")
    total = 0
    for file in files:
        info = file.lstat()
        if stat.S_ISDIR(info.st_mode):
            file.chmod(0o700)
        elif stat.S_ISREG(info.st_mode):
            total += info.st_size
            file.chmod(0o600)
        else:
            raise ValueError("The stock modem files contain an unsupported entry.")
    if total > 256 * 1024 * 1024:
        raise ValueError("The stock modem files are too large.")


def debugfs(image, command):
    # No write option is used. Read only the extracted vendor image.
    return subprocess.run(["debugfs", "-R", command, str(image)], check=True,
                          capture_output=True, text=True, timeout=90).stdout


def prepare_stock():
    stock = BASE / "stock"
    stamp = stock / ".ready"
    with (ROOT / "modem.bin").open("rb") as source:
        version = hashlib.file_digest(source, "sha256").hexdigest() + "\n"
    if stamp.is_file() and stamp.read_text() == version:
        if not (stock / "carrierconfig/cfg.db").is_file():
            raise ValueError("The cached carrier database is absent.")
        return stock
    with tempfile.TemporaryDirectory(prefix=".stock-", dir=BASE) as temporary:
        stage = Path(temporary)
        image = stage / "vendor.img"
        subprocess.run(["/usr/libexec/pixel6a/read-stock-vendor.py", str(image)],
                       check=True, timeout=90)
        for name in NAMES:
            info = debugfs(image, "stat /firmware/" + name)
            if not re.search(r"\bType:\s+directory\b", info):
                if name == "carrierconfig":
                    raise ValueError("The stock carrier files are absent.")
                continue
            debugfs(image, f"rdump /firmware/{name} {stage}")
        image.unlink()
        if not (stage / "carrierconfig/cfg.db").is_file():
            raise ValueError("The extracted carrier database is absent.")
        private_dir(stage / "uecapconfig")
        validate_tree(stage)
        (stage / ".ready").write_text(version)
        if stock.is_symlink():
            raise ValueError("The stock modem cache must not be a symlink.")
        if stock.exists():
            shutil.rmtree(stock)
        stage.replace(stock)
    return stock


def prepare_state():
    efs = BASE / "state/efs"
    private_dir(efs)
    for name in ("nv_normal.bin", "nv_protected.bin"):
        saved = efs / name
        if not saved.exists():
            with tempfile.NamedTemporaryFile(dir=efs, delete=False) as temporary:
                pending = Path(temporary.name)
                with (ROOT / name).open("rb") as source:
                    shutil.copyfileobj(source, temporary)
            pending.replace(saved)
        if saved.is_symlink() or not saved.is_file() or saved.stat().st_size != 524288:
            raise ValueError("The private modem NV state has an invalid size or type.")
        saved.chmod(0o600)
        # Use saved private NV changes for the next firmware boot.
        shutil.copyfile(saved, ROOT / name)
        (ROOT / name).chmod(0o600)


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or not Path("/.pixel6a-fedora-root").is_file():
        raise ValueError("Use the Pixel 6a modem startup service.")
    private_dir(BASE)
    stock = prepare_stock()
    prepare_state()
    firmware = Path("/vendor/firmware")
    private_dir(firmware)
    for name in NAMES:
        source = stock / name
        if not source.is_dir():
            continue
        target = firmware / name
        if target.is_symlink():
            old = target.readlink()
            if old not in (source, ROOT / "stock" / name):
                raise ValueError("A modem file link points to another directory.")
            target.unlink()
        elif target.exists():
            raise ValueError("A modem file directory is already in use.")
        target.symlink_to(source, target_is_directory=True)
    print("Private modem files are ready. Stock partitions stay read-only.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error)) from None
