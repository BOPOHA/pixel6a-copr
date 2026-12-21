# Fedora kernel and drivers for Pixel 6a

Build pure Fedora 45 aarch64 RPMs for Google Pixel 6a, Bluejay, GS101.
Public COPR SCM builds create the source RPM and signed binary RPMs.
Do not build an SRPM on the development host.

This repository builds without the boot or image repository. The boot
repository takes a kernel RPM. The image repository takes RPMs and
source archives for device tests. Keep all three repositories independent.

## Packages and current results

| Package | Current result | Public build |
| --- | --- | --- |
| `kernel-pixel6a` release 21 | Installed boot kernel and cold recovery fallback. | `11566777` |
| `kernel-pixel6a` and `kernel-pixel6a-devel` release 32 | Kernel 32 RAM boot, persistent ext4, USB SSH, Phosh, touch, and Bluetooth discovery pass. | `11567884` |
| `pixel6a-wifi-vendor` release 6 | Signed RPM passes connection, Wi-Fi routing, Internet requests, and 100 MB transfers with SHA256. | `11567917` |
| `pixel6a-wifi-vendor` release 7 | Build passes. The Phosh scan correction needs a device test. | `11567956` |
| `pixel6a-trusty` release 1 | Public build, native build, and firmware fast-call test pass. Full transport and audio remain pending. | `11567975` |

The device uses RAM kernel `7.3.0-pixel6a.32.fc45.aarch64`. Kernel 21
remains in the installed boot partitions. The image repository records
the hardware roadmap and test commands. Wi-Fi scan and speed work are
deferred. No new phone partition was flashed during driver tests.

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
[Trusty sources](drivers/pixel6a-trusty/README.md).
The obsolete standalone brcmfmac package and unused patches are removed.
Three brcmfmac patches remain in the kernel 32 spec. They are required
to reproduce that kernel. The current Wi-Fi tests use the vendor driver.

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

Pass each archive to the independent image repository. These commands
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

Keep the tested kernel 32 build and its exact development RPM. Keep
kernel 21 as the installed recovery fallback. Keep tested Wi-Fi release
6 and the release 7 candidate. Keep the current successful Trusty build.
Remove failed, canceled, superseded, and obsolete standalone Wi-Fi builds.
The old `pixel6a-wifi` package entry is removed. On 21 December 2026,
cleanup removed 63 obsolete builds. Five successful builds remained.
The active package entries use `main` and the directories listed above.
`make copr-sync` applied all three source configurations successfully.
No new kernel build was needed because the kernel source is unchanged.

Before removing another build, check its ID against the current result
table. Keep the project signing key and aarch64 build repository.
`make clean` removes local output. It does not remove COPR builds.
