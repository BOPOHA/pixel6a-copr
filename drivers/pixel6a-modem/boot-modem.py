#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run one bounded S5123 CP boot and SIT response test."""
from pathlib import Path
import ctypes
import fcntl
import os
import select
import socket
import struct
import time

ROOT = Path('/run/pixel6a-modem')
MSS = 0xc000


def notify_ready():
    address = os.environ.get('NOTIFY_SOCKET')
    if address:
        if address.startswith('@'):
            address = '\0' + address[1:]
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as notify:
            notify.connect(address)
            notify.sendall(b'READY=1\nSTATUS=The CP is online. The SIT port is available.')


def ioctl(fd, number, data=None):
    if data is None:
        return fcntl.ioctl(fd, (ord('o') << 8) | number)
    size = len(data)
    return fcntl.ioctl(fd, (1 << 30) | (size << 16) | (ord('o') << 8) | number, data)


def write(fd, data):
    count = os.write(fd, data)
    if count != len(data):
        raise OSError('The CP transport returned a short write.')


def wait(fd, timeout):
    poll = select.poll()
    poll.register(fd, select.POLLIN | select.POLLERR | select.POLLHUP)
    events = poll.poll(int(timeout * 1000))
    if not events or not events[0][1] & select.POLLIN:
        raise TimeoutError('The CP response timed out.')


def ack(fd, value):
    wait(fd, 10)
    data = os.read(fd, 4)
    if len(data) != 4 or struct.unpack('<I', data)[0] != value:
        raise OSError('The CP download response does not match.')


def command(fd, request, response):
    write(fd, struct.pack('<I', request))
    ack(fd, response)


def download(fd, file, offset, total, stage, crc=0):
    command_bits = stage << 4
    command(fd, 0xa100 | command_bits, 0xc100 | command_bits)
    file.seek(offset)
    sent = 0
    while sent < total:
        data = file.read(min(total - sent, MSS))
        if not data:
            raise OSError('A CP download input is incomplete.')
        frame = struct.pack('<HHII', 0xa10b | command_bits, len(data) + 8, total, sent) + data
        write(fd, frame)
        ack(fd, 0xc10b | command_bits)
        sent += len(data)
    if crc:
        write(fd, struct.pack('<HHI', 0xa301 | command_bits, 0, crc))
        ack(fd, 0xc300 | command_bits)
    command(fd, 0xa10d | command_bits, 0xc10d | command_bits)
    print(f'CP download stage {stage} passed.', flush=True)


def query(fd, message, token):
    body = bytes(4) + (b'\xff' if message == 0x0901 else b'')
    write(fd, struct.pack('<BBHHH', 0, 0, message, 8 + len(body), token) + body)
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        wait(fd, deadline - time.monotonic())
        frame = os.read(fd, 65536)
        if len(frame) < 12:
            raise OSError('The SIT response header is too short.')
        kind, reserved, received, length, response_token = struct.unpack_from('<BBHHI', frame)
        if kind != 1 or received != message or response_token != token:
            continue
        if length != len(frame) or frame[10] != 0:
            raise OSError('The modem returned a failed SIT response.')
        print(f'SIT response 0x{message:04x} passed. Bytes={length}.', flush=True)
        return frame
    raise TimeoutError('The matching SIT response timed out.')


def boot():
    with (ROOT / 'modem.bin').open('rb') as modem:
        toc = modem.read(1024)
        table_size = struct.unpack_from('<I', toc, 20)[0]
        if not 32 <= table_size <= 1024 or table_size % 32:
            raise ValueError('Invalid modem image table.')
        entries = {}
        for index in range(table_size // 32):
            name, offset, address, size, crc, stage = struct.unpack_from('<12s5I', toc, index * 32)
            name = name.split(b'\0', 1)[0]
            if not name:
                break
            entries[name.decode('ascii')] = (offset, address, size, crc)
        offset, address, size, crc = entries['BOOT']
        if not 0 < size <= 128 * 1024:
            raise ValueError('Invalid CP boot transfer size.')
        modem.seek(offset)
        data = modem.read(size)
        if len(data) != size:
            raise ValueError('The CP boot transfer is incomplete.')
        buffer = ctypes.create_string_buffer(data)
        image = struct.pack('<QIIIII', ctypes.addressof(buffer), size, address, 0, 0, size)
        fd = os.open('/dev/umts_boot0', os.O_RDWR | os.O_NONBLOCK)
        handover = (ROOT / 'handover.bin').read_bytes()
        if len(handover) != 161:
            raise ValueError('Invalid CP handover input size.')
        fcntl.ioctl(fd, (ord('o') << 8) | 0x57, handover)
        ioctl(fd, 0x58)
        ioctl(fd, 0x19)
        print('CP power sequence passed.', flush=True)
        ioctl(fd, 0x40, image)
        print('CP SPI boot transfer passed.', flush=True)
        ioctl(fd, 0x22, struct.pack('<I', 0))
        print('CP bootloader and PCIe link passed.', flush=True)
        download(fd, modem, 0, table_size, 1)
        for stage, name in enumerate(('MAIN', 'VSS', 'APM'), 2):
            offset, address, size, crc = entries[name]
            download(fd, modem, offset, size, stage, crc if name == 'MAIN' else 0)
        for stage, name, file in ((5, 'NV_NORM', 'nv_normal.bin'),
                                  (6, 'NV_PROT', 'nv_protected.bin'),
                                  (7, 'REPLAY', 'replay_region.bin')):
            with (ROOT / file).open('rb') as source:
                size = entries[name][2]
                if source.seek(0, os.SEEK_END) != size:
                    raise ValueError('Invalid private CP download input size.')
                download(fd, source, 0, size, stage)
        command(fd, 0xa400, 0xc400)
        ioctl(fd, 0x23)
        print('CP normal boot passed.', flush=True)
    sit = os.open('/dev/umts_ipc0', os.O_RDWR | os.O_NONBLOCK)
    query(sit, 0x0901, 1)
    query(sit, 0x0200, 2)
    print('The modem passed real firmware and SIM-status communication.', flush=True)
    os.close(sit)
    (ROOT / 'boot-passed').touch(mode=0o600)
    notify_ready()
    # Keep the boot port open. The modem control tool can now own the IPC port.
    while True:
        time.sleep(1)


if __name__ == '__main__':
    boot()
