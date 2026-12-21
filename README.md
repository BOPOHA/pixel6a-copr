# Fedora kernel for Pixel 6a

Build an aarch64 `kernel-pixel6a` RPM from upstream Linux `7.3` for
Google Tensor GS101 and Pixel 6a `bluejay`. The RPM contains the kernel,
matching modules, configuration, and `gs101-bluejay.dtb`. The base OS is
Fedora 45. Community sources enter the build only through RPM patches.

## Current device results

Audio work starts with the [Google Trusty core transport](drivers/trusty/README.md).
The core and a bounded manual Bluejay probe compile with exact kernel 32
development files. The Pixel 6 reference uses the same CPU affinity and
platform callback fixes. The native firmware fast-call test passed with
API 5. Full transport and audio tests are pending. Public COPR build
`11567975` passed and supplies the signed candidate. See the image repository's
session checkpoint for the next audio steps. Wi-Fi scan selection and
performance work are deferred at the user's request.

The user now prefers Google's BCM4389 vendor driver with Fedora patches.
The [source review and plan](docs/vendor-wifi-review.md) verifies the
community import against Google and checks today's driver commit.
The new [vendor driver RPM](drivers/wifi-vendor/README.md) builds the complete
Google protocol and a separate GS101 PCIe support module. Four RPM Patch
sources separate Google, community, and Fedora changes. Both modules
passed native compilation, exact kernel version checks, and dependency
checks. The corrected Wi-Fi rebuild took 9.459 seconds with ccache.
Signed vendor release 2 passed public COPR build `11567850`, signature
checks, native DNF installation, Gen1 x1 PCIe link, and BCM4389 enumeration.
Its automatic first load selected default firmware names and failed.
An explicit load used the correct firmware paths and created interfaces.
USB SSH then stopped answering. The user found the phone powered off and
started Fedora again. No vendor scan or Internet test has passed.
Release 3 removes the PCI module alias and requires an explicit first load.
Public COPR build `11567880` passed. Its signed update and clean PCIe
test passed. Firmware and NVRAM upload passed. The first firmware
command timed out. NetworkManager isolation kept USB SSH and Phosh
available during a repeat test. No vendor scan or Internet test passed.
Release 4 registers and checks the real PCI interrupt before firmware
commands. Public COPR build `11567899` passed. Native registration passed,
but firmware commands still timed out. The IRQ count stayed at zero.
The Bluejay bootloader tree uses SPI 509 for INTx. The current test tree
uses SPI 510 for MSI. Vendor release 5 selects the verified INTx line.
Its native test passed real interrupts and firmware commands on kernel 31.
Startup then stopped at the required provisioned Wi-Fi address check.
Kernel 32 preserves that bootloader address. Vendor release 6 builds
against exact kernel 32 development files for the next hardware test.
Public release 6 build `11567917` passed. Its signed RPM passed native
DNF installation, firmware startup, saved connection, DHCP, Wi-Fi routing,
and 100 MB download and upload with SHA256 checks. Download took 2.2
seconds. Upload took 2.0 seconds. IP HTTP and Google HTTPS passed after
the transfer. Native modules also passed three direct Internet rounds
and the same transfer test. Module unload and saved reconnect passed.
Long traffic, firmware fault recovery, runtime PM, and suspend remain.
The user reported a broken Phosh access point scan. NetworkManager scan
completed and found the separate 5 GHz access point. Phosh 0.57 selects
the first Wi-Fi device. Google creates `aware_nmi0` as a dummy station
before the primary station. Release 7 keeps one Fedora station for the
next UI test. NAN and dual-station integration remain separate work.

Kernel 32 prepares the [Bluetooth clock and UART candidate](docs/bluetooth-bring-up.md).
Three separate RPM patches correct verified APM selector fields, add
BCM4389C1 firmware transfer, and preserve bootloader radio addresses.
Bluetooth hardware validation remains pending. The boot and image
repositories remain independent.
Public kernel 32 build `11567884` passed.
Kernel 32 RAM boot, radio address preservation, Bluetooth firmware upload,
controller power, and scan passed. Scan found seven devices. A scan with
Wi-Fi connected also passed. Pairing and Bluetooth audio remain untested.

Wi-Fi release 22 passed public SCM build `11567749`, all four source
tests, signatures, native update, PCIe, scan, association, and DHCP.
The default route uses `wlp1s0`. Initial direct IP HTTP returned 403.
Google HTTPS returned 200. Both used the phone Wi-Fi source address.
The second IP request timed out. Current firmware indices show receive
and control progress, with stalled transmit completions. Stable Wi-Fi
traffic remains pending. USB SSH and Phosh stayed active.

## Native module builds

Native Wi-Fi builds now pass on Fedora 45 aarch64. The phone uses the
exact kernel 31 development package, Clang, four compiler jobs, and a
256 MB ccache limit. The first build took 39.109 seconds. An unchanged
build took 3.279 seconds. A clean module rebuild with ccache took
4.252 seconds. All 47 cacheable calls were hits. The module hashes stayed
the same. Source tests and exact module kernel version checks passed.
Native release 22 modules loaded and started firmware. A connection
attempt then failed, and control commands timed out. No Internet request
passed in that native runtime test. COPR produces signed release RPMs
from public Git source.

```sh
make native-wifi-source
```

This creates `out/native-wifi-source.tar.xz`. The exporter verifies the
Linux archive. It extracts the Wi-Fi directory and applies the active
RPM `Patch:` sources. It includes the source commit, expanded spec,
source tests, and file checksums. It does not build an SRPM. The tested
archive was 462 KiB. Pass this artifact to an independent device build
tool through USB SSH. The kernel and Device Tree remain at kernel 31.

The 100 MB USB SSH upload passed at 24.5 MB/s. A local write with a
storage flush passed at 348 MB/s. Test files were removed. A laptop HTTP
proxy also passed verified Google HTTPS. That proxy used USB networking.
It does not change the direct Wi-Fi traffic result.

## Earlier device test notes

These records describe earlier candidate plans and results.

Signed release 13 was restored after the release 18 start failure.
The phone returned direct IP HTTP 403 from CloudFront. It then returned
HTTP 200 from `https://google.com` after the redirect to `www.google.com`.
Name resolution and TLS passed for this request. The later host ping
and IP HTTP failed. Browser use and stable data transfer remain pending.
The phone default route uses the access point through `wlp1s0`. USB
has only the local debug route. The saved Wi-Fi route metric is now 100.

Release 19 isolates another shared ABI difference. It preserves the
version 7 SCB fields without host version or capability changes. It
keeps the working start path and existing doorbells. Public build
`11567698`, all three source tests, and the signed native update passed.
PCIe, scan, association, DHCP, default route, IP HTTP 403, and Google
HTTPS 200 passed. Both web requests used phone source `192.168.1.155`
on Wi-Fi. The later laptop ping and IP HTTP failed. The field change
did not fix the traffic fault. The first Internet-only IP and Google requests passed after a clean
RAM boot. The second IP request timed out. No laptop peer traffic ran.
Release 20 tests the Google default ready order. It signals host ready
before receive buffer posts, with device interrupts still masked.
It uses legacy DoorBell1 and keeps normal submission doorbells.
Public SCM build `11567720`, all three source tests, signatures, and
native update passed. PCIe passed. The first firmware command timed out.
No scan, IP, or website test passed. USB SSH and Phosh stayed active.
The early ready signal did not fix firmware start.

Release 21 uses the release 19 start path. Patch `0053` excludes receive
packet ID zero for BCM4389. The pinned Google driver reserves zero as
invalid. Fedora can allocate zero after receive IDs wrap. The candidate
keeps transmit IDs unchanged and reserves one extra receive ID. Source
tests cover all receive indices, buffer limits, and other chips.

Release 21 passed public SCM build `11567739`, all three source tests,
project signatures, native update, PCIe, scan, association, and DHCP.
The default route used `wlp1s0` through the access point. IP HTTP returned
403 and Google HTTPS returned 200. Both used phone source `192.168.1.155`.
The second IP request timed out. No laptop peer traffic ran. Excluding
packet ID zero did not fix repeated Internet traffic. USB SSH and Phosh
stayed active. The RX and TX ring counters in `msgbuf_stats` are cached.
They do not prove the current firmware index. A five-second firmware
console capture showed ongoing event records, with no new trap text.
The debug settings were restored. Stable browser use remains pending.


Release 22 tests DMA index ordering for BCM4389. Firmware can poll
coherent indices before a doorbell. The candidate orders ring access
before an index write and ring data reads after an index read. It uses
single index loads and stores. A new numeric report reads current
firmware indices without changing cached ring pointers. Four source
tests check production helpers.
Release 22 passed public SCM build `11567749`, all four source tests,
project signatures, the native update, PCIe, scan, association, DHCP,
and the default route. The first IP HTTP request returned 403. Google
HTTPS returned 200. Both used the phone Wi-Fi source address. The second
IP request timed out without laptop peer traffic. DMA index ordering
did not fix repeated traffic. USB SSH and Phosh stayed active.

The new index report passed its native test. Firmware consumed receive
posts through wrap. Receive and control completion indices matched host
indices. The transmit completion index stayed at three. The flow consumer
index stayed at two as its producer index advanced to 132. This narrows
the fault to transmit completion and flow progress. Cached receive index
1023 did not show a receive ring stall. The current index was 95.
Disabling Wi-Fi power saving after the fault passed, but IP HTTP still
failed. A clean test with power saving disabled before traffic is next.

The following records describe earlier tests.

Release 17 passed public COPR build
[11567642](https://copr.fedorainfracloud.org/coprs/build/11567642).
The signed update, PCIe, scan, association, DHCP, direct IP HTTP 403,
and ping passed. The HTTP response identifies CloudFront. The 1 MiB
transfer stopped after 56 KiB. HTTP failed after the stall. USB SSH and
Phosh stayed active. The legacy doorbells did not fix data transfer.
Release 18 tests explicit host IPC version 6 with matching completion
sizes. It retains the trap buffer and correct shared fields. It uses
the existing doorbell bank. Build `11567647` and the signed update passed. PCIe passed, but the
first firmware command timed out. No scan or IP test passed. USB SSH
and Phosh stayed active. Signed release 13 will be restored for the
requested Google website test.

The following records describe earlier tests.

Driver release 9 passed public COPR build
[11567465](https://copr.fedorainfracloud.org/coprs/build/11567465).
Its source build took 55 seconds and its RPM build took 38 seconds.
All three production tests, signature checks, and the native update
passed. Wi-Fi association, DHCP, direct IP HTTP, and gateway ping passed.
A reverse ping established the laptop neighbor entry. The next laptop
ping passed. A 1 MiB transfer then stopped after 584 KiB.

The transmit ring held 510 pending packets and 161 queued packets.
Receive buffers still had space. TCM indices did not fix the stall.
Earlier driver release 8 found the same full transmit ring. Driver
release 10 passed SCM build `11567474` and the signed native update.
Its host capability test failed at firmware start. No Wi-Fi interface
appeared. USB SSH and Phosh stayed active. Release 11 removes the failed
TCM and host capability tests. It initializes all BCM4389 flow creation
fields in reused control slots. Build `11567484`, the signed update,
association, DHCP, direct IP HTTP, and ping passed. The 1 MiB transfer
still stopped after 640 KiB. The log found stale priority and interrupt
vector fields. Clearing them did not fix the full transmit ring.
Release 12 passed public SCM build `11567496` and the signed native update.
Its version 7 shared buffer test trapped at firmware start. No scan or IP
test passed. USB SSH and Phosh stayed active. Release 13 excludes this
failed test. The pinned Google startup code enables `bus:fr_phase_nibble`.
The next test requests that mode and uses its separate transmit header.
Common ring epochs stay unchanged. Build `11567530`, the signed update,
scan, association, DHCP, direct IP HTTP 403, and ping passed. The firmware
accepted the flow phase mode. The 1 MiB transfer still stopped after
632 KiB with 510 packets pending. Release 14 tests the Google host-ready DoorBell1 value. Its hardware
test was deferred after the firmware map identified a missing capability.
The version 7 setup function requires host-ready bit `0x400`. Releases
10 and 12 omitted it. Release 15 supplies this bit with the phase path,
no OOB wake, trap buffer, and correct shared fields. Build `11567557`
and the signed update passed. The first firmware command timed out.
The private dump has no CPU trap record and retains hostcap `0x1507`.
Fedora reports a crash when setup fails. Release 16 tests legacy
doorbell registers `0x140` and `0x144` with Google value `0x12345678`.
The Google driver uses this path when DAR is not active. The interrupt
register setup remains unchanged. Build `11567615` and the signed update
passed. PCIe passed, but the first firmware command still timed out.
No scan or IP test passed. USB SSH and Phosh stayed active. Release 17
excludes the version 7 host capability and trap buffer changes. It tests
the legacy doorbells against the last working firmware start path.
Hardware validation for release 17 is pending.
Stable transfer is not proved.
Kernel 31, the rootfs, and boot images are reused. No further
DNS checks are used. Stable transfers and reconnect remain pending.

The following records describe earlier tests.

Driver release 5 passed public COPR build
[11567304](https://copr.fedorainfracloud.org/coprs/build/11567304).
Its build phase took 36 seconds and reused kernel 31 development files.
The signed native update and clean RAM boot passed. Wi-Fi scan passed
without receive packet ID allocation warnings. Association still failed.
The firmware rejects the old join message format. Release 6 tests the
Google extended join v1 layout. Host message tests pass. Its build and
device tests remain pending. Phosh password entry and the keyboard work.

Wi-Fi scan passed on Bluejay with `pixel6a-wifi-7.3-4.fc45.aarch64` and
kernel 31. Public COPR build
[11567248](https://copr.fedorainfracloud.org/coprs/build/11567248) passed.
Its build phase took 37 seconds. The signed RPM passed native DNF upgrade
and PCIe tests. Fedora created `wlp1s0` and found 2.4 GHz and 5 GHz access
points. USB SSH and Phosh stayed active. Association, data transfer,
reconnect, and long use remain pending. Release 4 association failed.
Receive packet ID warnings and
an unsupported channel specification warning remain. This is a bring-up
result. It does not prove stable Wi-Fi or 6 GHz support.

The following records describe earlier driver candidates.

Driver-only COPR build [11567199](https://copr.fedorainfracloud.org/coprs/build/11567199)
passed `pixel6a-wifi` release 2 against `kernel-pixel6a-devel` 31. Its
build phase took 40 seconds. The signed RPM passed native offline DNF
upgrade and module selection. All five chip power domains became ready.
Firmware upload, readback, and all three radio sections initialized.
The earlier core reset fault and Linux cleanup warning are gone.
Firmware then trapped on an H2D message. No Wi-Fi interface or scan
passed. USB SSH and Phosh remained active. Release 3 tests the missing
host message epoch and reserves control buffer IDs. It passed COPR
build `11567234` in 37 seconds of build time. Native tests found that
the PCIe bus chip ID came from an unset field. The BCM4389 message
checks did not run. Release 4 copies the detected chip identity and
tests that initialization with the protocol helpers. See the
[driver build](drivers/wifi/README.md).

The following records describe earlier kernel candidates.

COPR build [11566932](https://copr.fedorainfracloud.org/coprs/build/11566932)
completed kernel `7.3-27`. Its RPM signature check and RAM boot passed.
The existing native ext4 root, USB SSH, and Phosh remained available.
Kernel 21 remains installed in the boot partitions.

The manual GS101 PCIe driver passed register reads and Gen1 x1 link
training. Linux detected root port `144d:eced` and BCM4389 `14e4:4441`.
The Wi-Fi firmware then failed with shared RAM address `0xffffffff`.
No Wi-Fi interface or scan passed. Bluetooth created `ttySAC1` and
`hci0`, but command `0xfc18` timed out. No Bluetooth scan passed.
ALSA core loaded after bypassing the missing sequencer module hook.
No sound card exists yet. AOC, GSA, and Trusty transport work remains.

Kernel 28 adds BCM4389 RAM bank sizing and firmware readback checks.
It defers the first Bluetooth baud update and adds the ALSA sequencer.
Public SCM build
[11566972](https://copr.fedorainfracloud.org/coprs/build/11566972) passed.
See [patch sources](patches/README.md).

Kernel 28 build `11566972` completed. Its RPM signature, kernel-only
DNF update, boot image checks, and RAM boot passed. USB SSH, native
ext4, and Phosh passed. PCIe link and BCM4389 enumeration passed too.
The corrected RAM size is `0x2a0000` at base `0x200000`. This extends
beyond the `0x400000` PCI aperture. The firmware bounds check stopped
loading. The failure dump then caused an Oops by crossing that aperture.
Radio tests stopped. Do not install kernel 28 as the normal boot kernel.

Kernel candidate 29 adds a manual Bluejay NFC bus and direct Linux NCI
transport. It uses the verified I2C address, GPIOs, and PMU clock-pad bit.
Its source patches apply without fuzz. Its Device Tree compiles and
keeps USI7 disabled. Manual registration and controller initialization
passed on the phone. Linux received NCI reset and initialization replies.
Device up and down passed twice. A physical tag test remains pending.
The controller reports NCI version `0x20`. RF discovery returns status
`0x01` (Rejected). Reset and close pass after that failure. Required
RF configuration remains under review. No tag read has passed.
The GPU, modem, GPS, and camera need separate power and transport work.
Candidate 29 also guards the Wi-Fi failure dump memory limit. Windowed
Wi-Fi memory access remains pending.
Public SCM build [11567059](https://copr.fedorainfracloud.org/coprs/build/11567059)
passed. The signed RPM and matching kernel 29 RAM boot passed with the
existing Fedora ext4 root and USB SSH. No boot partition was written.
No local source RPM build is used.

The active framebuffer name is `simpledrmdrmfb`. The DRM card uses the
bootloader framebuffer through simpledrm. Legacy simplefb is not active.
Phoc uses Pixman. Native GS101 display control and GPU acceleration
remain pending.

## Kernel development package

Kernel 31 supplies `kernel-pixel6a-devel` for driver-only COPR builds.
It exports the exact configuration, generated headers, module symbols,
and Kbuild tools. The runtime kernel remains a separate minimal RPM.
COPR compiles an external test module against the packaged development
files and checks its vermagic. Build 30 stopped at this check because
the version script did not receive the RPM release suffix.
Kernel 31 exports that suffix. Its package check passed.
The recorded full build uses four native Clang compiler jobs. It has
no verified persistent ccache. See [module build reuse](docs/module-builds.md).
Public SCM build [11567067](https://copr.fedorainfracloud.org/coprs/build/11567067)
failed at the release check. COPR builds the source RPM and both binary RPMs.
Kernel 31 passed public SCM build
[11567081](https://copr.fedorainfracloud.org/coprs/build/11567081).
The upstream Kbuild version script returned the exact release with the
exported setting. COPR compiled an external module and checked its
vermagic against `7.3.0-pixel6a.31.fc45.aarch64`. Both binary RPM
signatures passed. Each download is about 13 MiB. The development files
use about 63 MiB after installation. No full kernel object tree is included.
The signed runtime RPM passed a kernel-only DNF update without removing
fallback modules. Kernel 31 RAM boot passed native ext4, USB SSH, Phosh,
simpledrm, zero failed units, and NFC initialization. Kernel 21 remains
in the installed boot partitions.

COPR build [11566777](https://copr.fedorainfracloud.org/coprs/build/11566777)
supplies the tested native kernel `7.3-21`. Fedora 45 now boots from installed
OS slot `a` with writable userdata ext4. Repeated normal boot, USB ECM
SSH, persistent files, visible Phosh, and physical touch passed.
The user opened Calculator after enabling Phoc's `drm,libinput` backends.
Cold reset with `reboot=c` returned directly to bootloader Fastboot from
RAM and native Fedora. The NVMEM reboot-mode driver is bound.

Fastboot reports OS slot `a` as successful after the guarded userspace
boot flag update. The image repository verifies the tested `devinfo`
format and changes only the successful bit. Firmware, calibration data,
and GPT entries are unchanged. Android `super`, encryption `metadata`,
and OS slot `b` remain. Native SELinux is permissive. The charge-limit transition,
CPU thermal protection, and long use remain untested. The optional ACPM
monitor reads CPU temperatures; it has no trips or cooling controls. No host source
RPM build was used. The current desktop uses simpledrm and Pixman.

## Charging and thermal candidates

Kernel `7.3-19` adds standard MAX77759 charge-behaviour control. It
starts with charging inhibited until Fedora sets a policy. Google
defines buck mode `0x4` for the input power path without charging.
The patch does not change gauge or calibration registers. COPR build
[11566708](https://copr.fedorainfracloud.org/coprs/build/11566708) passed.
The signed RPM passed a kernel-only DNF install beside kernel 18. Kernel
19 RAM boot with the existing ext4 root passed USB SSH and Phosh. At 99%,
the charger reports external power and `inhibit-charge`. The Fedora policy
service passed. An invalid policy returned `EINVAL` without a state change.
The 78–80% transition and unplugged use remain untested. Kernel 19 is now installed in OS slot `a`. Normal boot passed the same
checks. The guarded slot-success update passed again. Kernel 18 remains
available in the saved recovery artifacts.

The kernel 18 native power-off request stopped SSH, but its USB gadget
stayed present for more than 90 seconds. A manual reset restored Fedora.
Treat native power off as failed. The earlier kernel 17 RAM result below
is separate. The physical clock now avoids the front camera opening
through an image-layer GTK style rule.

Kernel `7.3-20` adds an optional `pixel6a_tmu_monitor` module. It uses
the upstream ACPM temperature-read API on the Google GS101 channel `9`.
It reads BIG, MID, and LITTLE CPU sensors. Load it manually for the first
test. It has no thermal trips or cooling controls. It does not change
firmware thermal controls or calibration. COPR builds `11566765` and `11566777` passed. Kernel 21 passed manual
load, removal, reload, and native service startup. Idle CPU readings were
about 38–43 degrees C; battery temperature was about 30 degrees C. This module does not supply CPU thermal protection.

Kernel `7.3-21` fixes the standard charge-voltage reporting unit. The
register ranges use millivolts. Kernel 19 reports `4300` where the
power-supply property requires `4300000` microvolts. The patch converts
only the returned value. Hardware voltage settings remain unchanged.
COPR build `11566777` and kernel 21 readback passed. The property now
reports `4300000` microvolts. RAM boot, cold Fastboot return, and normal
Fedora boot passed. The image rootfs was retained.

## Earlier RAM tests

COPR build [11564962](https://copr.fedorainfracloud.org/coprs/build/11564962)
completed kernel `7.3-17` on 2026-12-20. The project RPM signature check
passed. Bluejay RAM boot, USB ECM SSH, and the clean Fedora 45 Phosh
rootfs transfer passed. No systemd unit failed in the initial boot test.

The read-only MAX77759 fuel gauge reported these values:

| Measurement | Fedora kernel 17 result |
| --- | --- |
| Charge | 99% |
| Voltage | About 4.25 V |
| Battery temperature | About 26 degrees C in the first test |
| Health | `Good` |
| Cycle count | 734 |
| Nominal full capacity | 3,776,000 microamp-hours |
| Design capacity | 4,450,000 microamp-hours |
| Reported status | `Full` |

The cycle count matches the installed GrapheneOS baseline. AT24 reads
the saved 655-cycle offset from a read-only EEPROM. Gauge writes and
initialization are blocked. UPower detects USB power. Charging control
and CPU thermal protection remain untested.

The ST touchscreen passed first probe on kernel 17. Linux detects ten
contacts. Physical touch remains unconfirmed. Kernel 16 passed removal
and reload with Phosh stopped. Its fixed reload test produced no Oops.
Firmware writes, calibration commands, and flash interfaces are disabled.

The optional display module advanced DECON from frame 5 to frame 11.
The restored host camera confirmed visible Phosh on kernel 17. Module
removal restored the trigger. Enabling it again resumed updates. This
uses simpledrm and Pixman software rendering. It does not add a native
panel driver, brightness control, GPU acceleration, or suspend support.

Kernel 17 UFS enumeration found four disks and their partitions. All
reported read-only status. No phone block file system was mounted.
The main GPT uses 4096-byte sectors and has no unallocated range.
The user selected `userdata` for a Fedora rootfs without a backup.
No phone partition has been formatted or flashed.

The kernel 17 installer boot passed USB SSH and kept all UFS block
devices read-only. `systemctl --force --reboot-argument=bootloader reboot`
was accepted, but Android booted instead of bootloader Fastboot. This
does not pass the recovery test required before the userdata format.

COPR build [11565809](https://copr.fedorainfracloud.org/coprs/build/11565809)
completed kernel `7.3-18`. Its RPM signature passed with the project
key. The packaged configuration contains `CONFIG_NVMEM_REBOOT_MODE=y`.
This kernel enables the upstream NVMEM reboot-mode driver.
The Pixel Device Tree already describes a MAX77759 reboot-mode cell
with the bootloader value `0x800000fc`. Kernel 17 enabled the separate
PMU syscon driver but omitted the NVMEM driver. This correction is a
correction that passed cold Fastboot return on the device. It does not
change the read-only battery gauge or EEPROM driver.

Kernel 18 passed RAM boot and USB SSH. No systemd unit failed. The
NVMEM reboot-mode driver was bound. Warm reboot to bootloader left USB
absent for more than two minutes. A cold reset image is built with the
same kernel and initramfs. It passed RAM boot, USB SSH, the four-byte
reboot-mode cell read, and direct Fastboot return. Manual recovery
with Power and Volume Down reached Fastboot. No partition write started.

Restart with the display module active and UFS loaded returned to
GrapheneOS. ADB reported boot completion. This test used the callback,
PID 1 reboot, and a 30-second systemd watchdog. It does not isolate the
callback from the other recovery changes.

A second RAM boot tested power off with the display module active,
UFS, gauge, and touchscreen loaded. The command returned successfully.
The camera showed a dark panel. ADB, Fastboot, and USB SSH remained
absent for more than 90 seconds. Hardware power state was not measured
independently. All device tests used RAM storage. No partition was flashed.

Earlier RNDIS SSH and a 16 MiB transfer passed on kernel `7.3-10`.
Kernel 16 showed Calculator with `5` for `2+3` on the physical panel.
Its restart then left a black screen and USB absent. The phone later
returned to GrapheneOS. Keep those results separate from kernel 17.

## Public COPR build

Use the public [COPR project](https://copr.fedorainfracloud.org/coprs/vorona/pixel6a-copr/).
COPR pulls `main` from `BOPOHA/pixel6a-copr`. Its source worker runs
`.copr/Makefile`, verifies the Linux archive, and builds the source RPM.
The `fedora-45-aarch64` chroot then builds the binary RPM. The host does
not need to build a source RPM.

```sh
copr-cli build-package --name kernel-pixel6a vorona/pixel6a-copr
```

On Fedora 45 aarch64, install the package with these commands:

```sh
sudo dnf copr enable vorona/pixel6a-copr
sudo dnf install kernel-pixel6a
```

The RPM installs `vmlinuz`, `Image.lz4`, `config`, modules, and
`dtb/exynos/google/gs101-bluejay.dtb` under
`/usr/lib/modules/<release>/`. The independent boot and image builders
take this RPM as input. They do not need this repository checkout.

## Independent local build

These commands are available for an independent Fedora aarch64 build.
The device session uses COPR builds instead.

```sh
sudo dnf install rpm-build gcc make clang lld llvm bc bison flex m4 perl-interpreter lz4 kmod curl
make build
make clean
```

Output is in `out/`. Clean removes build output and keeps the downloaded
Linux archive. `make srpm` is also available for a source package build.
It was not used on the host during the autonomous device session.

## Kernel configuration and patches

The kernel uses 4 KiB pages and 48-bit virtual and physical addresses.
Simpledrm is built in. Linux `7.3` makes `CONFIG_FB_SIMPLE` depend on
`!CONFIG_DRM_SIMPLEDRM`, so both cannot be enabled together. This build
uses simpledrm and DRM framebuffer emulation. USB gadget, configfs, ECM,
and RNDIS support provide the primary debug console.

Loop, Squashfs, overlayfs, UFS, the fuel gauge, GPIO keys, and ST touch
are modules. The initial RAM boot omits UFS and does not load the gauge
or touchscreen automatically. GS101 restart and power-off drivers are
built in. USB uses upstream `CONFIG_USB_DWC3_EXYNOS` for the
`google,gs101-dwusb3` node.

See [the patch list](patches/README.md). Separate patches cover the
Bluejay Device Tree, stock bootloader handoff, read-only battery support,
cycle history, nominal capacity, and ST driver changes. Patch `0010`
records the failed framebuffer address experiment. The spec does not
apply that patch. Linux `7.3` still needs GS101 native display, Mali-G78
GPU, and thermal driver work. Battery temperature does not replace CPU
thermal protection.

## Earlier build results

| Release | Result |
| --- | --- |
| `7.3-5` | RAM boot, USB SSH, and normal restart passed |
| `7.3-6` | Squashfs, RAM overlay, and Phosh software screenshots passed |
| `7.3-7` | Power-off driver bound; shutdown test pending |
| `7.3-8` | COPR failed on the removed ST GPIO API |
| `7.3-9` | Battery read passed; raw cycle units required a correction |
| `7.3-10` | Converted cycles and gauge reload passed; display address test failed |
| `7.3-11` | Source build 11564710 was cancelled; release 14 contains its changes |
| `7.3-12` | Build 11564746 failed on a disabled ST debugfs field |
| `7.3-13` | Build 11564778 was cancelled because it had the same error |
| `7.3-14` | Build, RAM boot, battery history, and ST probe passed |

Keep the verified kernel `7.3-9` boot images as a recovery input.

## Next display test

Read-only DPP0 registers on kernel `7.3-14` confirm the framebuffer
address `0xfac00000` and `1080x2400` BGRA8888 pixels. A direct RAM read
at that address contains Phosh. DECON0 stays at frame 5 while its panel
TE counter advances. The hardware frame trigger is disabled and masked.
This points to command-mode refresh rather than a framebuffer address
change.

Kernel `7.3-15` adds a manual module through patch `0019`. Its default
mode only reads the display setup. The `enable=1` option checks that
setup before it changes two trigger bits. Removal restores those bits.
The kernel 15 build was cancelled. Kernel 16 contains this module and
passed the physical display test. Kernel 14 passed battery and USB tests.

Kernel `7.3-15` build `11564933` was cancelled to include the ST cleanup
fix in one build. Kernel `7.3-16` includes the frame trigger module and
patch `0020`. Its COPR build and device tests passed. USB SSH stayed
available after the kernel `7.3-14` touchscreen error. Do not treat that
reload test as a pass.

## Kernel 16 display result

COPR build `11564934` completed kernel `7.3-16`. Its signed RPM, RAM
boot, USB SSH, battery reads, and touchscreen removal and reload passed.
The kernel log showed no Oops from the fixed touchscreen test. Physical
touch is untested.

The optional frame trigger module advanced DECON from frame 5 to frame
12. A camera photo confirmed visible Phosh on the phone. Calculator
showed `5` for `2+3` on the physical panel. Module removal restored
`TRIG_CON` to `0x3070` and stopped frame updates. Reload enabled updates
again. Native panel, brightness, and suspend support remain absent.

A normal restart after the display test left the screen black and USB
absent. Android boot completion and power off are not confirmed. Kernel
`7.3-17` restores the trigger through a reboot notifier. It also enables
root SysRq recovery and watchdog status files. COPR build `11564962`
passed. Its later active-display restart returned to GrapheneOS. Do not
describe the kernel 16 restart as a pass.

## Kernel 17 artifacts

COPR built `kernel-pixel6a-7.3-17.fc45.aarch64.rpm` from public Git
commit `7613771`. The isolated RPM key check passed. The key fingerprint
is `E862739C4EC481D7AE90F7A8EC0B7E96A069ACA0`. The binary RPM is in
`out/`. COPR built the source RPM. The host did not build a source RPM.

The independent boot builder passed header-v4 and AVB hash checks for
kernel 17. The Fedora Phosh image build uses the same RPM. These new
artifacts passed the kernel 17 RAM device test. The clean rootfs, USB
SSH, read-only battery, visible Phosh, and UFS enumeration passed.
Active-display restart returned to GrapheneOS. Power off returned a
successful command result, dark panel, and no USB connection for more
than 90 seconds. Hardware power state was not measured independently.

## Kernel 21 shutdown limit

Normal native power off failed after Phosh stop and display-module
removal. The command returned, but USB remained present and the host
camera showed the last desktop frame. A timed USB descriptor read
completed. A manual reset was requested. The failure point is not yet
known. CPU measurements do not supply thermal shutdown protection.

## Kernel 21 shutdown diagnosis correction

The phone returned to Fedora after normal power off. Host UTC time and
phone uptime place the new boot at 15:45:07 UTC, about 13 seconds after
the shutdown request. This was before the manual reset request. The
bootloader log reports Power/Hard Reset and Normal Boot. The temporary
host USB network profile had no address after USB changed. Activating
the profile restored SSH. The returned Fedora system and CPU monitor
passed status checks. Do not report this test as a continuing hang.

Power off remains failed because the phone boots Fedora again with USB
connected. The descriptor command listed cached data and could not open
the USB device. It did not prove a live control transfer. Reconnect the
own host network profile and compare boot IDs before asking for a manual
reset. The native recovery timer and marker are active again.

## Driver work order

Test Wi-Fi, then Bluetooth, then audio. GUI power off and desktop colors
are deferred. Kernel 21 remains the installed and tested boot image.
Use public COPR SCM builds. See [Patch sources](patches/README.md).

Kernel 26 is the first radio hardware candidate. Public COPR build
`11566907` builds source commit `6958f3c`. The manual PCIe port 1 driver
uses the Google GS101 PHY setup and current DesignWare APIs. BCM4389 C1
IDs and a disabled Bluetooth UART node are included. No radio driver
has passed a device test yet.

Kernel 22 stopped at a missing sound-menu setting. Kernel 23 stopped at
missing OpenSSL headers. Kernel 24 compiled in build `11566876`. Kernel 25
removes an unverified SYSREG write. Source review then found incorrect
PCIe resource cell counts in both candidates. Kernel 26 corrects them.
It checks the compiled PCIe register and interrupt values. Local Device
Tree compilation passed. No PCIe probe ran on kernels 24 or 25.

Kernel 27 is the first radio hardware candidate. It uses the original
GS101 PHY isolation mask, bit 0 only. It prepares the PHY and controller
power and non-sticky resets before DesignWare setup. PLL and offset
calibration waits are bounded. It omits two writes absent from the pinned
GS101 controller sequence. Kernels 24 through 26 remain compile checks.
No PCIe probe has run on the device.

Controller source: https://android.googlesource.com/kernel/gs/+/993d11ecb15948d2af1bbf1414e73ba00343d57b/drivers/pci/controller/dwc/pcie-exynos-rc.c

COPR build `11566932` compiled kernel `7.3-27`. The binary RPM signature
passed with the project key. Its SHA256 is
`e6a4a45f6a8fe5996d4dd74d969c5fd9ba5f216729ec69023c0578699917985d`.
Offline DNF installed it beside kernels 19 and 21 on native ext4. Kernel
21 remains the installed boot image. The kernel 27 cold boot image and
vendor handoff checks passed. Device radio tests are pending.
