# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global kver %{version}.0-pixel6a.%{release}.%{_arch}

Name:           kernel-pixel6a
Version:        7.3
Release:        51%{?dist}
Summary:        Linux kernel and Device Tree for Google Pixel 6a
License:        GPL-2.0-only
URL:            https://www.kernel.org/
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{version}.tar.xz
Source1:        bluejay_defconfig
Source2:        export-kernel-devel.sh
Patch1:         0001-dt-bindings-add-bluejay.patch
Patch2:         0002-dts-add-bluejay.patch
Patch3:         0003-dts-add-bluejay-ramoops.patch
Patch4:         0004-arm64-use-fedora-bluejay-dtb-after-stock-handoff.patch
Patch5:         0005-input-add-bluejay-st-spi-driver.patch
Patch6:         0006-input-disable-st-firmware-writes.patch
Patch7:         0007-dts-add-bluejay-st-spi-touchscreen.patch
Patch8:         0008-power-read-max77759-state-in-ram-tests.patch
Patch9:         0009-power-convert-max77759-cycle-units.patch
Patch11:        0011-power-read-bluejay-battery-cycle-history.patch
Patch12:        0012-power-limit-max77759-read-only-properties.patch
Patch13:        0013-arm64-save-bluejay-bootloader-device-tree.patch
Patch14:        0014-dts-link-bluejay-gauge-to-usb-power.patch
Patch15:        0015-input-port-bluejay-st-spi-gpio-api.patch
Patch16:        0016-input-omit-st-ram-firmware-tables.patch
Patch17:        0017-power-read-max77759-nominal-full-capacity.patch
Patch18:        0018-input-guard-disabled-st-debugfs-cleanup.patch
Patch19:        0019-drm-test-bluejay-bootloader-frame-trigger.patch
Patch20:        0020-input-fix-st-class-cleanup-for-reload.patch
Patch21:        0021-drm-restore-bluejay-frame-trigger-on-restart.patch
Patch22:        0022-power-add-max77759-charge-inhibit.patch
Patch23:        0023-thermal-add-bluejay-acpm-monitor.patch
Patch24:        0024-power-fix-max77759-voltage-report-units.patch
Patch25:        0025-pci-add-manual-gs101-port1-test.patch
Patch27:        0027-bluetooth-add-manual-bluejay-uart-test.patch
Patch29:        0029-bluetooth-defer-first-bcm4389-baud-update.patch
Patch30:        0030-nfc-add-manual-bluejay-direct-nci-test.patch
Patch59:        0059-clk-correct-gs101-apm-selector-fields.patch
Patch60:        0060-bluetooth-add-bcm4389-uart-firmware-transfer.patch
Patch61:        0061-arm64-preserve-bluejay-radio-address-properties.patch
Patch78:        0078-thermal-import-pixel6-acpm-driver.patch
Patch79:        0079-thermal-use-polled-bluejay-cpu-zones.patch
Patch83:        0083-panel-import-bluejay-s6e3fc3-source.patch
Patch84:        0084-panel-use-standard-linux-drm-api.patch
Patch85:        0085-panel-add-bluejay-build-option.patch
Patch86:        0086-drm-select-pixel6a-native-interfaces.patch
Patch104:       0104-gpio-select-pixel6a-native-interfaces.patch
Patch105:       0105-media-select-native-camera-dma-interfaces.patch
ExclusiveArch:  aarch64

BuildRequires:  dtc
BuildRequires:  openssl-devel
BuildRequires:  gcc
BuildRequires:  make
BuildRequires:  clang
BuildRequires:  lld
BuildRequires:  llvm
BuildRequires:  bc
BuildRequires:  bison
BuildRequires:  flex
BuildRequires:  m4
BuildRequires:  perl-interpreter
BuildRequires:  lz4
BuildRequires:  kmod
Requires:       kmod
Provides:       kernel-pixel6a-uname-r = %{kver}

%description
The arm64 Linux kernel, modules, and Device Tree for the Google Pixel 6a.

%package devel
Summary:        Module build files for the exact Pixel 6a kernel
Requires:       make
Requires:       perl-interpreter
Provides:       kernel-pixel6a-devel-uname-r = %{kver}

%description devel
The completed configuration, generated headers, module symbols, and
Kbuild tools for %{kver}. Use these files to build external driver RPMs
for this exact kernel. The package does not rebuild the full kernel.

%prep
%autosetup -n linux-%{version} -p1
cp %{SOURCE1} arch/arm64/configs/bluejay_defconfig

%build
export KBUILD_BUILD_USER=fedora KBUILD_BUILD_HOST=build
export KBUILD_BUILD_TIMESTAMP="$(date -u -d "@${SOURCE_DATE_EPOCH:-0}")"
export KBUILD_BUILD_VERSION=1
make ARCH=arm64 LLVM=1 LOCALVERSION=".%{release}.%{_arch}" bluejay_defconfig
for setting in MEDIA_CAMERA_SUPPORT MEDIA_CONTROLLER VIDEO_V4L2_SUBDEV_API VIDEO_CAMERA_SENSOR DMABUF_HEAPS GPIO_PIXEL6A_NATIVE_INTERFACES GPIO_REGMAP CMA DMA_CMA CMA_DEBUGFS DRM_PIXEL6A_NATIVE_INTERFACES DRM_GEM_DMA_HELPER DRM_BRIDGE_CONNECTOR DRM_DISPLAY_HELPER DRM_MIPI_DSI BACKLIGHT_CLASS_DEVICE THERMAL_EMULATION CPU_FREQ CPUFREQ_DT_PLATDEV PM_OPP CPU_THERMAL THERMAL_OF CPU_FREQ_DEFAULT_GOV_SCHEDUTIL CPU_FREQ_GOV_SCHEDUTIL EXYNOS_IOMMU OF_OVERLAY DYNAMIC_DEBUG SOUND SERIAL_DEV_BUS BT_HCIUART_SERDEV BT_HCIUART_BCM MAGIC_SYSRQ WATCHDOG_SYSFS NVMEM NVMEM_SYSFS NVMEM_REBOOT_MODE MODULE_UNLOAD ARM64_4K_PAGES ARM64_VA_BITS_48 ARM64_PA_BITS_48 INPUT_EVDEV SPI_S3C64XX INPUT_TOUCHSCREEN SQUASHFS_XATTR SQUASHFS_XZ SQUASHFS_ZSTD DRM_SIMPLEDRM FB_DEVICE DEBUG_FS USB_GADGET USB_CONFIGFS USB_CONFIGFS_ECM USB_CONFIGFS_RNDIS USB_DWC3_EXYNOS TYPEC_TCPCI_MAXIM S3C2410_WATCHDOG POWER_RESET_SYSCON POWER_RESET_SYSCON_POWEROFF SYSCON_REBOOT_MODE PSTORE PSTORE_CONSOLE PSTORE_PMSG PSTORE_RAM SECURITY_SELINUX RD_LZ4; do
    grep -qx "CONFIG_${setting}=y" .config || { echo "Set CONFIG_${setting}=y."; exit 1; }
done
grep -qx 'CONFIG_THERMAL_EMERGENCY_POWEROFF_DELAY_MS=5000' .config
grep -qx 'CONFIG_CMA_SIZE_MBYTES=128' .config
grep -qx '# CONFIG_CPU_IDLE is not set' .config
grep -qx 'CONFIG_USB_ETH=m' .config
for setting in VIDEO_PIXEL6A_NATIVE_INTERFACES VIDEOBUF2_CORE VIDEOBUF2_V4L2 VIDEOBUF2_MEMOPS VIDEOBUF2_DMA_CONTIG VIDEOBUF2_VMALLOC MEDIA_SUPPORT VIDEO_DEV VIDEO_IMX355 V4L2_FWNODE DMABUF_HEAPS_SYSTEM DMABUF_HEAPS_CMA REGULATOR_SLG51000 DRM_PANEL_SAMSUNG_S6E3FC3_6A DRM_SCHED DRM_PANFROST CPUFREQ_DT PIXEL6A_ACPM_THERMAL VIRTIO VIRTIO_MMIO NFC NFC_NCI NFC_PIXEL6A_ST21NFC PIXEL6A_NFC_TEST SND_SEQUENCER PIXEL6A_BT_TEST PCIE_GS101_TEST CFG80211 BT BT_HCIUART SND SND_SOC PIXEL6A_TMU_MONITOR SQUASHFS OVERLAY_FS BLK_DEV_LOOP INPUT_UINPUT BATTERY_MAX17042 KEYBOARD_GPIO EEPROM_AT24 TOUCHSCREEN_ST_FTS_V521_SPI DRM_PIXEL6A_DISPLAY_HANDOFF; do
    grep -qx "CONFIG_${setting}=m" .config || { echo "Set CONFIG_${setting}=m."; exit 1; }
done
test "$(make -s ARCH=arm64 LLVM=1 LOCALVERSION=".%{release}.%{_arch}" kernelrelease)" = "%{kver}"
make ARCH=arm64 LLVM=1 LOCALVERSION=".%{release}.%{_arch}" exynos/google/gs101-bluejay.dtb
dtb=arch/arm64/boot/dts/exynos/google/gs101-bluejay.dtb
# Check resource lengths before a hardware probe.
test "$(fdtget -t x "$dtb" /pcie@14520000 reg)" = "0 14520000 2000 0 14550000 2000 0 14540000 1000 0 14800000 301000 0 60ffe000 2000"
test "$(fdtget -t x "$dtb" /pcie@14520000 interrupts)" = "0 1fe 4 0"
test "$(fdtget "$dtb" /soc@0/usi@109600c0 status)" = "disabled"
test "$(fdtget "$dtb" /soc@0/usi@109600c0/i2c@10960000/nfc@8 compatible)" = "pixel6a,st21nfc-test"
test "$(fdtget -t x "$dtb" /soc@0/usi@109600c0/i2c@10960000/nfc@8 interrupts)" = "0 4"
%make_build ARCH=arm64 LLVM=1 LOCALVERSION=".%{release}.%{_arch}" Image.lz4 modules exynos/google/gs101-bluejay.dtb

%install
make ARCH=arm64 LLVM=1 LOCALVERSION=".%{release}.%{_arch}" INSTALL_MOD_PATH=%{buildroot}%{_prefix} INSTALL_MOD_STRIP=1 modules_install
dir="%{buildroot}%{_prefix}/lib/modules/%{kver}"
unlink "$dir/build"
install -m 0644 arch/arm64/boot/Image "$dir/vmlinuz"
install -m 0644 arch/arm64/boot/Image.lz4 "$dir/Image.lz4"
install -m 0644 .config "$dir/config"
install -D -m 0644 arch/arm64/boot/dts/exynos/google/gs101-bluejay.dtb "$dir/dtb/exynos/google/gs101-bluejay.dtb"
/usr/sbin/depmod -b "%{buildroot}%{_prefix}" "%{kver}"
bash %{SOURCE2} "$PWD" "%{buildroot}%{_usrsrc}/kernels/%{kver}" "%{kver}"
ln -s "%{_usrsrc}/kernels/%{kver}" "$dir/build"

%check
# Build against the packaged files to detect a missing header or tool.
devel="%{buildroot}%{_usrsrc}/kernels/%{kver}"
test "$(make -s -C "$devel" ARCH=arm64 LLVM=1 kernelrelease)" = "%{kver}"
mkdir devel-check
cat > devel-check/Makefile <<'KBUILD'
obj-m := pixel6a_devel_check.o
KBUILD
cat > devel-check/pixel6a_devel_check.c <<'MODULE'
#include <linux/module.h>
static int __init pixel6a_devel_check_init(void) { return 0; }
static void __exit pixel6a_devel_check_exit(void) { }
module_init(pixel6a_devel_check_init);
module_exit(pixel6a_devel_check_exit);
MODULE_LICENSE("GPL");
MODULE
make -C "$devel" ARCH=arm64 LLVM=1 M="$PWD/devel-check" modules
test "$(modinfo -F vermagic devel-check/pixel6a_devel_check.ko | cut -d ' ' -f 1)" = "%{kver}"

%files
%license COPYING
%{_prefix}/lib/modules/%{kver}/
%exclude %{_prefix}/lib/modules/%{kver}/build

%files devel
%license COPYING
%{_usrsrc}/kernels/%{kver}/
%{_prefix}/lib/modules/%{kver}/build

%changelog
* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-51
- Add the selected Videobuf2 DMA interfaces for native camera capture.
- Check each resolved interface before compilation.
- Keep the tested CPU limits, CMA pool, and kernel 33 recovery.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-50
- Add camera media, sensor, DMA heap, and PMIC GPIO interfaces.
- Keep camera hardware nodes disabled until their tests pass.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-40
- Reserve a 128 MB CMA pool for native display DMA.
- Keep CPU idle disabled and hardware nodes separate.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-38
- Add DMA display and bridge connector interfaces for native DRM tests.
- Keep display nodes disabled and kernel 33 recovery installed.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-37
- Enable schedutil for adaptive CPU frequency control.
- Check its resolved configuration before compilation.
- Allow five seconds for orderly thermal shutdown before the emergency action.
- Keep installed kernel 33 recovery and RAM-only driver tests.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-36
- Add the standard DRM panel port with stock Bluejay command and DSC data.
- Build DSI, backlight, DRM scheduler, and Panfrost interfaces for RAM tests.
- Enable software thermal emulation for cooling response tests.
- Remove the brcmfmac comparison path. Keep vendor Wi-Fi release 6.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-35
- Correct the CPUFREQ_DT configuration symbols.
- Check required CPU frequency and cooling settings before compilation.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-34
- Add documented polled ACPM CPU thermal zones.
- Enable CPU frequency and cooling with the powersave governor.
- Require verified thermal trips before a manual frequency driver test.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-33
- Enable Virtio MMIO, core, ring, Exynos IOMMU, and Device Tree overlays.
- Keep the tested hardware source unchanged for audio transport RAM tests.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-32
- Correct the two Google APM clock selector fields.
- Add normal RTS mode and BCM4389C1 UART firmware transfer.
- Preserve only bounded bootloader radio address properties.
- Keep Bluetooth disabled until a timed manual test starts.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-31
- Export the exact release suffix to the Kbuild version script.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-30
- Package the matching kernel development files for driver-only builds.
- Compile an external module against the packaged files in COPR.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-29
- Add a manual Bluejay NFC bus and direct NCI transport test.
- Check the mapped Wi-Fi memory dump limit before reading.
- Keep the NFC bus disabled until USB SSH and timed recovery are ready.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-28
- Use BCM4389 SYSMEM RAM bank fields and check firmware RAM readback.
- Defer the first Bluetooth baud update until HCI initialization.
- Add the ALSA sequencer required by the Fedora module hook.
- Enable optional radio debug messages.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-27
- Use the original GS101 PHY isolation mask.
- Prepare the PHY and controller resets before DesignWare setup.
- Check PHY PLL and offset calibration with bounded waits.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-26
- Match PCIe resources to the GS101 parent address and interrupt cells.
- Check the compiled PCIe resource values before packaging.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-25
- Omit the unverified SYSREG clock-control write in the PCIe test.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-24
- Add the OpenSSL headers required by the kernel build.
- Add a BCM4389 C1 brcmfmac test entry.
- Add a manual Bluetooth USI1 UART test and serdev support.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-23
- Enable the sound menu required by the ALSA modules.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-22
- Add a manual GS101 PCIe port 1 driver test.
- Enable upstream Wi-Fi, Bluetooth, and sound module support.
- Keep automatic PCIe probe disabled during bring-up.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-21
- Report MAX77759 charge voltage in microvolts.
- Keep the hardware voltage setting unchanged.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-20
- Add an optional ACPM CPU temperature monitor.
- Keep firmware thermal controls unchanged.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-19
- Add standard MAX77759 charge inhibit control.
- Keep charging inhibited until Fedora sets a charge policy.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-18
- Enable the upstream NVMEM reboot-mode driver for Pixel recovery.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-17
- Restore the display trigger before restart and power off.
- Add root SysRq recovery and watchdog status files.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-16
- Fix ST class cleanup and errors for module reload.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-15
- Add an optional checked bootloader frame trigger module.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-14
- Guard ST debugfs cleanup when the interface is disabled.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-13
- Omit firmware table parsing in the ST RAM test.
- Report M5 nominal full capacity with the Google register choice.
- Keep gauge and EEPROM access read-only.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-12
- Link the fuel gauge to the USB power supply for status reads.
- Port the ST SPI touchscreen to managed GPIO descriptors.
- Keep gauge, EEPROM, and touchscreen firmware writes disabled.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-11
- Read the battery cycle rollover from a read-only EEPROM cell.
- Limit gauge properties to supported read-only measurements.
- Save the bootloader Device Tree for display tests.
- Return to the previous framebuffer address after the failed test.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-10
- Convert MAX77759 cycle units and enable module removal.
- Test the framebuffer address from the bootloader command line.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-9
- Add a read-only MAX77759 fuel gauge module for RAM tests.
- Enable GPIO keys, framebuffer access, and Squashfs extended attributes.
- Keep the touchscreen module disabled until its GPIO API is ported.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-8
- Add the Bluejay ST SPI touchscreen module for RAM tests.
- Disable firmware writes and diagnostic interfaces in the module.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-7
- Build the GS101 Device Tree power-off driver into the kernel.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-6
- Add compressed RAM rootfs and input support for the Phosh test.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-5
- Use 48-bit addresses and 4 KiB pages for the GS101 boot test.
- Build the GS101 restart driver into the kernel.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-4
- Use the packaged Device Tree after stock bootloader setup.

* Sun Dec 20 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-3
- Keep early kernel console logs in the stock ramoops region.

* Sat Dec 19 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-2
- Build the GS101 watchdog driver into the kernel.

* Sat Dec 19 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-1
- Add the initial Bluejay kernel.
