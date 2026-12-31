# GDC power test

The driver RPM keeps automatic loading disabled. Runtime 49 owns the
protected startup service. It loads the checked module and releases the
unused consumer reference after CPU, charge, audio, and camera setup.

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
Do not use it with a native GDC consumer. Six controlled cycles pass.
Both native cameras capture three buffers while GDC is off. A ten-minute
RTC cycle passes on signed kernel 21. Timekeeping is suspended for
597.980 of 599.723 seconds. GDC is off after wake, and context restoration
passes. The genpd resume path powers GDC on once, then turns it off again.
The first test rejected that expected count change. Its RTC and hardware
checks passed. USB stays connected, so power saving is not measured.

Runtime checks the installed kernel, driver RPM, loaded module build
note, and protection services before it releases the reference. A failed
release restores the active reference. A repeated start leaves an
already-off domain off. The driver performs no unrequested power-off
before the runtime request.

Sources:

- `drivers/soc/google/cal-if/gs101/flexpmu_cal_local_gs101.h`
- `drivers/soc/google/cal-if/pmucal_local.c`
- `drivers/soc/google/cal-if/pmucal_rae.c`
- `drivers/soc/google/exynos-pd_el3.c`
- `include/soc/google/exynos-el3_mon.h`
- `arch/arm64/boot/dts/google/gs101-pm-domains.dtsi`

The source and derived register table use GPL-2.0-only. The original
source notices remain in the downloaded source files under `/tmp/`.
