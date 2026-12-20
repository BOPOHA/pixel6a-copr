# Fedora kernel for Pixel 6a

Build an aarch64 `kernel-pixel6a` RPM from upstream Linux `7.3` for
Google Tensor GS101 and Pixel 6a `bluejay`. The RPM contains the kernel,
matching modules, configuration, and `gs101-bluejay.dtb`. The base OS is
Fedora 45. Community sources enter the build only through RPM patches.

## Current device results

COPR build [11564934](https://copr.fedorainfracloud.org/coprs/build/11564934)
completed kernel `7.3-16` on 2026-12-20. Its signed RPM, Bluejay RAM boot,
and USB ECM SSH tests passed. No systemd unit failed in the initial
boot test. The matching RPM updated a Fedora Phosh rootfs in RAM.

The read-only MAX77759 fuel gauge reported these values:

| Measurement | Fedora result |
| --- | --- |
| Charge | 100% |
| Voltage | About 4.26 V |
| Battery temperature | About 32 degrees C |
| Health | `Good` |
| Cycle count | 734 |
| Nominal full capacity | 3,780,000 microamp-hours |
| Design capacity | 4,450,000 microamp-hours |
| Reported status | `Full` |

The cycle count and nominal full capacity match the installed GrapheneOS
baseline. AT24 reads the saved 655-cycle offset from a read-only EEPROM.
Gauge removal and reload passed. UPower detected the battery and USB
power. Gauge writes and initialization are blocked. Charging control
has not been tested.

The ST SPI touchscreen passed probe, removal, and reload with Phosh
stopped. The kernel log showed no Oops from that test. Firmware writes,
calibration commands, and flash interfaces are disabled. Optional
lockdown reads still log errors. Physical touch has not been tested.
The GPIO key module created an input device on an earlier kernel.
Physical key presses remain untested.

Fedora Phosh and Phoc `0.57.0` use simpledrm at `1080x2400`, 60 Hz,
scale 3, with Pixman software rendering. The optional display module
advanced DECON from frame 5 to frame 12. A camera confirmed visible Phosh
on the phone panel. Calculator showed `5` for `2+3` on the panel.
Module removal restored `TRIG_CON` to `0x3070` and stopped frame updates.
Enabling the module again resumed updates. This does not add a native
panel driver, brightness control, GPU acceleration, or suspend support.

A normal restart after the active display test left the screen black
and USB absent. Android boot completion and power off are not confirmed.
Kernel `7.3-17` adds a callback to restore the trigger before restart
and power off. COPR build [11564962](https://copr.fedorainfracloud.org/coprs/build/11564962)
completed successfully. Its RPM signature passed with the project key.
Its device test is pending because USB is absent.
Until that test passes, remove the display module before restart or
power off. Root SysRq recovery and watchdog status files are also enabled
in kernel 17.

Earlier ECM and RNDIS SSH tests passed. A 16 MiB RNDIS transfer passed in
both directions with the same checksum on kernel `7.3-10`. Earlier
normal restart and timed recovery tests passed. A 15-second hardware
watchdog reset recovered kernel `7.3-14` after its touchscreen Oops
blocked normal restart. ADB reported GrapheneOS boot completion.
The GS101 power-off driver is bound. Final shutdown remains unverified.
All Fedora device tests used RAM storage. No phone partition was flashed
or mounted.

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
passed. Its device test is pending because USB is absent. Do not describe the kernel 16 restart as a pass.

## Kernel 17 artifacts

COPR built `kernel-pixel6a-7.3-17.fc45.aarch64.rpm` from public Git
commit `7613771`. The isolated RPM key check passed. The key fingerprint
is `E862739C4EC481D7AE90F7A8EC0B7E96A069ACA0`. The binary RPM is in
`out/`. COPR built the source RPM. The host did not build a source RPM.

The independent boot builder passed header-v4 and AVB hash checks for
kernel 17. The Fedora Phosh image build uses the same RPM. These new
artifacts do not have a device test. The last running device kernel was
16. Its normal restart left a black screen and no USB connection.
The cause is not confirmed. Final shutdown is not confirmed.
