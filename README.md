# Fedora kernel and drivers for Pixel 6a

Build Fedora 45 aarch64 RPMs for Google Pixel 6a, Bluejay, GS101.
Public COPR SCM builds create the source RPM and signed binary RPMs.
Do not build an SRPM on the development host.
The image builder installs signed RPMs. It needs no local firmware.

## Stable packages

The kernel and external drivers use version `7.3.0`.
Their RPM release starts at `1` and increases for each package update.
The kernel ABI is `7.3.0-pixel6a.fc45.aarch64`.
Boot support, runtime, and runtime modules use `1.0-1.fc45`.
Mesa, GTK, and GStreamer keep their upstream versions.
Package names identify the device and function. They have no kernel
generation suffix. Compatibility metadata replaces the old RPM names.

The source and hardware settings of the stable kernel remain the same.
Earlier device tests passed boot, Phosh, touch, brightness, battery,
Wi-Fi, Bluetooth mouse input, protected audio, and video decoding.
These results apply to the earlier builds. Test the new signed RPMs
on the phone before release. The phone is currently on stock Android.

## Manual driver preparation

On 26 December 2026, five initial driver stages were prepared offline.
These packages have no startup services. The image builder does not
install them. No new driver was tested on the phone. Build signed test
RPMs from COPR before device tests. Add startup only after those tests.

| Package | Initial test | Remaining function |
| --- | --- | --- |
| [pixel6a-camera](drivers/pixel6a-camera/README.md) | Camera clocks and stock PMIC sequence. | Sensor clock, supplies, CSI, ISP, and capture. |
| [pixel6a-rtc](drivers/pixel6a-rtc/README.md) | RTC snapshots and a separate read latch test. | RTC class, time setting, alarms, and backup power. |
| [pixel6a-vibration](drivers/pixel6a-vibration/README.md) | CS40L26A identification and a separate reset test. | Firmware, protected actuator control, and force feedback. |
| [pixel6a-gnss](drivers/pixel6a-gnss/README.md) | Dedicated SPI5 node, GPIOs, handshake, and one SSI frame. | GNSS class, firmware, userspace, and satellite fix. |
| [pixel6a-modem](drivers/pixel6a-modem/README.md) | Existing PCIe state and a checked SIT frame codec. | Modem controller node, authenticated boot, mailbox, DMA, and WWAN. |

Bluejay uses CS40L26A. Its Device Tree deletes the common CS40L25A node.
Do not select CS40L25A or CS40L50 from the common audio file.
The stable kernel has RTC, GNSS, WWAN, and memoryless force feedback
support disabled. The test stages keep the exact stable kernel ABI.
Their later native interfaces require a new kernel build and qualification.
The current DTB also has no modem PCIe controller node. A missing endpoint
is a dependency result, not a modem function pass.

All seven test modules compile and link for aarch64 with the exact
previous kernel development files. The GNSS overlay applies to the builder's
previous kernel DTB. SIT codec vectors, truncated frames, maximum sizes, and
buffer limits pass with AddressSanitizer and UndefinedBehaviorSanitizer.
No proprietary blob, calibration data, or SSH key is included.

## Source layout

Each package has `drivers/PACKAGE/PACKAGE.spec` and adjacent sources.
See [package naming rules](AGENTS.md) and [module builds](docs/module-builds.md).
Import downstream code through documented RPM patches. Preserve source
pins and license headers. Keep exact kernel ABI requirements.
The private Mesa libraries use a separate prefix. Fedora Mesa stays installed.

[pixel6a-boot-support](drivers/pixel6a-boot-support/README.md) supplies
initramfs USB networking, SSH, and root checks.
[pixel6a-runtime](drivers/pixel6a-runtime/README.md) supplies protected
hardware startup and retained stock firmware extraction.
The runtime owns NFC startup. The NFC driver RPM contains the module only.

## Public builds

Push the source commit before a COPR build. Sync the package entries
with the current `drivers/` layout:

```sh
make copr-sync
make copr-build package=kernel-pixel6a
make copr-build package=pixel6a-trusty
make copr-build package=pixel6a-wifi-vendor
make copr-build-all
```

`copr-build` returns a build ID. COPR creates the source RPM from Git.
`copr-build-all` submits all packages in dependency batches.
It builds the kernel before external modules, Trusty before GSA, and
GSA before AOC. Independent packages build in the same batch.
It waits for all builds and reports failures.
The default project is `vorona/pixel6a-copr`. The default ref is `main`.
Set `copr_project`, `copr_ref`, or `copr_chroot` for another target.
Use a commit ID in `copr_ref` for a fixed source revision.

The public repository supplies the exact kernel development RPM:
`https://download.copr.fedorainfracloud.org/results/vorona/pixel6a-copr/fedora-45-aarch64/`.
A standard Fedora kernel development RPM cannot replace its interfaces.

## Native source exports

```sh
make native-vendor-source source_archive=out/native-vendor-source.tar.xz
make native-trusty-source source_archive=out/native-trusty-source.tar.xz
```

The exporters use the current driver specs. They check the Linux archive,
apply patches without fuzz, and record the source revision, expanded
spec, exact kernel ABI, and SHA256 values. They do not build an SRPM.
Signed COPR RPMs remain the release files. Keep signature checks enabled.

## Cleanup

```sh
make clean
```

This removes local `out/` and `build/` files. Save required inputs first.
After a complete successful COPR rebuild, remove old package entries and
old builds. Keep the latest successful build for each current package.
Keep the signing key and the aarch64 build repository.
The full source and release history remain in Git.

## Maintainer and license

Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>.
GitHub: [@BOPOHA](https://github.com/BOPOHA).

The root [LICENSE](LICENSE) is MIT. It covers original scripts,
configuration, specs, and documentation. Kernel patches use GPL-2.0-only.
New Device Tree files can use GPL-2.0-only OR MIT. Imported source keeps
its original license headers. Do not change existing GPL-only licenses.
Do not commit proprietary firmware, calibration data, or SSH keys.
