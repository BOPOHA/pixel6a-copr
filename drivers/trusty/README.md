# Google Trusty core transport RPM

Build `pixel6a-trusty` for Fedora 45 aarch64 with exact kernel 32
development files. This package prepares the first audio dependency.
It does not provide an ALSA sound card.

| Patch | Source and change |
| --- | --- |
| 64 | Google Trusty source at `2494a3e105ef21fd204c44598e1a960f73400b90`. |
| 65 | Linux 7.3 header, platform callback, and CPU affinity changes. |
| 66 | Manual Bluejay firmware version and transport API test. |

The native core and probe build passed in 10.537 seconds. Source and
objects use 1.4 MB on the phone. Builds use four Clang jobs, a 256 MB
ccache limit, and a private copy of exact development files.

The pinned Pixel 6 Trusty source has the same CPU affinity change and
platform callback change. Fedora checks the affinity return value.
CPU hotplug remains untested. Keep firmware protocols unchanged.

Sources:

- https://android.googlesource.com/kernel/google-modules/trusty/+/2494a3e105ef21fd204c44598e1a960f73400b90/
- https://github.com/Rocho-EL-Locho/linux-gs101/blob/6128a6d38e88848ea4b3d9ce2ece221c9b46de50/drivers/trusty/trusty.c

## Build and distribution

Use the complete independent repository checkout. COPR builds the SRPM.
Its additional project repository supplies the exact development RPM.

```sh
copr-cli buildscm vorona/pixel6a-copr \
    --clone-url https://github.com/BOPOHA/pixel6a-copr.git \
    --commit YOUR_COMMIT --subdir drivers/trusty \
    --spec pixel6a-trusty.spec --method make_srpm \
    --nowait -r fedora-45-aarch64
make native-trusty-source source_archive=out/native-trusty-source.tar.xz
```

The source export applies the actual RPM patches without fuzz. It exports
selected source and a checksum manifest. It is not an SRPM. Pass the
archive to `pixel6a-image` for a native test build.

## Hardware test limits

The manual probe requires `enable=1` and the Bluejay machine. It checks
the real firmware version and selects a supported API. The version string
is bounded. It sends no firmware load, reset, test-service, or debug
command. Use USB SSH and a three-minute recovery timer.
The native manual fast-call test passed. Firmware returned a valid
version string and API 5. USB SSH, Wi-Fi, and Phosh stayed active.

The core needs a correct live Trusty Device Tree node for full transport.
Virtio, IPC, GSA authenticated load, AOC service transport, ALSA, and
calibrated amplifiers remain. A successful fast call does not prove audio.
