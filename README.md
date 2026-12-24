# Fedora kernel and drivers for Pixel 6a

Build pure Fedora 45 aarch64 RPMs for Google Pixel 6a, Bluejay, GS101.
Public COPR SCM builds create the source RPM and signed binary RPMs.
Do not build an SRPM on the development host.

This repository is independent. The boot repository takes a kernel RPM.
The image repository takes signed RPMs and a checked runtime bundle.
The private notebook holds hardware tests and private binary inputs.

## Current packages

Documentation checkpoint: 23 December 2026. No package source or version
changed during this update. The fresh Fedora image and normal kernel 51
reboot pass with UID 1000 Phosh and PipeWire through Fedora PAM and logind.
Use the private notebook's `docs/session-start.md`, `docs/driver-status.md`,
and `docs/roadmap.md` for current hardware work. This repository remains
independent and owns signed kernel and driver RPM sources.


Installed and normal boot kernel: `7.3.0-pixel6a.51.fc45.aarch64`.
Use RAM boot and timed recovery for new hardware work. The current
userdata installation does not change installed boot images.

| Package | Version | Verified function | Public build |
| --- | --- | --- | --- |
| `kernel-pixel6a` | `7.3-51.fc45` | Installed kernel 51 and normal boot pass. | `11572889` |
| `pixel6a-mesa-g78` | `26.3.2-4.fc45` | Wayland EGL and Mali-G78 rendering pass. | `11577281` |
| `pixel6a-trusty-kernel51` | `7.3-4.fc45` | Trusty, Virtio, and IPC startup pass. | `11572927` |
| `pixel6a-gsa-kernel51` | `7.3-1.fc45` | Authenticated AOC load passes. | `11572940` |
| `pixel6a-aoc-kernel51` | `7.3-1.fc45` | 69 AOC services and ALSA startup pass. | `11572954` |
| `pixel6a-amplifiers-kernel51` | `7.3-2.fc45` | EP2 speaker playback, protection firmware, and both factory calibration checks pass. | `11582185` |
| `pixel6a-wifi-vendor-kernel51` | `7.3-7.1.fc45` | Scan, association, Internet, and checksum transfers pass. | `11572929` |
| `pixel6a-bluetooth-input-kernel51` | `7.3-1.fc45` | Controller startup and earlier physical mouse use pass. | `11572930` |
| `pixel6a-nfc-kernel51` | `7.3-3.fc45` | The corrected kernel 51 package check and automatic setup pass. | `11577638` |
| `pixel6a-display-native-kernel51` | `7.3-6.fc45` | Native frames and backlight checks pass. New-image physical wake remains open. | `11574047` |
| `pixel6a-gpu-kernel51` | `7.3-2.fc45` | Shader pixels and the fixed-frequency monitor pass. | `11574489` |
| `pixel6a-camera-gpio-kernel51` | `7.3-1.fc45` | GPIO registration passes. Camera capture is not implemented. | `11572934` |
| `pixel6a-battery-kernel51` | `7.3-2.fc45` | Protected model setup and normal boot reporting pass. | `11573658` |
| `pixel6a-phosh-gdk` | `3.24.52-3.fc45` | Signed GDK package for the tested GTK and kernel 51. | `11585958` |

Full CPU limits, emergency thermal shutdown, dynamic GPU control,
camera capture, suspend, physical battery thresholds, user credentials,
installation approval, and enforcing SELinux remain open. GNSS work is paused. Firmware loads once per boot.
Speaker and battery protection remain active.

## Source layout

Each package has `drivers/PACKAGE/PACKAGE.spec` and adjacent sources.
When you change a package, remove `kernel51` from its package name.
Review related packages for a rename or merge.
See the [package naming rules](AGENTS.md).
Import downstream code through documented RPM Patch sources. Preserve
source pins and license headers. The eleven kernel 51 driver packages
use the exact kernel 51 development interfaces. The private Mesa package
keeps its libraries in a separate prefix. Fedora Mesa stays installed.

See [module build reuse](docs/module-builds.md). Each package README
records its source and test limits. Historical results remain in Git.

## Boot support package

[pixel6a-boot-support](drivers/pixel6a-boot-support/README.md) contains USB
networking and root verification. It is a noarch RPM with local sources.
Build it once per package version. Each Fedora image installs the same RPM.
The image builder still creates an initramfs for its installed kernel.
COPR builds the package from Git. Phone tests remain.

## Hardware runtime package

[pixel6a-runtime](drivers/pixel6a-runtime/README.md) supplies protected
battery startup, the 80 percent charge policy, and Wi-Fi startup.
It uses existing signed driver RPMs. Stock firmware stays local.
The package contains no private network connection or calibration records.

## Public builds

Push the source commit before a COPR build. Sync package entries from
the current `drivers/` layout:

```sh
make copr-sync
make copr-build package=kernel-pixel6a
make copr-build package=pixel6a-trusty-kernel51
make copr-build package=pixel6a-wifi-vendor-kernel51
make copr-build-all
```

`copr-build` returns a build ID. COPR creates the source RPM from Git.
`copr-build-all` waits for the kernel before it submits driver builds.
The default project is `vorona/pixel6a-copr`. The default ref is `main`.
Set `copr_project`, `copr_ref`, or `copr_chroot` for another target.
Every SCM entry uses `drivers/PACKAGE`, `PACKAGE.spec`, and `main`.

The public aarch64 repository also supplies exact development RPMs:
`https://download.copr.fedorainfracloud.org/results/vorona/pixel6a-copr/fedora-45-aarch64/`.
A standard Fedora development RPM cannot replace these interfaces.

## Native source exports

Prepare short native tests from the actual RPM Patch sources:

```sh
make native-vendor-source source_archive=out/native-vendor-source.tar.xz
make native-trusty-source source_archive=out/native-trusty-source.tar.xz
```

The exporters use the current kernel 51 package specs. They check the
Linux archive, apply patches without fuzz, and save source revision,
expanded spec, exact kernel release, and SHA256 records. These commands
do not build a source RPM. Native tests use exact kernel development
files, four Clang jobs, and a private build tree copy. Signed COPR RPMs
remain the release artifacts. Never disable RPM signature checks.

## Cleanup

```sh
make clean
```

This removes all local `out/` and `build/` files. Keep current inputs
before a full clean. The selective kernel 51 cleanup removes obsolete
package directories, builds, RPMs, and boot variants. The user also
requests removal of kernel 33 and Wi-Fi release 6 fallbacks. Keep the
thirteen current successful builds, their development files, the signing
key, and the aarch64 build repository. Cleanup does not submit builds.

## Maintainer and license

Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>.
GitHub: [@BOPOHA](https://github.com/BOPOHA).

The root [LICENSE](LICENSE) is MIT. It covers original scripts,
configuration, specs, and documentation. Kernel patches use GPL-2.0-only.
New Device Tree files may use GPL-2.0-only OR MIT. Imported source keeps
its original license headers. Do not relicense existing GPL-only files.
Do not commit proprietary firmware. Use local stock extraction.

## Final release cleanup

The user requests removal of all previous kernel and driver versions,
including kernel 33 and Wi-Fi release 6 fallbacks. Cleanup removes 52
obsolete package source directories, 85 obsolete public builds, and 52
obsolete COPR package entries. The API check finds exactly the thirteen
successful current builds and current entries listed above. The signing
key and exact kernel 51 development packages remain. Historical source
remains in Git. No current driver source is changed by this cleanup.
