#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Keep the native modem audio handles open while the Voice Call profile is selected."""
import ctypes
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time

from audio_config import EARPIECE_GAIN, read_controls

STATE = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "pixel6a/call-volume"


def load_volume():
    if not STATE.exists():
        return 35
    value = int(STATE.read_text().strip())
    if not 0 <= value <= 100:
        raise ValueError("The saved call volume is outside its valid range.")
    return value


def save_volume(value):
    STATE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    temporary = STATE.with_suffix(".tmp")
    temporary.write_text(str(value) + "\n")
    temporary.chmod(0o600)
    temporary.replace(STATE)


def command(*args):
    return subprocess.check_output(args, text=True, timeout=5).strip()


def volume(text):
    match = re.fullmatch(r"Volume: ([0-9]+\.[0-9]+)( \[MUTED\])?", text)
    if match is None:
        raise ValueError("The desktop audio volume is invalid.")
    return min(100, round(float(match[1]) * 100)), bool(match[2])


def check_card(text):
    lines = text.splitlines()
    for device, endpoint in (("00-04:", "EP5 call playback"),
                             ("00-05:", "EP4 call capture")):
        if not any(line.startswith(device) and endpoint in line for line in lines):
            raise RuntimeError("The native modem audio endpoints are missing.")


def call_nodes(text):
    nodes = {}
    for item in json.loads(text):
        props = item.get("info", {}).get("props", {})
        name = props.get("node.name", "")
        kind = props.get("media.class")
        if kind in ("Audio/Sink", "Audio/Source") and name.startswith(
                ("alsa_output.platform-pixel6a-aoc-card.Voice_Call__",
                 "alsa_input.platform-pixel6a-aoc-card.Voice_Call__")):
            if kind in nodes:
                raise RuntimeError("The call audio nodes are not unique.")
            nodes[kind] = str(item["id"])
    if nodes.keys() != {"Audio/Sink", "Audio/Source"}:
        raise RuntimeError("The call audio nodes are not ready.")
    return nodes["Audio/Sink"], nodes["Audio/Source"]


class PCM:
    def __init__(self, library, device, direction):
        self.library = library
        self.handle = ctypes.c_void_p()
        self.check(library.snd_pcm_open(ctypes.byref(self.handle), device, direction, 0))
        try:
            # S16_LE, interleaved access, two channels, 48 kHz, and 40 ms.
            self.check(library.snd_pcm_set_params(self.handle, 2, 3, 2, 48000, 0, 40000))
            self.check(library.snd_pcm_prepare(self.handle))
        except BaseException:
            self.close()
            raise

    def check(self, result):
        if result < 0:
            raise RuntimeError("The native modem audio PCM failed: " +
                               self.library.snd_strerror(result).decode())

    def close(self):
        if self.handle:
            self.library.snd_pcm_close(self.handle)
            self.handle = ctypes.c_void_p()


def library():
    alsa = ctypes.CDLL("libasound.so.2")
    alsa.snd_pcm_open.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_char_p,
                                ctypes.c_int, ctypes.c_int]
    alsa.snd_pcm_set_params.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                      ctypes.c_uint, ctypes.c_uint, ctypes.c_int,
                                      ctypes.c_uint]
    alsa.snd_pcm_prepare.argtypes = [ctypes.c_void_p]
    alsa.snd_pcm_close.argtypes = [ctypes.c_void_p]
    alsa.snd_strerror.argtypes = [ctypes.c_int]
    alsa.snd_strerror.restype = ctypes.c_char_p
    return alsa


def main():
    if Path("/run/pixel6a-speaker-calibration-ready").read_text().strip() != "verified":
        raise RuntimeError("Verified speaker calibration is required.")
    check_card(Path("/proc/asound/pcm").read_text())
    running = True

    def stop(_signal, _frame):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    handles = []
    previous = None
    previous_speaker = None
    controls = read_controls()
    try:
        for attempt in range(30):
            try:
                sink, source = call_nodes(command("pw-dump"))
                break
            except RuntimeError:
                if attempt == 29:
                    raise
                time.sleep(0.2)
        command("wpctl", "set-volume", sink, str(load_volume() / 100))
        command("wpctl", "set-mute", sink, "0")
        alsa = library()
        handles.append(PCM(alsa, b"hw:Pixel6aAOC,4", 0))
        handles.append(PCM(alsa, b"hw:Pixel6aAOC,5", 1))
        print("The native modem audio handles are prepared.", flush=True)
        while running:
            speaker = command("busctl", "--user", "get-property",
                              "org.mobian_project.CallAudio", "/org/mobian_project/CallAudio",
                              "org.mobian_project.CallAudio", "SpeakerState") == "u 1"
            if speaker != previous_speaker:
                gain = controls["amp_gain"] if speaker else EARPIECE_GAIN
                for name, value in (("Main AMP Enable Switch", 0),
                                    ("R Main AMP Enable Switch", 0),
                                    ("AMP PCM Gain", gain),
                                    ("R AMP PCM Gain", gain),
                                    ("Main AMP Enable Switch", 1),
                                    ("R Main AMP Enable Switch", int(speaker))):
                    command("amixer", "-q", "-c0", "cset", "name=" + name, str(value))
                previous_speaker = speaker
            output = volume(command("wpctl", "get-volume", sink))
            microphone = volume(command("wpctl", "get-volume", source))
            state = output + (microphone[1],)
            if state != previous:
                for name, value in (("Voice Call Rx Volume", output[0]),
                                    ("Incall Sink Mute", int(output[1])),
                                    ("Voice Call Mic Mute", int(microphone[1]))):
                    command("amixer", "-q", "-c0", "cset", "name=" + name, str(value))
                if previous is None or previous[0] != output[0]:
                    save_volume(output[0])
                previous = state
            time.sleep(0.5)
    except subprocess.SubprocessError:
        if running:
            raise
    finally:
        for handle in reversed(handles):
            handle.close()
        print("The native modem audio handles are closed.", flush=True)


if __name__ == "__main__":
    main()
