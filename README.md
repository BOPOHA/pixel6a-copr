# Fedora kernel for Pixel 6a

Build an aarch64 `kernel-pixel6a` RPM from upstream Linux `7.3` for
Google Tensor GS101 and Pixel 6a `bluejay`. The RPM contains the kernel,
matching modules, configuration, and `gs101-bluejay.dtb`. The base OS is
Fedora 45. Community sources enter the build only through RPM patches.

## Current device results

COPR build [11564790](https://copr.fedorainfracloud.org/coprs/build/11564790)
completed kernel `7.3-14` on 2026-12-20. The signed binary RPM passed
signature verification. Its Bluejay RAM boot and USB ECM SSH tests
passed. No systemd unit failed in the initial boot test.

The read-only MAX77759 fuel gauge reported these values:

| Measurement | Fedora result |
| --- | --- |
| Charge | 99% |
| Voltage | About 4.26 V |
| Battery temperature | 32.6 degrees C |
| Health | `Good` |
| Cycle count | 734 |
| Nominal full capacity | 3,780,000 microamp-hours |
| Design capacity | 4,450,000 microamp-hours |
| Reported status | `Full` |

The cycle count and nominal full capacity match the installed GrapheneOS
baseline. The AT24 driver reported a read-only battery EEPROM. The gauge
read its saved 655-cycle offset. Gauge removal and reload passed. UPower
reported the battery and USB power. Gauge writes and initialization are
blocked. Charging control has not been tested.

The ST SPI touchscreen module completed probe and created an `fts`
input device. Removal left the sysfs class behind. Reload caused a kernel
Oops in error cleanup. Kernel `7.3-16` adds a fix. Its device test is pending. Firmware writes, calibration, and flash interfaces
are disabled. Probe logged errors when it read optional lockdown data.
No physical touch event has been tested. The GPIO key module also
created an input device. No physical key press has been tested.

Fedora Phosh and Phoc `0.57.0` run through simpledrm at `1080x2400`,
60 Hz, scale 3, with Pixman software rendering. Software screenshots
show the mobile shell and Calculator. Virtual keyboard input returned
`5` for `2+3`. A host camera still shows the Google logo on the physical
panel. Physical display updates remain unresolved.

Kernel `7.3-14` exports a root-only copy of the bootloader Device Tree.
Both bootloader and Fedora dumps passed Device Tree conversion. The
bootloader tree has no simple framebuffer node or framebuffer address.
The earlier `0xf9fe0000` address test did not change the physical panel.
Release 14 uses the previous `0xfac00000` address. This is not proof of
correct physical scanout.

ECM and RNDIS USB SSH tests passed. A 16 MiB RNDIS transfer passed in
both directions with the same checksum on kernel `7.3-10`. Normal
restart and timed recovery returned the phone to installed GrapheneOS.
The GS101 power-off driver is bound. The final power-off test is pending.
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
COPR build and device tests are pending. Keep kernel `7.3-14` as the
verified battery and USB input.

Kernel `7.3-15` build `11564933` was cancelled to include the ST cleanup
fix in one build. Kernel `7.3-16` includes the frame trigger module and
patch `0020`. Its COPR build and device tests are pending. USB SSH stayed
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
root SysRq recovery and watchdog status files. Its build and device
tests are pending. Do not describe the kernel 16 restart as a pass.
