# GDC power test

This is a local test candidate. It is not part of image startup.

The test uses the Google GS101 PMUCAL GDC table at revision
`204078758737776959ecc85c527a00fd2cabb62f`. The table has 43 save and
restore entries. Diagnostic read entries are excluded. The Google
`android-16.0.0_r0.9` power-domain device tree defines the secure-state
address. GDC has no parent domain in that device tree.

The provider claims three named TOP clocks and both register regions.
It starts with an active consumer reference. A manual runtime-PM request
can release that reference. The framework then saves context, calls the
public secure-state function, requests power-off, and checks status.
Power-on restores secure state and all saved registers. Error paths
try to restore the powered state. Each status wait has a 20 ms limit.

The module has no removal function. Keep it until a normal reboot.
Do not use it with a native GDC consumer. Test context restoration,
camera capture, display, and RTC wake before enabling automatic startup.
Six controlled cycles pass. Both native cameras capture three buffers
while GDC is off. The ten-minute RTC test is in progress. No power saving
has been measured.

Sources:

- `drivers/soc/google/cal-if/gs101/flexpmu_cal_local_gs101.h`
- `drivers/soc/google/cal-if/pmucal_local.c`
- `drivers/soc/google/cal-if/pmucal_rae.c`
- `drivers/soc/google/exynos-pd_el3.c`
- `include/soc/google/exynos-el3_mon.h`
- `arch/arm64/boot/dts/google/gs101-pm-domains.dtsi`

The source and derived register table use GPL-2.0-only. The original
source notices remain in the downloaded source files under `/tmp/`.
