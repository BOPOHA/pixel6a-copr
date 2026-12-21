# Fedora kernel and drivers for Pixel 6a

Build pure Fedora 45 aarch64 RPMs for Google Pixel 6a, Bluejay, GS101.
Public COPR SCM builds create the source RPM and signed binary RPMs.
Do not build an SRPM on the development host.

This repository builds without the boot or image repository. The boot
repository takes a kernel RPM. The image repository takes RPMs and
signed driver RPMs. The private notebook takes native source archives. Keep all three repositories independent.

## Packages and current results

| Package | Current result | Public build |
| --- | --- | --- |
| `kernel-pixel6a` release 36 | Signed build, cold RAM boot, automatic audio and CPU cooling, software thermal response, and unbound panel and GPU module tests pass. Native display and GPU hardware remain pending. | `11571046` |
| `pixel6a-wifi-vendor-kernel36` release 6 | Exact signed build, cold RAM connection, and direct HTTPS pass. Keep release 6. | `11571166` |
| `pixel6a-trusty-kernel36` release 4 | Signed installation and cold automatic audio transport pass. | `11571167` |
| `pixel6a-gsa-kernel36` release 1 | Signed authenticated AOC load passes. | `11571216` |
| `pixel6a-aoc-kernel36` release 1 | Signed 69-service transport, ALSA, and automatic desktop nodes pass. | `11571227` |
| `pixel6a-amplifiers-kernel36` release 1 | Signed protected bindings and factory calibration checks pass. | `11571168` |
| `kernel-pixel6a` release 21 | Historical boot kernel. Kernel 33 replaced it in the active boot slot. | `11566777` |
| `kernel-pixel6a` release 33 | Installed recovery fallback, image readbacks, normal reboot, ext4, USB SSH, Phosh, touch, and Bluetooth discovery pass. | `11568071` |
| `kernel-pixel6a` release 35 | Signed cold RAM boot, signed audio, desktop audio, three CPU cooling maps, low operating point transitions, and a two-minute load pass. Real hot-trip protection remains untested. | `11568814` |
| `kernel-pixel6a` release 34 | RAM boot and polled thermal zones pass. CPU cooling is blocked by a configuration error. | `11568739` |
| `pixel6a-wifi-vendor` release 6 | Signed connection, routing, Internet, and 100 MB SHA256 transfers pass. Keep this source active. | `11567917` |
| `pixel6a-wifi-vendor-kernel35` release 6 | Signed exact kernel 35 build, connection, and direct HTTPS pass. | `11568845` |
| `pixel6a-wifi-vendor-kernel33` release 6 | Exact kernel 33 build, connection, and direct HTTPS pass. | `11568083` |
| `pixel6a-wifi-vendor-kernel34` release 6 | Signed exact kernel 34 build, connection, and direct HTTPS pass. | `11568810` |
| `pixel6a-wifi-vendor` release 7 | Build passes. Its Phosh scan correction needs a device test. | `11567956` |
| `pixel6a-trusty` release 4 | Signed API 5, IRQ, shared memory, Virtio, and IPC tests pass. | `11568149` |
| `pixel6a-gsa` release 1 | Signed authenticated AOC load passes. | `11568089` |
| `pixel6a-aoc` release 1 | Signed AOC transport, ALSA playback, microphone, and native PipeWire tests pass. | `11568551` |
| `pixel6a-amplifiers` release 1 | Both protected CS35L41 paths and factory calibration readback pass. | `11568553` |
| `pixel6a-trusty-kernel35` release 4 | Exact signed kernel 35 Trusty, Virtio, IPC, and shared mapping pass. | `11569001` |
| `pixel6a-gsa-kernel35` release 1 | Exact signed authenticated AOC load passes. | `11569015` |
| `pixel6a-aoc-kernel35` release 1 | 69 services, ALSA, desktop PipeWire, WirePlumber, and Pulse client tests pass. | `11569018` |
| `pixel6a-amplifiers-kernel35` release 1 | Protected bindings, factory calibration, and lowest-volume PCM pass. | `11569004` |

Audio tests pass on RAM kernels 33, 35, and 36. The current combined development test
uses `7.3.0-pixel6a.36.fc45.aarch64`. Installed kernel 33 is now the tested
recovery fallback and normal reboot default. Protected audio starts automatically on kernels 33, 35, and 36. CPU cooling
starts automatically on kernels 35 and 36 at minimum frequency.
Keep the exact kernel 33 audio packages and development files installed
for recovery. The user confirmed the two-second speaker test at
60 percent volume. The sink stays muted after tests. Stereo balance,
distortion, Bluetooth audio, remaining endpoints, and suspend are pending.
A second AOC firmware load needs a cold RAM boot.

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
Wi-Fi tests keep the separate vendor release 6 source.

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
kernel 21 as the installed recovery fallback. Keep tested Wi-Fi release
6 and the release 7 candidate. Keep the current successful Trusty build.
Remove failed, canceled, superseded, and obsolete standalone Wi-Fi builds.
The old `pixel6a-wifi` package entry is removed. On 21 December 2026,
cleanup removed 63 obsolete builds. Five successful builds remained.
The active package entries use `main` and the directories listed above.
Later audio and thermal builds extend this historical cleanup result.

Before removing another build, check its ID against the current result
table. Keep the project signing key and aarch64 build repository.
`make clean` removes local output. It does not remove COPR builds.
