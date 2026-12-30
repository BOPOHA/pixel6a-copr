#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check stopped and truncated streams with the signed native decoder."""
from pathlib import Path
import sys
import time
import gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst
Gst.init(None)
if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 test-recovery.py STREAM_DIRECTORY')
base = Path(sys.argv[1]).resolve()

def decode(codec, path, stop=False, damaged=False):
    parser = '' if codec == 'vp8' else codec + 'parse ! '
    pipeline = Gst.parse_launch(f'filesrc location="{path}" ! matroskademux ! {parser}v4l2{codec}dec ! fakesink name=output signal-handoffs=true sync={str(stop).lower()}')
    state = {'frames': 0, 'last': -1, 'fault': None}
    def frame(sink, buffer, pad):
        if not buffer.get_size() or buffer.pts == Gst.CLOCK_TIME_NONE or buffer.pts < state['last']:
            state['fault'] = 'The decoded data or timestamps are invalid.'
        state['last'] = buffer.pts
        state['frames'] += 1
    pipeline.get_by_name('output').connect('handoff', frame)
    start = time.monotonic()
    result = 'stopped'
    pipeline.set_state(Gst.State.PLAYING)
    try:
        while True:
            message = pipeline.get_bus().timed_pop_filtered(100 * Gst.MSECOND, Gst.MessageType.ERROR | Gst.MessageType.EOS)
            if state['fault']:
                raise RuntimeError(state['fault'])
            if stop and state['frames'] >= 10:
                break
            if message:
                result = 'error' if message.type == Gst.MessageType.ERROR else 'EOS'
                if result == 'error' and not damaged:
                    error, debug = message.parse_error()
                    raise RuntimeError(str(error))
                break
            assert time.monotonic() - start < 20, 'The decoder did not finish.'
    finally:
        pipeline.set_state(Gst.State.NULL)
        assert pipeline.get_state(5 * Gst.SECOND)[0] != Gst.StateChangeReturn.ASYNC, 'The decoder did not stop.'
    assert not state['fault'], state['fault']
    if not stop and not damaged:
        assert state['frames'] == 300, state
    if damaged:
        assert 0 < state['frames'] < 300, state
    print(f'{codec}: {result}, {state["frames"]} frames, cleanup passed.', flush=True)

for codec, file_codec in (('h264','h264'), ('h265','hevc'), ('vp8','vp8'), ('vp9','vp9')):
    source = base / (file_codec + '-1080p.mkv')
    broken = base / (file_codec + '-truncated.mkv')
    try:
        data = source.read_bytes()
        broken.write_bytes(data[:len(data)//2])
        decode(codec, source, stop=True)
        decode(codec, broken, damaged=True)
        decode(codec, source)
    finally:
        broken.unlink(missing_ok=True)
print('All four codecs pass stopped and truncated stream cleanup and full-stream recovery.', flush=True)
