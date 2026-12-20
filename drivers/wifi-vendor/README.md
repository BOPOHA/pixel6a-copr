# Google BCM4389 vendor driver RPM

Build `pixel6a-wifi-vendor` for Fedora 45 aarch64. Use the exact signed
`kernel-pixel6a-devel` package for `7.3.0-pixel6a.31.fc45.aarch64`.
Build two external modules. Do not rebuild the full kernel.

| Patch | Source and change |
| --- | --- |
| 55 | Exact Google BCM4389 source at `3c27c64da28d46fdf0298e0956381cf6fac5d83d`. |
| 56 | Rocho GS101 port at `c5d9fc4948690e13de595bf0cd7a68bcef6ad445`. |
| 57 | GS101 PCIe control from kernel revision `6128a6d38e88848ea4b3d9ce2ece221c9b46de50`. |
| 58 | Fedora kernel API, GPIO, PCIe resource, interrupt, and time conversion changes. |

The Google import and the community import have the same Git tree.
Keep the complete vendor firmware message protocol. See the
[source review](../../docs/vendor-wifi-review.md).

The PCIe module owns the WLAN enable GPIO. It keeps chip power separate
from link power. The first candidate supports channel 1 only. It uses
the existing kernel 31 Device Tree. It disables automatic module loading,
out-of-band wake, PCIe runtime idle, and L1 substates for initial tests.
Firmware and calibration are private device inputs. This RPM does not
contain them.

## Build and distribution

Use the full repository checkout. COPR builds the source RPM itself.
The project chroot has the public project repository as an additional
repository. This supplies the exact kernel development RPM.

```sh
copr-cli buildscm vorona/pixel6a-copr \
    --clone-url https://github.com/BOPOHA/pixel6a-copr.git \
    --commit COMMIT --subdir drivers/wifi-vendor \
    --spec pixel6a-wifi-vendor.spec --method make_srpm \
    --nowait -r fedora-45-aarch64
```

For native development, run `make native-vendor-source` at the repository
root. The exporter applies all four RPM Patch sources without fuzz.
It exports only the required source files, private PCI headers, checksums,
expanded spec, and source revision. It does not build an SRPM. Pass the
archive to an independent device test tool through USB SSH.

COPR produces signed release RPMs. Install driver updates with DNF after
signature checks. The modules install under `updates/pixel6a-wifi-vendor`.
Keep the existing `pixel6a-wifi` package as a comparison. Load only one
PCIe provider and one BCM4389 driver at a time. Test with USB SSH and a
recovery timer. A driver update does not require a full image write.

## Current result

Both modules compiled on Fedora with kernel 31 development files.
Module version and dependency checks passed. The Wi-Fi build took
83.295 seconds. The source tree and objects used 43 MB on the phone.
The corrected build adds the shared interrupt mapping. Both modules
built again. The Wi-Fi rebuild took 9.459 seconds with ccache. Public
COPR and hardware tests remain pending.

A compile result does not prove Wi-Fi traffic. Require scan, association,
DHCP, Wi-Fi default routing, repeated direct IP and Google HTTPS requests,
a 100 MB transfer with checksum, reconnect, and unload tests. Test wake,
fault recovery, and suspend after these checks pass.

The first native PCIe test hit a kernel fault at an added HSI2 syscon
clock access. USB SSH stayed available. Release 2 removes this invalid
access. Do not load release 1. Hardware checks remain pending. The fault
log stays private in the independent image test repository.

Public COPR release 2 build `11567850`, signature checks, offline native
DNF installation, exact module checks, and signed PCIe enumeration
passed. The Wi-Fi module auto-loaded with default firmware paths. The
explicit reload returned interface information, then USB SSH stopped
answering. The user found the phone powered off and started Fedora again.
No vendor scan, association, or Internet test has passed. Release 3
removes the automatic PCI module alias for a clean first firmware test.
