# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global upstream_version 7.3
%global kver %{version}-pixel6a%{?dist}.%{_arch}

Name:           kernel-pixel6a
Version:        7.3.0
Release:        25%{?dist}
Summary:        Linux kernel and Device Tree for Google Pixel 6a
License:        GPL-2.0-only
URL:            https://www.kernel.org/
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{upstream_version}.tar.xz
Source1:        bluejay_defconfig
Source2:        export-kernel-devel.sh
Source3:        test-ufs-pm.py
Source4:        test-ufs-vcc.py
Source5:        test-ufs-system-sleep.py
Source6:        test-ufs-link-restart.py
Source7:        test-cpuidle-wfi.py
Source8:        test-spi-polling.py
Source9:        test-camera-lifetime.py
Source10:       test-cpu-preparation.py
Source11:       test-cpd.py
Source12:       test-acpm-residency.c
Source13:       test-acpm-ipc.c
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
Patch106:       0106-pinctrl-samsung-read-gpio-direction.patch
Patch107:       0107-clk-add-gs101-hsi1-modem-resources.patch
Patch109:       0109-pcie-place-modem-controller-on-root-bus.patch
Patch110:       0110-ufs-keep-gs101-device-state-in-hibern8.patch
Patch111:       0111-ufs-retain-gs101-phy-in-hibern8.patch
Patch112:       0112-pm-enable-dynamic-wake-diagnostics.patch
Patch113:       0113-ufs-write-phy-settings-before-clock-stop.patch
Patch114:       0114-phy-end-gs101-pre-power-table.patch
Patch115:       0115-ufs-enable-gs101-reference-clock-stop.patch
Patch116:       0116-ufs-wait-for-gs101-vcc-supply.patch
Patch117:       0117-ufs-use-stock-gs101-system-sleep.patch
Patch118:       0118-ufs-restart-gs101-phy-with-link.patch
Patch119:       0119-ufs-balance-phy-init-after-link-off.patch
Patch120:       0120-cpuidle-wait-after-gs101-sleep-failure.patch
Patch121:       0121-media-imx355-accept-gs101-oscillator.patch
Patch122:       0122-dts-add-bluejay-camera-io-supply.patch
Patch123:       0123-spi-respect-polling-for-pio-transfers.patch
Patch124:       0124-media-retain-sensor-state-until-final-subdev-close.patch
Patch125:       0125-pm-prepare-gs101-cpus-for-s2idle.patch
Patch126:       0126-dts-add-bluejay-wlan-ia-resources.patch
Patch127:       0127-pm-add-checked-gs101-cluster-power-down.patch
Patch128:       0128-firmware-add-bounded-gs101-residency-reader.patch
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
BuildRequires:  python3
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
%autosetup -n linux-%{upstream_version} -p1
cp %{SOURCE1} arch/arm64/configs/bluejay_defconfig

%build
export KBUILD_BUILD_USER=fedora KBUILD_BUILD_HOST=build
export KBUILD_BUILD_TIMESTAMP="$(date -u -d "@${SOURCE_DATE_EPOCH:-0}")"
export KBUILD_BUILD_VERSION=1
make ARCH=arm64 LLVM=1 LOCALVERSION="%{?dist}.%{_arch}" bluejay_defconfig
for setting in CPU_IDLE CPU_IDLE_MULTIPLE_DRIVERS DT_IDLE_STATES ARM_PSCI_CPUIDLE CPU_IDLE_GOV_MENU TICK_ONESHOT NO_HZ_COMMON NO_HZ_IDLE RTC_CLASS RTC_INTF_DEV RTC_INTF_SYSFS MEDIA_CAMERA_SUPPORT MEDIA_CONTROLLER VIDEO_V4L2_SUBDEV_API VIDEO_CAMERA_SENSOR DMABUF_HEAPS GPIO_PIXEL6A_NATIVE_INTERFACES GPIO_REGMAP CMA DMA_CMA CMA_DEBUGFS DRM_PIXEL6A_NATIVE_INTERFACES DRM_GEM_DMA_HELPER DRM_BRIDGE_CONNECTOR DRM_DISPLAY_HELPER DRM_MIPI_DSI BACKLIGHT_CLASS_DEVICE THERMAL_EMULATION CPU_FREQ CPUFREQ_DT_PLATDEV PM_OPP CPU_THERMAL THERMAL_OF CPU_FREQ_DEFAULT_GOV_SCHEDUTIL CPU_FREQ_GOV_SCHEDUTIL EXYNOS_IOMMU OF_OVERLAY DYNAMIC_DEBUG SOUND SERIAL_DEV_BUS BT_HCIUART_SERDEV BT_HCIUART_BCM MAGIC_SYSRQ WATCHDOG_SYSFS NVMEM NVMEM_SYSFS NVMEM_REBOOT_MODE MODULE_UNLOAD ARM64_4K_PAGES ARM64_VA_BITS_48 ARM64_PA_BITS_48 INPUT_EVDEV SPI_S3C64XX INPUT_TOUCHSCREEN SQUASHFS_XATTR SQUASHFS_XZ SQUASHFS_ZSTD DRM_SIMPLEDRM FB_DEVICE DEBUG_FS USB_GADGET USB_CONFIGFS USB_CONFIGFS_ECM USB_CONFIGFS_RNDIS USB_DWC3_EXYNOS TYPEC_TCPCI_MAXIM S3C2410_WATCHDOG POWER_RESET_SYSCON POWER_RESET_SYSCON_POWEROFF SYSCON_REBOOT_MODE PSTORE PSTORE_CONSOLE PSTORE_PMSG PSTORE_RAM SECURITY_SELINUX RD_LZ4; do
    grep -qx "CONFIG_${setting}=y" .config || { echo "Set CONFIG_${setting}=y."; exit 1; }
done
grep -qx 'CONFIG_THERMAL_EMERGENCY_POWEROFF_DELAY_MS=5000' .config
grep -qx 'CONFIG_CMA_SIZE_MBYTES=128' .config
grep -qx '# CONFIG_ARM_PSCI_CPUIDLE_DOMAIN is not set' .config
grep -qx 'CONFIG_USB_ETH=m' .config
for setting in RTC_HCTOSYS RTC_SYSTOHC RTC_INTF_DEV_UIE_EMUL; do
    grep -qx "# CONFIG_${setting} is not set" .config
done
for setting in WWAN VIDEO_PIXEL6A_NATIVE_INTERFACES VIDEOBUF2_CORE VIDEOBUF2_V4L2 VIDEOBUF2_MEMOPS VIDEOBUF2_DMA_CONTIG VIDEOBUF2_VMALLOC MEDIA_SUPPORT VIDEO_DEV VIDEO_IMX355 V4L2_FWNODE DMABUF_HEAPS_SYSTEM DMABUF_HEAPS_CMA REGULATOR_SLG51000 DRM_PANEL_SAMSUNG_S6E3FC3_6A DRM_SCHED DRM_PANFROST CPUFREQ_DT PIXEL6A_ACPM_THERMAL VIRTIO VIRTIO_MMIO NFC NFC_NCI NFC_PIXEL6A_ST21NFC PIXEL6A_NFC_TEST SND_SEQUENCER PIXEL6A_BT_TEST PCIE_GS101_TEST CFG80211 BT BT_HCIUART SND SND_SOC PIXEL6A_TMU_MONITOR SQUASHFS OVERLAY_FS BLK_DEV_LOOP INPUT_UINPUT BATTERY_MAX17042 KEYBOARD_GPIO EEPROM_AT24 TOUCHSCREEN_ST_FTS_V521_SPI DRM_PIXEL6A_DISPLAY_HANDOFF; do
    grep -qx "CONFIG_${setting}=m" .config || { echo "Set CONFIG_${setting}=m."; exit 1; }
done
test "$(make -s ARCH=arm64 LLVM=1 LOCALVERSION="%{?dist}.%{_arch}" kernelrelease)" = "%{kver}"
make ARCH=arm64 LLVM=1 LOCALVERSION="%{?dist}.%{_arch}" exynos/google/gs101-bluejay.dtb
dtb=arch/arm64/boot/dts/exynos/google/gs101-bluejay.dtb
# Check resource lengths before a hardware probe.
test "$(fdtget -t x "$dtb" /pcie@14520000 reg)" = "0 14520000 2000 0 14550000 2000 0 14540000 1000 0 14800000 301000 0 60ffe000 2000 0 14500000 1000"
test "$(fdtget "$dtb" /pcie@14520000 reg-names)" = "elbi phy pcs dbi config ia"
test "$(fdtget "$dtb" /pcie@14520000 clock-names)" = "dbi mstr slv apb udbg pcs phy ref uasc-dbi uasc-dbi-pclk uasc-slv uasc-slv-pclk sysreg ia-aclk ia-pclk ia"
fdtget -t x "$dtb" /pcie@14520000 clocks | awk 'NF == 32 && $(NF-4) == "7" && $(NF-2) == "8" && $NF == "1e" { good=1 } END { exit !good }'
test "$(fdtget -t x "$dtb" /pcie@14520000 interrupts)" = "0 1fe 4 0"
test "$(fdtget "$dtb" /soc@0/clock-controller@11800000 compatible)" = "google,gs101-cmu-hsi1"
test "$(fdtget "$dtb" /pcie@11920000 status)" = "disabled"
test "$(fdtget -t x "$dtb" /pcie@11920000 ranges)" = "82000000 0 40000000 0 40000000 0 ff0000"
test "$(fdtget -t x "$dtb" /pcie@11920000 reg)" = "0 11920000 2000 0 11950000 2000 0 11940000 1000 0 11c00000 301000 0 40ffe000 2000 0 11900000 1000"
test "$(fdtget -t x "$dtb" /reserved-memory/modem-memory@f0000000 reg)" = "0 f0000000 800000"
test "$(fdtget "$dtb" /soc@0/usi@109600c0 status)" = "disabled"
test "$(fdtget "$dtb" /soc@0/usi@109600c0/i2c@10960000/nfc@8 compatible)" = "pixel6a,st21nfc-test"
test "$(fdtget -t x "$dtb" /soc@0/usi@109600c0/i2c@10960000/nfc@8 interrupts)" = "0 4"
# Check the manual camera I/O supply. Keep it off at boot.
camera_io=/firmware/power-management/pmic-2/regulators/ldo15s
test "$(fdtget "$dtb" "$camera_io" regulator-name)" = "ldo15s"
test "$(fdtget "$dtb" "$camera_io" regulator-min-microvolt)" = "1800000"
test "$(fdtget "$dtb" "$camera_io" regulator-max-microvolt)" = "1800000"
! fdtget -p "$dtb" "$camera_io" | grep -qx 'regulator-always-on'
! fdtget -p "$dtb" "$camera_io" | grep -qx 'regulator-boot-on'
%make_build ARCH=arm64 LLVM=1 LOCALVERSION="%{?dist}.%{_arch}" Image.lz4 modules exynos/google/gs101-bluejay.dtb

%install
make ARCH=arm64 LLVM=1 LOCALVERSION="%{?dist}.%{_arch}" INSTALL_MOD_PATH=%{buildroot}%{_prefix} INSTALL_MOD_STRIP=1 modules_install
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
python3 %{SOURCE3} "$PWD"
python3 %{SOURCE4} "$PWD"
python3 %{SOURCE5} "$PWD"
python3 %{SOURCE6} "$PWD"
python3 %{SOURCE7} "$PWD"
python3 %{SOURCE8} "$PWD"
python3 %{SOURCE9} drivers/media/i2c imx355
python3 %{SOURCE10} "$PWD"
python3 %{SOURCE11} "$PWD"
clang -std=c11 -O2 -UNDEBUG -Wall -Wextra -Werror -Idrivers/firmware/samsung %{SOURCE12} -o test-acpm-residency
./test-acpm-residency
clang -std=c11 -O2 -UNDEBUG -Wall -Wextra -Werror -Wno-unused-parameter -Idrivers/firmware/samsung %{SOURCE13} -o test-acpm-ipc
./test-acpm-ipc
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

%posttrans
# Rebuild the index after all kernel and external module RPM changes.
/usr/sbin/depmod -a "%{kver}"

%files
%license COPYING
%{_prefix}/lib/modules/%{kver}/
%exclude %{_prefix}/lib/modules/%{kver}/build

%files devel
%license COPYING
%{_usrsrc}/kernels/%{kver}/
%{_prefix}/lib/modules/%{kver}/build

%changelog
* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-25
- Keep failed ACPM channel snapshots separate from valid results.
- Test invalid and valid channels in one read.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-24
- Add default-off read-only GS101 firmware and queue diagnostics.
- Use the current ACPM owner and bounded snapshots.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-23
- Add checked cluster power-down for the Bluejay middle and big CPUs.
- Test shared entry, current deadlines, PMU errors, and CPU restoration.

* Thu Dec 31 2026 Pixel 6a maintainers <noreply@github.com> - 7.3.0-22
- Add tested WLAN I/A resources and clocks.
- Keep the guarded L1 switch off by default.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-21
- Prepare GS101 CPUs during suspend-to-idle.
- Keep full system sleep and reboot behavior unchanged.
- Check repeated sleep, wake, reboot, and hotplug paths.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-20
- Keep IMX355 state until the driver and its subdevice files release it.
- Clear the V4L2 device node before the final release callback.
- Check both lifetime release orders and failed probe cleanup.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-19
- Accept the GS101 24.576 MHz oscillator in the IMX355 driver.
- Define the stock Bluejay 1.8 V camera I/O supply.
- Keep PIO transfers in polling mode when DMA channels are absent.
- Keep shared PLL rates and camera startup policy unchanged.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-18
- Enable PSCI CPU idle with the tested GS101 sleep fallback.
- Wait after a failed sleep entry and count it as rejected.
- Check callback errors, CPU context balance, and machine selection.

* Tue Dec 29 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-17
- Enable idle tick suppression. Keep CPU idle disabled.
- Check the three resolved tick options during the RPM build.

* Mon Dec 28 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-16
- Balance PHY initialization after full link-off sleep.
- Test repeated link restarts and initialization cleanup.

* Mon Dec 28 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-15
- Restart the GS101 PHY during full link initialization after sleep.
- Return PHY errors and set the connection idle before peer updates.

* Mon Dec 28 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-14
- Use the stock GS101 full storage power-off mode for system sleep.
- Keep runtime idle unchanged and test full link restart selection.

* Mon Dec 28 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-13
- Add the GS101 VCC supply delay and core power-state tests.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-12
- Enable the GS101 device reference-clock stop control.
- Add dynamic Hibern8 clock and reset diagnostics.
- Test GS101 and other SoC clock masks.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-11
- Write Hibern8 PHY settings before stopping clocks.
- End the GS101 pre-power PHY table.
- Check UFS state, PHY clock order, and table bounds.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-10
- Keep GS101 PHY state in Hibern8.
- Enable wake messages through dynamic debug.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-9
- Keep UFS device state during Hibern8 suspend.
- Assert device reset only when the link is off.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-8
- Map modem PCIe resources through the root bus.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-7
- Keep modem GPIO direction reads out of automatic startup.
- Retain the HSI1 and CP memory resources for separate RAM tests.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-6
- Add the HSI1 clock provider and disabled modem PCIe channel 0.
- Add named CP memory nodes and retain inherited physical reservations.
- Enable the WWAN framework for the next manual modem tests.
- Read the checked modem GPIO directions with HSI1 clock support.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-5
- Enable the RTC class for manual read-only device tests.
- Keep automatic clock reads, time writes, and update IRQ emulation disabled.
* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-4
- Add GPA6 GPIO direction reads for the manual GNSS host request check.
- Keep the GSA bank excluded and retain the stable kernel ABI.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-3
- Read direction only from GS101 PERIC GPIO banks.
- Rebuild the module index after a kernel RPM upgrade.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-2
- Read Samsung GPIO direction for manual vibration and GNSS tests.

* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
