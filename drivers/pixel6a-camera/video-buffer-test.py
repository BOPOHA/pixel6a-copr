#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check native V4L2 buffers and restore the video queue."""
import ctypes as C
import fcntl
import mmap
import os
import select
import struct
import time

class Timeval(C.Structure):
    _fields_ = [('sec', C.c_long), ('usec', C.c_long)]
class Timecode(C.Structure):
    _fields_ = [('type', C.c_uint32), ('flags', C.c_uint32), ('parts', C.c_uint8 * 8)]
class Memory(C.Union):
    _fields_ = [('offset', C.c_uint32), ('userptr', C.c_ulong), ('planes', C.c_void_p), ('fd', C.c_int32)]
class Buffer(C.Structure):
    _fields_ = [('index', C.c_uint32), ('type', C.c_uint32), ('bytesused', C.c_uint32), ('flags', C.c_uint32), ('field', C.c_uint32), ('timestamp', Timeval), ('timecode', Timecode), ('sequence', C.c_uint32), ('memory', C.c_uint32), ('m', Memory), ('length', C.c_uint32), ('reserved2', C.c_uint32), ('request_fd', C.c_int32)]
class Request(C.Structure):
    _fields_ = [('count', C.c_uint32), ('type', C.c_uint32), ('memory', C.c_uint32), ('capabilities', C.c_uint32), ('flags', C.c_uint8), ('reserved', C.c_uint8 * 3)]
class Format(C.Structure):
    _fields_ = [('type', C.c_uint32), ('padding', C.c_uint32), ('data', C.c_uint8 * 200)]
def rw(number, value):
    return (3 << 30) | (C.sizeof(value) << 16) | (ord('V') << 8) | number

def capture(path, sensor, shape, check_frame, count=20):
    _, width, height, pitch = shape
    assert C.sizeof(Buffer) == 88 and C.sizeof(Format) == 208 and C.sizeof(Request) == 20
    fd = os.open(path, os.O_RDWR | os.O_NONBLOCK)
    maps = []
    streaming = False
    request = Request(count=4, type=1, memory=1)
    sequences = []
    timestamps = []
    try:
        fmt = Format(type=1)
        fcntl.ioctl(fd, rw(4, fmt), fmt)
        fields = struct.unpack_from('12I', bytes(fmt.data))
        expected_fourcc = int.from_bytes(b'pBAA' if sensor == 'imx363' else b'pRAA', 'little')
        assert fields[:3] == (width, height, expected_fourcc) and fields[4:6] == (pitch, pitch * height), fields
        fcntl.ioctl(fd, rw(8, request), request)
        assert 2 <= request.count <= 8
        for index in range(request.count):
            buf = Buffer(index=index, type=1, memory=1)
            fcntl.ioctl(fd, rw(9, buf), buf)
            assert buf.length > pitch * height
            area = mmap.mmap(fd, buf.length, flags=mmap.MAP_SHARED, prot=mmap.PROT_READ | mmap.PROT_WRITE, offset=buf.m.offset)
            area[pitch * height:] = b'\xa5' * (buf.length - pitch * height)
            maps.append(area)
            fcntl.ioctl(fd, rw(15, buf), buf)
        kind = C.c_int(1)
        fcntl.ioctl(fd, (1 << 30) | (4 << 16) | (ord('V') << 8) | 18, kind)
        streaming = True
        for number in range(count):
            assert select.select([fd], [], [], 3)[0], 'The video buffer timed out.'
            buf = Buffer(type=1, memory=1)
            fcntl.ioctl(fd, rw(17, buf), buf)
            assert buf.index < len(maps) and buf.bytesused == pitch * height
            assert not (buf.flags & 0x40), 'The video buffer has an error flag.'
            assert not sequences or buf.sequence > sequences[-1]
            stamp = buf.timestamp.sec * 1000000 + buf.timestamp.usec
            assert not timestamps or stamp > timestamps[-1]
            sequences.append(buf.sequence)
            timestamps.append(stamp)
            area = maps[buf.index]
            assert area[pitch * height:] == b'\xa5' * (len(area) - pitch * height), 'The video guard area changed.'
            check_frame(area[:pitch * height], sensor)
            fcntl.ioctl(fd, rw(15, buf), buf)
        print(f'{sensor.upper()}: {count} native V4L2 buffers pass. Sequence, timestamp, size, and guard checks pass.', flush=True)
    finally:
        if streaming:
            kind = C.c_int(1)
            fcntl.ioctl(fd, (1 << 30) | (4 << 16) | (ord('V') << 8) | 19, kind)
        for area in maps:
            area.close()
        request.count = 0
        fcntl.ioctl(fd, rw(8, request), request)
        os.close(fd)
