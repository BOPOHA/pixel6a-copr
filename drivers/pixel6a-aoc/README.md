# Google AOC and ALSA RPM

Build for exact kernel `7.3.0-pixel6a.33.fc45.aarch64`.

| Patch | Source or change |
| --- | --- |
| 72 | Google AOC `ac69293d11343b47f0b2b758b0df9f936360dbd4`. |
| 73 | Pixel 6 port `6128a6d38e88848ea4b3d9ce2ece221c9b46de50`. |
| 74 | Linux 7.3 APIs, authenticated firmware, removal completion, PCM controls, channel mapping, and Bluejay speaker routes. |

Native and signed kernel 33 tests pass authenticated firmware load, 69 services,
ALSA card registration, a 250 ms PCM transfer, and microphone capture.
Speaker tests use protection firmware and verified factory calibration.
Native PipeWire playback and microphone capture pass. Sound quality,
Bluetooth audio, and suspend remain untested. A second firmware load can
trigger the AOC watchdog. Use a cold RAM boot before a new load.

The package contains no firmware and no automatic hardware test node.
Keep ACPM restart disabled. Do not use unsigned firmware or bypass
speaker protection. Use the exact GSA development RPM for builds.

Sources:

- https://android.googlesource.com/kernel/google-modules/aoc/+/ac69293d11343b47f0b2b758b0df9f936360dbd4/
- https://github.com/Rocho-EL-Locho/linux-gs101/tree/6128a6d38e88848ea4b3d9ce2ece221c9b46de50/drivers/soc/google
