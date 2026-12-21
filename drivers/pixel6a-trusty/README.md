# Google Trusty transport RPM

Build `pixel6a-trusty` for exact kernel
`7.3.0-pixel6a.33.fc45.aarch64`. This package prepares an audio dependency.
It does not provide an ALSA card.

| Patch | Source or change |
| --- | --- |
| 64 | Google Trusty at `2494a3e105ef21fd204c44598e1a960f73400b90`. |
| 65 | Linux 7.3 headers, platform callbacks, and CPU affinity. |
| 66 | Manual bounded Bluejay firmware version and API test. |
| 68 | Temporary Bluejay node with a Linux Device Tree changeset. |
| 69 | Linux 7.3 Virtio and IPC APIs, module aliases, and optional Virtio node. |

Sources:

- https://android.googlesource.com/kernel/google-modules/trusty/+/2494a3e105ef21fd204c44598e1a960f73400b90/
- https://github.com/Rocho-EL-Locho/linux-gs101/blob/6128a6d38e88848ea4b3d9ce2ece221c9b46de50/drivers/trusty/trusty.c

The Pixel 6 port uses the same platform callback and CPU affinity changes.
Fedora also checks the affinity return value. CPU hotplug remains untested.
Keep the Trusty and FF-A firmware protocols unchanged.

Release 3 adds Virtio, IPC, and exact headers and symbols for GSA.
Set `virtio=1` only during a timed kernel 33 RAM test.

## Current result

Public COPR `11567975` and native compilation pass. The native build
took 10.537 seconds with four Clang jobs and ccache. Source and objects
used 1.4 MB. The firmware fast-call test returned a valid version and
API 5. USB SSH, Wi-Fi, and Phosh stayed active. Unbound module removal
passed. Signed release 1 installation, API 5, and removal pass.

The probe needs `enable=1` and the Bluejay machine. It bounds the version
string and sends no firmware load, reset, test-service, or debug command.
Use USB SSH and timed recovery. The temporary Device Tree node passes
two core bind and removal cycles and two IRQ bind and removal cycles.
Firmware IRQ 13 is registered. Its count is zero, so IRQ delivery remains
untested. Eight shared-page registration and reclaim tests pass across
two node cycles. Virtio, IPC, GSA, AOC, and playback remain pending.

The node module needs `enable=1`. Set `memory=1` to test four shared pages. Set `irq=0` for a core-only test.
The default `irq=1` adds the stock SGI range and the live GIC templates.
It does not load firmware or create a permanent Device Tree node.

## Build

```sh
make build package=pixel6a-trusty jobs=4
make native-trusty-source source_archive=out/native-trusty-source.tar.xz
```

Public COPR uses `--subdir drivers/pixel6a-trusty` and
`--spec pixel6a-trusty.spec`. See [release commands](../../README.md).

## License

The spec is `MIT`. Linux kernel code patches use `GPL-2.0-only`.
Preserve every imported license and copyright header. Newly authored
Device Tree files may use `GPL-2.0-only OR MIT`. Existing imported
GPL-only Device Tree files remain GPL-only. Firmware is a private input
and is excluded from this repository's open-source license.
