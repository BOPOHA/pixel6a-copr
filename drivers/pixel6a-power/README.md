# Unused local power domains

The driver RPM contains checked GDC and MCSC genpd providers. It keeps
automatic loading disabled. Runtime 50 owns one protected startup service
for both domains. It loads and verifies both modules before it releases
unused consumer references. No resident process is needed.

Both providers use the Google GS101 PMUCAL tables at revision
`204078758737776959ecc85c527a00fd2cabb62f`. Shared callbacks perform the
power sequence. Each small module defines its own registers, clocks,
complete saved context, and device tree. GDC behavior stays unchanged.

| Domain | Saved registers | TOP clocks | Google parent domain |
| --- | --- | --- | --- |
| GDC | 43 | GDC0, GDC1, SCSC | None |
| MCSC | 50 | ITSC, MCSC | None |

Diagnostic read entries are excluded. The Google
`android-16.0.0_r0.9` power-domain device tree defines the secure-state
addresses. Both source audit files list every saved register.

Each provider claims named clocks and both register regions. It starts
with an active consumer reference. A runtime-PM request can release that
reference. The framework saves context, calls the public secure-state
function, requests power-off, and checks status. Power-on restores secure
state and all saved registers. Error paths try to restore the powered
state. Each status wait has a 20 ms limit. Probes require `enable=1`,
Bluejay, and no native consumer.

The modules have no removal function. Keep them until a normal reboot.
Do not use them with native GDC or MCSC consumers. Runtime checks the
installed kernel, driver RPM, loaded module build notes, and protection
services before it releases references. A failed release restores the
active reference. A later domain failure also restores earlier changed
domains. A repeated start leaves an already-off domain off.

## Device checks

GDC passes six controlled cycles and front/main camera capture while off.
Signed power 1 and runtime 49 pass normal boot. A ten-minute RTC repeat
lasts 599.896 seconds. Timekeeping is suspended for 598.469 seconds.
Context restoration passes, and GDC is off after wake.

MCSC passes six controlled cycles on signed kernel 21. Both native
cameras capture three buffers while MCSC is off. All 50 saved registers
restore correctly. A 30.066-second RTC cycle passes with both domains off.
Timekeeping is suspended for 28.706 seconds. MCSC turns off after wake
and restores its held reference at test completion. The alarm is cleared,
Wi-Fi returns, and no system service fails.

The genpd resume path powers an off domain on once, then turns it off
again. Tests check that expected transition. Both modules pass 11 local
callback and error-path cases. Runtime passes 15 startup and rollback
tests. Signed power 2 startup verification is the next check.

USB stays connected for these tests. They do not measure battery power.
Measure the combined CPU and domain changes with USB disconnected.
Keep the existing protection, modem, Wi-Fi D0, and freeze settings.

Sources:

- `drivers/soc/google/cal-if/gs101/flexpmu_cal_local_gs101.h`
- `drivers/soc/google/cal-if/pmucal_local.c`
- `drivers/soc/google/cal-if/pmucal_rae.c`
- `drivers/soc/google/exynos-pd_el3.c`
- `include/soc/google/exynos-el3_mon.h`
- `arch/arm64/boot/dts/google/gs101-pm-domains.dtsi`

The source and derived register tables use GPL-2.0-only. The original
source notices remain in the downloaded source files under `/tmp/`.
