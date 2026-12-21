# Fedora kernel and drivers for Pixel 6a

Build pure Fedora 45 aarch64 RPMs for Google Pixel 6a, Bluejay, GS101.
Public COPR SCM builds create the source RPM and signed binary RPMs.
Do not build an SRPM on the development host.

This repository builds without the boot or image repository. The boot
repository takes a kernel RPM. The image repository takes RPMs and
signed driver RPMs. The private notebook takes native source archives. Keep all three repositories independent.

## Packages and current results

Current RAM test kernel: `7.3.0-pixel6a.51.fc45.aarch64`.
Kernel 33 remains the installed recovery and normal reboot default.
Use RAM boot for new driver tests. Do not flash partitions.

| Package | Verified result | Public build |
| --- | --- | --- |
| `kernel-pixel6a` release 51 | Signed installation, checked RAM images, cold boot, automatic driver startup, and native CSI module linking pass. | `11572889` |
| `pixel6a-trusty-kernel51` release 4 | Automatic Trusty, Virtio, and IPC startup passes. | `11572927` |
| `pixel6a-gsa-kernel51` release 1 | Authenticated AOC load passes. | `11572940` |
| `pixel6a-aoc-kernel51` release 1 | 69 services, ALSA, and protected desktop audio startup pass. | `11572954` |
| `pixel6a-amplifiers-kernel51` release 1 | Protection firmware and factory calibration checks pass. Outputs stay off. | `11572928` |
| `pixel6a-wifi-vendor-kernel51` release 7.1 | Automatic association and direct Wi-Fi HTTPS pass. | `11572929` |
| `pixel6a-bluetooth-input-kernel51` release 1 | Signed UHID and automatic controller power pass. Earlier physical mouse input is confirmed. | `11572930` |
| `pixel6a-nfc-kernel51` release 2 | Automatic setup passes. NFC stays active through desktop restarts. Earlier target detection is accepted. | `11572931` |
| `pixel6a-display-native-kernel51` release 4 | Native DRM frames, brightness, capture, and automatic startup pass. | `11572932` |
| `pixel6a-gpu-kernel51` release 1 | Three real shader checks and accelerated Phoc startup pass at fixed 151 MHz. | `11572933` |
| `pixel6a-camera-gpio-kernel51` release 1 | Six-line registration and automatic startup pass without a line request. | `11572934` |
| `pixel6a-mesa-g78` release 3 | Private signed libraries provide Mali-G78 OpenGL ES 3.1 to Phoc. System Fedora Mesa stays installed. | `11572901` |
| `kernel-pixel6a` release 50 | Two cold automatic startup tests pass with signed GPU and camera GPIO. | `11572767` |
| `kernel-pixel6a` release 40 | Native display, GPU shader, CPU protection, and automatic radio and audio startup pass. | `11572554` |
| `kernel-pixel6a` release 33 | Installed recovery images, readbacks, and normal reboot pass. | `11568071` |
| `pixel6a-wifi-vendor` release 6 | Tested connection, routing, Internet, and checksum transfers pass. Keep these RPMs as fallback. | `11567917` |

Exact kernel 51 packages keep the tested kernel 50 driver patches.
Kernel 51 adds the camera DMA buffer interfaces. Saved startup files
apply to the current Fedora test root. The repositories stay independent.

CPU control uses schedutil, a 1098 MHz LITTLE floor, caps of 1401, 1491,
and 1426 MHz, and a 100 ms protection guard. Higher default caps, real
emergency shutdown, and suspend remain open. Full stock limits stay off.
Audio starts at volume 0.001 with mute. PCM and both amplifiers stay off.
AOC firmware loads once per boot. The earlier audible test is confirmed.

Native display and fixed-frequency GPU rendering pass. Full display and
GPU power transitions, GPU frequency and thermal control, and suspend
remain open. Camera GPIO and disabled PMIC regulator tests pass. Sensor
clocks, supplies, CSI hardware, ISP, and capture remain open. These
results do not prove that every driver function works.

Private hardware test tools and raw records are in the private notebook.
The image repository keeps image build tools. The authorized kernel 33
recovery update is complete. Further driver tests use RAM boot.

## Repository layout

```text
.copr/Makefile
Makefile
drivers/
  kernel-pixel6a/
    kernel-pixel6a.spec
    bluejay_defconfig
    export-kernel-devel.sh
    *.patch
    README.md
  pixel6a-wifi-vendor/
    pixel6a-wifi-vendor.spec
    *.patch
    README.md
  pixel6a-trusty/
    pixel6a-trusty.spec
    *.patch
    README.md
scripts/
  stage-sources.sh
  sync-copr.sh
  export-native-vendor-source.sh
  export-native-trusty-source.sh
docs/module-builds.md
```

Each spec has its required local sources and patches beside it.
See [kernel patches](drivers/kernel-pixel6a/README.md),
[Wi-Fi sources](drivers/pixel6a-wifi-vendor/README.md), and
[Trusty sources](drivers/pixel6a-trusty/README.md),
[GSA sources](drivers/pixel6a-gsa/README.md),
[AOC sources](drivers/pixel6a-aoc/README.md), and
[amplifier sources](drivers/pixel6a-amplifiers/README.md).
The obsolete standalone brcmfmac package and unused patches are removed.
Release 36 removes the three kernel brcmfmac comparison patches.
Wi-Fi tests now use separate vendor release 7.1. Release 6 RPMs stay as fallback.

## Build commands

Push the source commit to GitHub before a COPR build. Sync all package
entries from the current `drivers/` layout:

```sh
make copr-sync
make copr-build package=pixel6a-trusty
make copr-build package=pixel6a-wifi-vendor
make copr-build package=kernel-pixel6a
make copr-build-all
```

`copr-build` submits one package and returns the build ID. COPR creates
the source RPM. `copr-build-all` waits for the kernel before it submits
the driver builds. This lets drivers use the exact kernel development
RPM. Use a driver-only build when the kernel API and configuration match.
No local SRPM is built by these targets.

The default project is `vorona/pixel6a-copr`. The default ref is `main`.
Set `copr_project`, `copr_ref`, or `copr_chroot` to select another target.
For example, `make copr-build package=pixel6a-trusty copr_ref=COMMIT` builds
one published commit. `copr-sync` derives package paths from the specs.
It does not require a separate package path list.

| COPR package | Git subdirectory | Spec | Ref |
| --- | --- | --- | --- |
| `kernel-pixel6a` | `drivers/kernel-pixel6a` | `kernel-pixel6a.spec` | `main` |
| `pixel6a-wifi-vendor` | `drivers/pixel6a-wifi-vendor` | `pixel6a-wifi-vendor.spec` | `main` |
| `pixel6a-trusty` | `drivers/pixel6a-trusty` | `pixel6a-trusty.spec` | `main` |
| `pixel6a-gsa` | `drivers/pixel6a-gsa` | `pixel6a-gsa.spec` | `main` |
| `pixel6a-aoc` | `drivers/pixel6a-aoc` | `pixel6a-aoc.spec` | `main` |
| `pixel6a-amplifiers` | `drivers/pixel6a-amplifiers` | `pixel6a-amplifiers.spec` | `main` |
| `pixel6a-wifi-vendor-kernel33` | `drivers/pixel6a-wifi-vendor-kernel33` | `pixel6a-wifi-vendor-kernel33.spec` | `main` |
| `pixel6a-wifi-vendor-kernel34` | `drivers/pixel6a-wifi-vendor-kernel34` | `pixel6a-wifi-vendor-kernel34.spec` | `main` |
| `pixel6a-wifi-vendor-kernel35` | `drivers/pixel6a-wifi-vendor-kernel35` | `pixel6a-wifi-vendor-kernel35.spec` | `main` |
| `pixel6a-trusty-kernel35` | `drivers/pixel6a-trusty-kernel35` | `pixel6a-trusty-kernel35.spec` | `main` |
| `pixel6a-gsa-kernel35` | `drivers/pixel6a-gsa-kernel35` | `pixel6a-gsa-kernel35.spec` | `main` |
| `pixel6a-aoc-kernel35` | `drivers/pixel6a-aoc-kernel35` | `pixel6a-aoc-kernel35.spec` | `main` |
| `pixel6a-amplifiers-kernel35` | `drivers/pixel6a-amplifiers-kernel35` | `pixel6a-amplifiers-kernel35.spec` | `main` |

The public aarch64 project repository is also a build repository:
`https://download.copr.fedorainfracloud.org/results/vorona/pixel6a-copr/fedora-45-aarch64/`.
It supplies `kernel-pixel6a-devel` to external module builds. The Git
subdirectory and the COPR RPM repository URL are different inputs.

For a local binary build, use a Fedora aarch64 build environment:

```sh
make build package=kernel-pixel6a jobs=4
make build package=pixel6a-wifi-vendor jobs=4
make build package=pixel6a-trusty jobs=4
```

Prepare short native tests from the actual RPM Patch sources:

```sh
make native-vendor-source source_archive=out/native-vendor-source.tar.xz
make native-trusty-source source_archive=out/native-trusty-source.tar.xz
```

Pass each archive to the private notebook for native device tests. These commands
do not build an SRPM. See [build reuse](docs/module-builds.md).

## Cleanup

```sh
make clean
```

`make clean` removes the full `out/` and `build/` directories.
This includes RPM files, source exports, the downloaded Linux archive,
and build caches. The command checks that both directories are absent.
Keep required RPMs and keys elsewhere before a full clean.

## Maintainer and license

Project maintainer: Anatolii Vorona <vorona.tolik@gmail.com>.
GitHub account: [@BOPOHA](https://github.com/BOPOHA).
`.github/CODEOWNERS` requests review from the maintainer.

The root [LICENSE](LICENSE) uses SPDX identifier `MIT` for our build
scripts, configurations, packaging instructions, and documentation.
Kernel code patches use `GPL-2.0-only`. Newly authored Device Tree
files may use `GPL-2.0-only OR MIT`. Imported files keep their original
license and copyright headers. This policy does not relicense existing
GPL-only Device Tree files. Each driver README states the patch policy.
The kernel RPM `License:` field remains `GPL-2.0-only`.

Proprietary firmware is a separate private input. Do not commit modem,
Wi-Fi, GPU, or DSP binary firmware under this repository license.

## Cleanup checks

RPM parsing, selected source staging, unchanged patch checks, native
source exports, and COPR command path checks pass for all active specs.
Shell syntax and documentation link checks pass. The clean targets pass
in temporary directories. No local SRPM was built for these checks.

## COPR cleanup

Keep tested kernel 32 and 33 builds and their exact development RPMs. Keep
kernel 21 as historical output. Kernel 33 is the installed recovery fallback. Keep tested Wi-Fi release
6 and the release 7 candidate. Keep the current successful Trusty build.
Remove failed, canceled, superseded, and obsolete standalone Wi-Fi builds.
The old `pixel6a-wifi` package entry is removed. On 21 December 2026,
cleanup removed 63 obsolete builds. Five successful builds remained.
The active package entries use `main` and the directories listed above.
Later audio and thermal builds extend this historical cleanup result.

Before removing another build, check its ID against the current result
table. Keep the project signing key and aarch64 build repository.
`make clean` removes local output. It does not remove COPR builds.

## Kernel 37 CPU and Wi-Fi tests

Public kernel 37 enables schedutil and checks the five-second thermal
emergency delay. The private native helper adds a Linux critical trip
at the stock 115 C limit. Three software warm-temperature responses,
a two-minute load below 1500 MHz, and a frozen guard watchdog pass.
The Linux critical software event returns to installed kernel 33.
This does not prove real overheat shutdown or full stock maximum clocks.

Wi-Fi release 7.1 removes the remaining unconditional Android static
station flag. Kernel 36 real scan and the Phosh network list pass.
Kernel 37 cold automatic startup and local HTTP checksum tests pass.
Local HTTP measures 522 to 592 Mbps down and 332 Mbps up with adaptive
CPU control. Minimum CPU tests also exceed 500/250 Mbps. This does not
prove Internet speed or a large CPU-related download improvement.

A private clock service restores the last trusted host time at boot.
RPM signature checks stay enabled. Chrony synchronizes through Wi-Fi.
The current audio sink remains muted. Further kernels use RAM boot.
No partitions were flashed during this CPU and Wi-Fi work.

## Kernel 37 Bluetooth mouse input

The user requests Bluetooth enablement for a mouse test. Kernel 37
controller firmware, power, pairable mode, and discovery pass. Its
configuration lacks UHID. BlueZ 5.88 uses userspace HID by default.
The new exact kernel 37 package builds unchanged Linux 7.3 UHID source.
Public signed build 11571658 passes. Native registration and a synthetic
mouse creation, start, and removal test pass without movement reports.
The user confirms physical mouse pairing and the pointer. Buttons and
wheel remain untested. The Bluetooth Settings page opens after starting
the session radio helper. Keep audio muted and kernel 33 installed
recovery. Controller cold startup passes during NFC release 2 RAM tests.
Saved mouse reconnection remains untested. No partitions were flashed.

## Kernel 37 NFC detection

The direct NCI driver now sends the documented ST NFC On command. It
waits for reset notification and completes a second core initialization.
Normal idle bytes do not disable the interrupt. Native exact kernel 37
builds, mode setup, bounded polling, and three separate target detections
pass. The user accepts detection. Signed release 2 build 11572034 and
installation pass. The guarded NFC service starts the signed module
automatically after two cold kernel 37 RAM boots. Card reading, NDEF,
long repeated tests, and suspend remain untested. Keep audio muted, timed
RAM tests, and kernel 33 recovery.
No partitions were flashed. See [NFC source](drivers/pixel6a-nfc-kernel37/README.md).

## Kernel 40 display memory preparation

Kernel 40 adds a 128 MB CMA pool for native display DMA. Native Kconfig
checks pass. Kernel 38 has no CMA pool, and its required display buffer
allocation fails. CPU idle stays disabled. Display, GPU, and camera nodes
stay separate from the kernel build. Kernel 33 remains installed recovery.

Eight exact kernel 40 package sources keep the tested kernel 38 driver
patches unchanged. Native display uses staged DSI probing by default.
Kernel 38 signed registration, real panel power and brightness reads,
and cold RAM recovery pass. Full DRM handover remains pending.
Build these packages after the exact kernel development RPM passes.
All source RPMs are built through public COPR SCM.

## Native display IOMMU registration correction

Staged kernel 38 tests bind DPP, DECON, and DSI. All three display
IOMMUs fail Linux 7.3 registration because the module operations have
no owner. Native display release 3 adds THIS_MODULE through Patch 0102.
It keeps identity mode and does not enable hardware nodes. Full display
output and kernel 40 hardware tests remain open.

## Kernel 40 display update

Signed kernel 40 and eight exact driver packages pass public builds.
Kernel 40 adds a 128 MB CMA pool. Cold RAM startup passes CPU protection,
muted audio, Wi-Fi release 7.1, Bluetooth, and NFC. Native display release
3 passes hardware binding and the DRM output check. The longer test
passes brightness changes and compositor use after old session cleanup.
Release 4 limits the primary plane to opaque XRGB8888 frames. Alpha
blending remains unimplemented. Native display startup stays disabled
until its complete test passes. Kernel 33 stays installed recovery.

## Kernel 50 camera framework

Native configuration checks pass for media support, the IMX355 sensor,
DMA heaps, and GPIO register map interfaces. Kernel 50 adds these
interfaces. Camera hardware nodes stay disabled. This build does not
claim camera capture. Keep tested kernel 40 RAM images and installed
kernel 33 recovery. Public SCM builds create the source RPM.

## Kernel 50 driver preparation

Kernel 50 build 11572767 passes. Nine exact driver package sources retain
the kernel 40 driver patches. Camera framework interfaces are present.
Camera hardware nodes stay disabled. Kernel 33 stays installed recovery.

The native G78 port binds at fixed 151 MHz on kernel 40. Mesa EGL startup
fails, so GPU rendering and automatic GPU startup remain untested. The
GPU packages contain documented source patches and do not enable nodes.
The NFC unit uses a desktop start request without a stop dependency. This
keeps NFC active across the native display desktop restart.

## Real G78 rendering test

The signed kernel 40 GPU module and native Mesa G78 model patch pass
three offscreen shader pixel checks. Renderer is Mali-G78 MC20 (Panfrost).
The fixed test clocks are core 151 MHz and bus 302 MHz. Cold RAM removal
and automatic native display and radio startup pass.

The pixel6a-mesa-g78 package keeps its libraries in a private prefix.
It does not replace Fedora Mesa or enable GPU startup. Desktop
acceleration and full power management still need hardware tests.
