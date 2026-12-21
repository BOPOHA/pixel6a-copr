# pixel6a-aoc for kernel 35

Build the tested kernel 33 source for exact kernel
`7.3.0-pixel6a.35.fc45.aarch64`. Keep the kernel 33 package installed.
The module and development paths use the exact kernel release.

The patches are unchanged copies from `pixel6a-aoc`. Keep imported license
headers. Use public COPR SCM builds and strict RPM signature checks.
Signed 69-service startup, ALSA, microphone, desktop PipeWire,
WirePlumber, and Pulse client playback pass.
The combined cold RAM kernel 35 audio and CPU cooling tests pass.
Audible quality, Bluetooth audio, and suspend remain pending.

Use native builds, RAM boot, and timed recovery. Keep Wi-Fi release 6.
Keep authenticated firmware and factory calibration checks. Block direct
ALSA volume restore. Use PCM volume 1 and mute output after tests.
Do not flash phone partitions.

See [source and patch records](../pixel6a-aoc/README.md).
