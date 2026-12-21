# Bluejay kernel and development RPMs

Linux 7.3 is the base. Kernel release 35 is the verified RAM test kernel.
The spec builds the kernel, modules, Bluejay DTB, and exact development
files. Initial framebuffer and USB gadget options are in `bluejay_defconfig`.
Downstream code enters only through separate RPM Patch sources.

## Current result

Kernel 33 is the installed recovery fallback. Both installed image
readbacks and a normal reboot pass. Kernel 35 RAM tests pass signed audio,
protected amplifiers, microphone capture, desktop audio, and CPU cooling.
The user confirmed a short speaker test at 60 percent volume. Protected
audio starts automatically on kernels 33 and 35. The sink starts muted.
CPU cooling starts automatically on kernel 35 at minimum frequency.
Real hot-trip protection remains untested.

Kernel 36 adds DSI, backlight, DRM scheduler, Panfrost, and software thermal
emulation interfaces. It includes the standard DRM Bluejay panel port.
Native panel compilation and Kconfig checks pass. Full kernel linking,
DSI host integration, display power, visible output, and GPU operation
still need tests. Keep simpledrm and use RAM boot. Do not flash partitions.

## Patch list

| Patch | Change |
| --- | --- |
| [1](0001-dt-bindings-add-bluejay.patch) | dt-bindings: arm: google: Add Pixel 6a (bluejay) |
| [2](0002-dts-add-bluejay.patch) | arm64: dts: exynos: google: Add Pixel 6a (bluejay) |
| [3](0003-dts-add-bluejay-ramoops.patch) | arm64: dts: exynos: Add the Bluejay ramoops region |
| [4](0004-arm64-use-fedora-bluejay-dtb-after-stock-handoff.patch) | arm64: Use the Fedora Bluejay DTB after stock bootloader setup |
| [5](0005-input-add-bluejay-st-spi-driver.patch) | input: Add the Nura ST SPI driver for Bluejay |
| [6](0006-input-disable-st-firmware-writes.patch) | input: Keep the ST driver safe for RAM tests |
| [7](0007-dts-add-bluejay-st-spi-touchscreen.patch) | arm64: dts: Add the Bluejay ST SPI touchscreen |
| [8](0008-power-read-max77759-state-in-ram-tests.patch) | power: Read the existing MAX77759 gauge state in RAM tests |
| [9](0009-power-convert-max77759-cycle-units.patch) | power: Convert MAX77759 cycle units |
| [11](0011-power-read-bluejay-battery-cycle-history.patch) | power: Read the Bluejay battery cycle rollover from EEPROM |
| [12](0012-power-limit-max77759-read-only-properties.patch) | power: Limit the read-only MAX77759 property list |
| [13](0013-arm64-save-bluejay-bootloader-device-tree.patch) | arm64: Save the Bluejay bootloader Device Tree for display tests |
| [14](0014-dts-link-bluejay-gauge-to-usb-power.patch) | arm64: dts: Link the Bluejay gauge to the USB power source |
| [15](0015-input-port-bluejay-st-spi-gpio-api.patch) | input: Use GPIO descriptors for the Bluejay ST SPI driver |
| [16](0016-input-omit-st-ram-firmware-tables.patch) | input: Omit firmware table parsing in the ST RAM test |
| [17](0017-power-read-max77759-nominal-full-capacity.patch) | power: Read M5 nominal full capacity for battery reporting |
| [18](0018-input-guard-disabled-st-debugfs-cleanup.patch) | input: Guard ST debugfs cleanup when the interface is disabled |
| [19](0019-drm-test-bluejay-bootloader-frame-trigger.patch) | drm: Add an optional Bluejay bootloader frame trigger test |
| [20](0020-input-fix-st-class-cleanup-for-reload.patch) | input: Fix ST class cleanup for module reload |
| [21](0021-drm-restore-bluejay-frame-trigger-on-restart.patch) | drm: Restore the Bluejay frame trigger before restart |
| [22](0022-power-add-max77759-charge-inhibit.patch) | power: supply: Add MAX77759 charge inhibit control |
| [23](0023-thermal-add-bluejay-acpm-monitor.patch) | thermal: Add an optional Bluejay ACPM temperature monitor |
| [24](0024-power-fix-max77759-voltage-report-units.patch) | power: Report MAX77759 charge voltage in microvolts |
| [25](0025-pci-add-manual-gs101-port1-test.patch) | pci: Add a manual GS101 port 1 bring-up test |
| [27](0027-bluetooth-add-manual-bluejay-uart-test.patch) | bluetooth: Add a manual Bluejay UART test |
| [29](0029-bluetooth-defer-first-bcm4389-baud-update.patch) | bluetooth: Defer the first BCM4389 baud update |
| [30](0030-nfc-add-manual-bluejay-direct-nci-test.patch) | nfc: Add a manual Bluejay direct NCI transport test |
| [59](0059-clk-correct-gs101-apm-selector-fields.patch) | clk: Correct the GS101 APM clock selector fields |
| [60](0060-bluetooth-add-bcm4389-uart-firmware-transfer.patch) | Bluetooth: Add BCM4389C1 UART firmware transfer |
| [61](0061-arm64-preserve-bluejay-radio-address-properties.patch) | arm64: Preserve Bluejay bootloader radio address properties |

Patch 5 imports ST SPI source from Nura Linux at
`e8f42849a581ea8e915ad0f10c25951e696dc6b5`. Later patches disable touch
firmware writes and port GPIO and cleanup APIs. Nura is a hardware
reference. It is not the base OS.

Patch 25 uses Google GS101 PCIe setup from
`204078758737776959ecc85c527a00fd2cabb62f`. Patches 59 and 60 use verified
Google clock fields and selected Pixel 6 BCM4389C1 UART changes.
Patch 61 preserves only bounded provisioned radio address properties.
No device address is stored in public source.

Release 36 removes patches 26, 28, and 31 and the brcmfmac comparison
configuration. Wi-Fi uses the separate tested vendor release 6 package.
Historical kernel 32 and 35 artifacts remain available.

Patches 83 and 84 import the pinned Google Bluejay panel and adapt it to
the standard Linux DRM panel API. The 19 initialization commands and
128-byte DSC PPS match the stock source. Patch 85 adds the module build
option. This port has only the stock 60 Hz SDR mode. It needs a supported
DSI host, verified display power, and the correct physical panel.
No display or GPU node is added to the Bluejay Device Tree.

Source:
https://android.googlesource.com/kernel/devices/google/bluejay/+/4dfaec9d2702c67a33093e2bf8cab0c9dd9db075/display/panel-samsung-s6e3fc3_6a.c

Sources:

- https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-7.3.tar.xz
- https://gitlab.nura.eco/nura/linux/-/tree/e8f42849a581ea8e915ad0f10c25951e696dc6b5/drivers/input/touchscreen/fts_spi
- https://android.googlesource.com/kernel/google-modules/soc/gs/+/204078758737776959ecc85c527a00fd2cabb62f/
- https://github.com/Rocho-EL-Locho/linux-gs101/tree/6128a6d38e88848ea4b3d9ce2ece221c9b46de50

## Build

```sh
make build package=kernel-pixel6a jobs=4
```

Public COPR uses `--subdir drivers/kernel-pixel6a` and
`--spec kernel-pixel6a.spec`. See [release commands](../../README.md).

## License

The spec is `MIT`. Linux kernel code patches use `GPL-2.0-only`.
Preserve every imported license and copyright header. Newly authored
Device Tree files may use `GPL-2.0-only OR MIT`. Existing imported
GPL-only Device Tree files remain GPL-only. Firmware is a private input
and is excluded from this repository's open-source license.

## Audio transport RAM build

Release 33 enables Virtio core, Virtio ring, Exynos IOMMU, and Device Tree
overlays. It keeps the tested hardware source unchanged. Kernel 33 is now the installed recovery fallback.
Use RAM boot for further driver tests. Exact driver
RPMs must match release 33. Keep the tested Wi-Fi release 6 source.

## Kernel 34 CPU thermal test

Patches 78 and 79 import the pinned Pixel 6 ACPM temperature driver and
adapt it to the public Linux thermal APIs. The polled driver keeps firmware
thresholds, interrupts, and calibration unchanged. Kernel 33 native tests
pass three CPU zones, stock passive and hot trips, and complete removal.

Kernel 34 adds CPU frequency and CPU cooling support. Its default governor
is powersave. Keep `cpufreq_dt` blacklisted during test setup. Register the
verified thermal zones and cooling maps before a manual driver load.
Use timed recovery and RAM boot. Frequency control and cooling still need
a kernel 34 hardware test. Wi-Fi continues with the release 6 source.

Reference:
https://github.com/Rocho-EL-Locho/linux-gs101/blob/6128a6d38e88848ea4b3d9ce2ece221c9b46de50/drivers/thermal/samsung/gs101-acpm-tmu.c

Stock trip data:
https://android.googlesource.com/kernel/devices/google/gs101/+/refs/tags/android-16.0.0_r0.9/dts/gs101.dtsi

## Kernel 35 CPU frequency correction

Kernel 34 RAM boot and polled thermal zone tests pass. It lacks the
cpufreq_dt module because its configuration used CPU_FREQ_DT instead of
CPUFREQ_DT. Release 35 corrects CPUFREQ_DT and CPUFREQ_DT_PLATDEV. The RPM
build checks these settings, PM_OPP, CPU thermal support, and the
powersave governor before compilation. Signed cold RAM boot, native
thermal helper build, three thermal zones, CPU cooling maps, maximum
cooling states, and minimum frequency limits pass. A ten-second load
passes at 300, 400, and 500 MHz. CPU temperatures stay near 41 to 42 C.
Real hot-trip protection and suspend remain untested.
Keep cpufreq_dt blacklisted until verified thermal zones and maps are
ready. Do not apply heat stress before cooling limits pass.

## Kernel 36 display and cooling interfaces

The standard DRM panel source compiles on the phone with exact kernel 35
files. Kernel 35 cannot link it because DSI and backlight exports are
absent. Release 36 supplies these interfaces and checks the resolved
configuration before compilation. It builds the DRM scheduler and
Panfrost as modules. Mali-G78 model and GS101 power support remain pending.
Software thermal emulation permits a governor response test without
physical heat stress. It does not prove real hot-trip protection.

Keep the signed release 6 Wi-Fi source. New external modules need exact
kernel 36 development files. Keep kernel 33 recovery packages installed.

Signed release 36 build 11571046 passes. Two cold RAM boots pass automatic
protected audio and CPU cooling. Three software thermal response tests
and unbound panel and GPU module tests pass. The private G78 model port
compiles and links with exact development files. Native display output,
GPU power, Mesa rendering, and real hot-trip protection remain pending.

## Kernel 37 adaptive CPU control

Release 37 enables schedutil and checks the resolved governor settings.
It checks a five-second thermal emergency delay. Public signed build
11571425, exact driver builds, and cold RAM boots pass. The private CPU
guard uses stock caps below 1500 MHz. Three warm-temperature software
responses, a two-minute load, and a frozen guard watchdog pass. Maximum
CPU temperature is 57 C. The Linux critical software event returns to
installed kernel 33. A later cold RAM boot restores the shutdown policy.

These tests qualify the bounded adaptive caps. Full stock maximum clocks,
real overheat shutdown, physical power off, and suspend remain untested.
Use release 7.1 Wi-Fi for current RAM tests. Keep release 6 RPMs for fallback.
Keep kernel 33 installed recovery. Do not flash partitions in this work.
