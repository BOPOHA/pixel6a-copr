# Fedora kernel for Pixel 6a

Build an aarch64 RPM with the Linux v7.3 kernel, matching modules, and the
Bluejay Device Tree. The kernel source archive is checked by SHA-256.

```sh
sudo dnf install rpm-build gcc make clang lld llvm bc bison flex m4 perl-interpreter lz4 kmod curl
make build
make srpm
make clean
```

The builds are in `out/`. Clean removes build output and keeps the
downloaded kernel archive.

On Fedora 45 aarch64, enable the COPR repository and install the kernel.
[COPR project](https://copr.fedorainfracloud.org/coprs/vorona/pixel6a-copr/)

```sh
sudo dnf copr enable vorona/pixel6a-copr
sudo dnf install kernel-pixel6a
```

COPR pulls `main` from Git and uses `make_srpm` to run `.copr/Makefile`.
The source worker verifies the Linux archive and builds the source RPM.
The `fedora-45-aarch64` chroot then builds the binary RPM. To request a
build after pushing a change, run this command.

```sh
copr-cli build-package --name kernel-pixel6a vorona/pixel6a-copr
```

The RPM puts `vmlinuz`, `Image.lz4`, `config`, and
`dtb/exynos/google/gs101-bluejay.dtb` in `/usr/lib/modules/<release>/`.
The boot builder uses the same module release. The kernel builds the UFS
driver as a module so the initial RAM boot can omit it.

Release `7.3-5` uses 4 KiB pages and 48-bit virtual and physical
addresses. These settings match the Nura GS101 reference configuration.
Release `7.3-4` used the kernel defaults for 52-bit addresses. Linux can
use 48-bit addresses on older CPUs with those defaults. The new setting
removes this fallback from the boot test. Release `7.3-5` passed the
Bluejay RAM boot, Device Tree handoff, USB ECM, and Fedora SSH tests.

The Device Tree uses `google,gs101-reboot`. Release `7.3-5` builds
`CONFIG_POWER_RESET_SYSCON` and `CONFIG_SYSCON_REBOOT_MODE` into the
kernel. The first driver provides the GS101 restart operation. The
second driver stores the requested boot mode. Release `7.3-4` omitted
both drivers. Release `7.3-5` returned to GrapheneOS through the kernel
restart operation. The bootloader argument still needs verification.

Release `7.3-6` adds Squashfs, overlayfs, and loop modules for a compressed
Phosh rootfs in RAM. It also enables evdev and the uinput module.
[COPR build 11564027](https://copr.fedorainfracloud.org/coprs/build/11564027)
completed this release. On 2026-12-20, Bluejay passed Fedora RAM boot and
USB SSH with this kernel. A Zstd Squashfs mount and a writable overlayfs
test passed in RAM. The uinput device was present. Simpledrm reported a
connected `1080x2400` output. Fedora 45 Phosh `0.57.0` and Phoc `0.57.0`
then ran on `/dev/dri/card0` (`simpledrm`) with atomic DRM and Pixman
software rendering. Screenshots captured the Phosh lock screen, app
overview, and Calculator at `1080x2400`. Virtual keyboard input reached
the app. The test used Squashfs and a writable RAM overlay. It mounted
no phone storage partition. USB SSH stayed available. A normal kernel
reboot returned the phone to GrapheneOS. The 180-second recovery timer
also passed.
The kernel does not yet have a Bluejay touchscreen driver.

Release `7.3-7` enables `CONFIG_POWER_RESET_SYSCON_POWEROFF=y` for the
existing GS101 `syscon-poweroff` Device Tree node. [COPR build 11564360](https://copr.fedorainfracloud.org/coprs/build/11564360)
completed this release. The RAM boot and USB SSH tests passed. The GS101
power-off driver is bound to its Device Tree node. The final power-off
test is pending. Keep the tested `7.3-7` images for recovery.

Linux v7.3 makes `CONFIG_FB_SIMPLE` depend on
`!CONFIG_DRM_SIMPLEDRM`. The two drivers cannot be enabled together.
This build uses `CONFIG_DRM_SIMPLEDRM=y` and DRM framebuffer emulation.
The Phosh test uses DRM directly. USB SSH is the primary debug console.

The next device step is a reviewed Bluejay touchscreen patch. The Nura
ST SPI reference enables firmware update during probe. A RAM test patch
must remove automatic firmware updates and flash interfaces before the
driver is loaded. Keep the verified `7.3-6` USB SSH images for recovery.
GPU acceleration, battery reporting, modem, audio, and suspend still
need separate tests.

The GS101 USB node uses `google,gs101-dwusb3`. The upstream
`CONFIG_USB_DWC3_EXYNOS` driver supports this node. The
`CONFIG_USB_DWC3_GOOGLE` driver supports `google,lga-dwc3` on a later
chip.

Release `7.3-8` adds an experimental Bluejay ST SPI touchscreen module.
It imports the Nura driver through RPM patches. A separate patch blocks
firmware writes and removes diagnostic interfaces. The boot initramfs
does not load the module. COPR build and manual device probe are pending.

Release `7.3-8` did not complete COPR build `11564432`. The ST source
uses the removed legacy GPIO API. Release `7.3-9` disables that module
and tests battery support first. It builds the upstream MAX77759 fuel
gauge as a module. Patch `0008` blocks gauge writes and initialization.
Load this module manually after USB SSH and recovery are active.
GPIO keys are also a module. Squashfs extended attributes are enabled.
The COPR build and device tests for this release are pending.

The user reports that the physical panel still shows the Google logo
on a black background. The captured DRM screenshots show Phosh, but
they do not prove that the panel updates. Treat physical display output
as unresolved. The framebuffer handoff needs a separate test.

Release `7.3-9` also enables `/dev/fb0` support and debugfs. These
interfaces will help compare the DRM buffer with the physical panel.
They do not add a native panel driver or prove visible display output.

COPR build `11564441` completed kernel `7.3-9`. Its Bluejay RAM boot
and USB SSH tests passed. `/dev/fb0` is present. The GS101 power-off
driver is bound. No systemd unit had failed in the initial boot test.
The read-only MAX77759 fuel gauge module probed successfully. It read
98% charge, about 4.26 V, and about 31 degrees C. It reported battery
presence and `Good` health. UPower detected the battery in the Fedora
RAM rootfs. Charging status was `Unknown` in the kernel interface.
Charging control is not verified. Cycle-count units need correction.

The signed `7.3-9` RPM also updated an existing Fedora RAM rootfs from
`7.3-7`. The test did not replace the full rootfs image or write a phone
partition. Module removal is disabled in the `7.3-9` configuration.
The physical panel still shows the Google logo. A host camera confirmed
this while USB SSH and the Fedora desktop service were active.

Release `7.3-10` corrects the MAX77759 M5 cycle-register units and enables
module removal. It also tests framebuffer address `0xf9fe0000` from the
bootloader command line. That address is a hypothesis. COPR and device
tests are pending. Keep the verified `7.3-9` images for recovery.
The cycle conversion does not recover a saved history offset.

COPR build `11564684` completed kernel `7.3-10`. RAM boot, USB SSH,
Phosh, and the signed kernel RPM update passed. The read-only gauge
module could be removed and loaded again. It read 99% charge, about
4.26 V, about 32 degrees C, and 79 converted register cycles.
The installed GrapheneOS gauge reported 734 cycles. Its saved rollover
offset accounts for the difference. The physical panel still showed
the Google logo with framebuffer address `0xf9fe0000`.

Release `7.3-11` returns to the previous framebuffer address. It adds
read-only battery EEPROM access for the cycle-history offset. It also
limits gauge properties to supported measurements and saves the
bootloader Device Tree for display tests. COPR and device tests are
pending. Keep the verified `7.3-9` images for recovery.


Release `7.3-12` links the gauge to the existing TCPM USB power supply
for status calculation. It also ports the ST SPI module to managed GPIO
descriptors. The module keeps firmware writes disabled. COPR and manual
device tests are pending. The boot initramfs does not load this module.


Release `7.3-13` omits unused ST firmware tables in the RAM driver. It
also uses the Google M5 register choice for nominal full capacity.
COPR and device tests are pending. Gauge and EEPROM writes remain
blocked. Touchscreen firmware writes remain blocked.


Kernel `7.3-12` did not complete COPR build `11564746`. The ST cleanup
code referenced a debugfs field that the RAM safety patch disables.
Kernel `7.3-14` adds the matching cleanup guard. Build `11564778` was
cancelled because it contained the same error. Source build `11564710`
was cancelled after it remained in the source stage. Kernel `7.3-14`
contains its battery work. COPR and device tests are pending.
