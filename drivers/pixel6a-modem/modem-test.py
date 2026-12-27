#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check modem input limits and protocol frames without hardware."""
from pathlib import Path
import contextlib
import importlib.util
import io
import struct
import socket
import tempfile
import unittest
from unittest.mock import patch


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(file))
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


boot = module('modem_boot', 'boot-modem.py')
inputs = module('modem_inputs', 'prepare-modem-inputs.py')


class ModemTests(unittest.TestCase):
    def test_service_ready_socket(self):
        with tempfile.TemporaryDirectory() as temporary:
            address = str(Path(temporary) / 'notify')
            with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as server:
                server.bind(address)
                server.settimeout(1)
                with patch.dict(boot.os.environ, {'NOTIFY_SOCKET': address}):
                    boot.notify_ready()
                self.assertTrue(server.recv(1024).startswith(b'READY=1\n'))
        with patch.dict(boot.os.environ, {}, clear=True):
            boot.notify_ready()

    def test_download_frames_and_crc(self):
        data = bytes((n % 251 for n in range(boot.MSS + 7)))
        writes, acks = [], []
        with patch.object(boot, 'write', side_effect=lambda fd, data: writes.append(data)), \
                patch.object(boot, 'ack', side_effect=lambda fd, value: acks.append(value)), \
                contextlib.redirect_stdout(io.StringIO()):
            boot.download(1, io.BytesIO(data), 0, len(data), 2, 0x12345678)
        self.assertEqual(writes[0], bytes.fromhex('20 a1 00 00'))
        self.assertEqual(writes[1][:12], struct.pack('<HHII', 0xa12b, boot.MSS + 8, len(data), 0))
        self.assertEqual(writes[1][12:], data[:boot.MSS])
        self.assertEqual(writes[2][:12], struct.pack('<HHII', 0xa12b, 15, len(data), boot.MSS))
        self.assertEqual(writes[2][12:], data[boot.MSS:])
        self.assertEqual(writes[3], bytes.fromhex('21 a3 00 00 78 56 34 12'))
        self.assertEqual(writes[4], bytes.fromhex('2d a1 00 00'))
        self.assertEqual(acks, [0xc120, 0xc12b, 0xc12b, 0xc320, 0xc12d])

    def test_incomplete_download(self):
        with patch.object(boot, 'write'), patch.object(boot, 'ack'):
            with self.assertRaisesRegex(OSError, 'incomplete'):
                boot.download(1, io.BytesIO(b'a'), 0, 2, 2)

    def test_real_reply_frame_format(self):
        for message, query in ((0x0901, '00 00 01 09 0d 00 01 00 00 00 00 00 ff'),
                               (0x0200, '00 00 00 02 0c 00 01 00 00 00 00 00')):
            writes = []
            frames = [struct.pack('<BBHHIBB', 3, 0, 0x9999, 12, 0, 0, 0),
                      struct.pack('<BBHHIBB', 1, 0, message, 12, 1, 0, 0)]
            with patch.object(boot, 'write', side_effect=lambda fd, data: writes.append(data)), \
                    patch.object(boot, 'wait'), patch.object(boot.os, 'read', side_effect=frames), \
                    contextlib.redirect_stdout(io.StringIO()):
                result = boot.query(1, message, 1)
            self.assertEqual(writes, [bytes.fromhex(query)])
            self.assertEqual(result, frames[1])

    def test_invalid_replies(self):
        for data in (b'\0', struct.pack('<BBHHIBB', 1, 0, 0x0901, 99, 1, 0, 0),
                     struct.pack('<BBHHIBB', 1, 0, 0x0901, 12, 1, 1, 0)):
            with patch.object(boot, 'write'), patch.object(boot, 'wait'), \
                    patch.object(boot.os, 'read', return_value=data):
                with self.assertRaises(OSError):
                    boot.query(1, 0x0901, 1)
        with patch.object(boot, 'wait'), patch.object(boot.os, 'read', return_value=bytes(4)):
            with self.assertRaises(OSError):
                boot.ack(1, 0xc120)

    def test_ioctl_sizes(self):
        with patch.object(boot.fcntl, 'ioctl', return_value=0) as call:
            boot.ioctl(1, 0x40, bytes(28))
            self.assertEqual(call.call_args.args[1], 0x401c6f40)
            boot.ioctl(1, 0x22, bytes(4))
            self.assertEqual(call.call_args.args[1], 0x40046f22)
            boot.ioctl(1, 0x58)
            self.assertEqual(call.call_args.args[1], 0x6f58)

    def test_invalid_fdt(self):
        for data in (b'', bytes(40), struct.pack('>10I', 0xd00dfeed, 40, 40, 40, 0, 17, 16, 0, 8, 4)):
            with self.assertRaises(ValueError):
                inputs.boot_properties(data)

    def test_private_handover_bounds(self):
        fields = ('platform', 'major', 'minor', 'modem_sku', 'modem_hw',
                  'rf_sub', 'rfid', 'product', 'stage', 'variant')
        properties = {'/chosen/plat/' + name: struct.pack('>I', n + 1)
                      for n, name in enumerate(fields)}
        # Use synthetic identities. Do not copy device values into this test.
        properties['/chosen/config/imei1'] = b'0' * 15 + b'\0'
        properties['/chosen/config/imei2'] = b'1' * 15 + b'\0'
        data = inputs.prepare_handover(properties, b'a' * 64)
        self.assertEqual(len(data), 161)
        self.assertEqual(data[:8], bytes.fromhex('01 00 00 00 01 00 00 00'))
        self.assertEqual(data[8:12], bytes(4))
        self.assertEqual(data[60:64], bytes(4))
        self.assertEqual(data[79], 0)
        self.assertEqual(data[95], 0)
        self.assertEqual(data[160], 0)
        for name in ('/chosen/plat/platform', '/chosen/config/imei1'):
            invalid = properties.copy()
            invalid[name] = b'a'
            with self.assertRaises(ValueError):
                inputs.prepare_handover(invalid, b'a' * 64)
        with self.assertRaises(ValueError):
            inputs.prepare_handover(properties, b'a' * 63)


if __name__ == '__main__':
    unittest.main()
