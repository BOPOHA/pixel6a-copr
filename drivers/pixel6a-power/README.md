# Unused local power domains

The driver RPM contains checked GDC, MCSC, BO, G3AA, TNR, and TPU genpd
providers. It keeps automatic loading disabled. Runtime 55 owns one
protected startup service for all six domains. It loads and verifies all modules before it releases
unused consumer references. No resident process is needed.

All providers use the Google GS101 PMUCAL tables at revision
`204078758737776959ecc85c527a00fd2cabb62f`. Shared callbacks perform the
power sequence. Each small module defines its own registers, clocks,
complete saved context, and device tree. GDC behavior stays unchanged.

| Domain | Saved registers | TOP clocks | Google parent domain |
| --- | --- | --- | --- |
| GDC | 43 | GDC0, GDC1, SCSC | None |
| MCSC | 50 | ITSC, MCSC | None |
| BO | 17 | BUS | None |
| G3AA | 21 | G3AA | None |
| TNR | 53 | BUS | None |
| TPU | 36 | BUS, TPU, TPUCTL, UART | None |

Diagnostic read entries are excluded. The Google
`android-16.0.0_r0.9` power-domain device tree defines the secure-state
addresses. The source audit files list every saved register.

Each provider claims named clocks and both register regions. It starts
with an active consumer reference. A runtime-PM request can release that
reference. The framework saves context, calls the public secure-state
function, requests power-off, and checks status. Power-on restores secure
state and all saved registers. Error paths try to restore the powered
state. Each status wait has a 20 ms limit. Probes require `enable=1`,
Bluejay, and no native consumer.

The modules have no removal function. Keep them until a normal reboot.
Do not use them with native consumers of these domains. Runtime checks the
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
again. Tests check that expected transition. Each module passes 11 local
callback and error-path cases. Runtime passes 17 startup and rollback
tests. Signed power 2 and runtime 50 pass normal boot. Both domains are off.
Thirty-second and Wi-Fi-off two-minute repeats pass. A ten-minute repeat
lasts 599.991 seconds, with timekeeping suspended for 598.604 seconds.
Both domains restore context and return to off. The alarm is cleared,
Wi-Fi returns, and no service fails. Signed builds are
[11624310](https://copr.fedorainfracloud.org/coprs/build/11624310) and
[11624311](https://copr.fedorainfracloud.org/coprs/build/11624311).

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

## BO power control

BO passes six controlled cycles on signed kernel 21. Both native cameras
capture three buffers while BO is off. All 17 saved registers restore.
RTC wake passes with GDC, MCSC, and BO off. BO restores its held reference
at test completion. The alarm is cleared, Wi-Fi returns, and no service
fails. Power 3 adds its public table and small wrapper. Hardware callbacks
stay shared. Runtime 51 checks all modules before power changes.

If a later domain request fails, runtime attempts every earlier changed
domain restoration. It reports multiple errors together. A failure cannot
stop the remaining restoration attempts.

Signed power 3 and runtime 51 pass normal boot and all three RTC repeats.
The ten-minute cycle lasts 599.519 seconds. Timekeeping is
suspended for 598.155 seconds. All three domains restore context
and return to off. Both native cameras capture after the repeat. The alarm
is cleared, Wi-Fi returns, and no service fails. Signed builds are
[11624426](https://copr.fedorainfracloud.org/coprs/build/11624426) and
[11624434](https://copr.fedorainfracloud.org/coprs/build/11624434).
USB remains connected. USB-free power measurement is still required.


## USB-free power pair

Signed kernel 21, Wi-Fi 11, power 3, and runtime 51 pass two ten-minute
USB-free RTC tests. G3AA is not loaded during this pair.

| Wi-Fi | Average current | Average power | Timekeeping suspended |
| --- | --- | --- | --- |
| On | 227.8 mA | 0.929 W | 599.058 seconds |
| Off | 168.1 mA | 0.684 W | 598.222 seconds |

Both tests keep GDC, MCSC, and BO off. Context restoration, RTC wake,
alarm cleanup, Wi-Fi restoration, and protection checks pass. Every CPU
records two or three accepted entries. Timer IRQ rates are 1.68 and 1.78
per second. No checked kernel, Wi-Fi, UFS, or PHY fault occurs. The modem
stays registered, with no active call or connected data bearer.

The difference is 59.7 mA and 0.245 W. It estimates the combined Wi-Fi
radio and PCIe-link share under these conditions. The remaining 0.684 W
floor is still high. These are single gauge samples. Temperature and
voltage differ from the earlier kernel 20 pair. Do not assign the change
to one driver. Repeat matched thirty-minute tests for a final power budget.

## G3AA power control

The ownership check finds no bound device or owned register region in the
G3AA block. The provider uses the complete public 21-register context,
the stock secure-state address, and the implemented TOP clock ID 185.
Google defines no parent domain. Hardware callbacks stay shared.

G3AA passes six controlled cycles on signed kernel 21. Front and main
cameras each capture three buffers while G3AA is off. A thirty-second
RTC wake restores all context and returns G3AA to off. The test restores
its held-on state at completion. Wi-Fi returns and the alarm is cleared.

All four providers pass 44 callback and error-path cases. Runtime passes
20 startup and restoration cases. A fourth-domain failure attempts every
earlier restoration, even if one restoration fails. Power 4 and runtime
52 add the checked source. Signed installation and normal boot remain
the next checks.


## Signed G3AA startup, 31 December 2026

Signed power 4 and runtime 52 pass normal boot with kernel 21 and Wi-Fi
11. GDC, MCSC, BO, and G3AA are off through one protected startup service.
The installed kernel and slot checks pass. Phosh, modem registration,
Wi-Fi, cameras, audio, and protection services pass. No system service
fails. The temporary G3AA prototype is gone after reboot.

| Wi-Fi | Requested time | Cycle time | Timekeeping suspended |
| --- | --- | --- | --- |
| On | 30 seconds | 29.616 seconds | 27.979 seconds |
| Off | 120 seconds | 120.083 seconds | 118.781 seconds |

Each RTC test restores all four contexts and returns every domain to off.
The alarm is cleared and Wi-Fi returns. USB is disconnected. These short
functional tests do not give a useful battery-power estimate.

Power 4 and runtime 52 signed builds are
[11631652](https://copr.fedorainfracloud.org/coprs/build/11631652) and
[11631654](https://copr.fedorainfracloud.org/coprs/build/11631654).
Both RPM signatures pass on the device. COPR source commit is `92eca43`.
No userdata or vendor image is flashed during these tests.


## TNR power control

The ownership check finds no bound device or owned register region in the
TNR block. The provider retains all 53 public saved registers and both
conditional QCH writes. It reads the complete product word through the
existing OTP driver regmap. The regmap owns clock access. No OTP write or
second register mapping is added. The exact Google condition is
`0x09845000`. Other words skip both writes. Read failures reject entry.
The current phone takes the skip branch. No raw product word is recorded
in Git. Each QCH write preserves other bits and checks its result.

The shared pre-off hook defaults to success for the other four domains.
A TNR hook error uses the existing power and full-context restoration.
Five providers pass 55 callback and error-path cases. Separate tests use
the actual TNR functions for condition matches, skipped writes, missing
devices, missing regmaps, read failures, and partial-write restoration.
Runtime passes 22 startup and restoration cases.

TNR passes six controlled cycles on signed kernel 21. Both native cameras
capture three buffers while it is off. Thirty-second RTC wake restores
all saved context and returns TNR to off. The test restores its held-on
state at completion. The alarm is cleared and Wi-Fi returns. Power 5 and
runtime 53 add the checked source. Signed startup remains the next check.

## Signed TNR startup, 31 December 2026

Signed power 5 and runtime 53 pass normal boot with kernel 21 and Wi-Fi
11. GDC, MCSC, BO, G3AA, and TNR are off through one protected startup
service. The installed kernel and slot checks pass. Phosh, modem
registration, Wi-Fi, cameras, audio, and protection services pass. No
system service fails. Both RPM signatures pass on the device.

TNR uses all 53 public saved registers. It retains both conditional QCH
writes and reads their condition through the existing OTP regmap. The
current phone correctly takes the non-matching branch. No OTP write or
second register mapping is added. Missing devices, regmaps, read failures,
and failed write checks reject the request. The shared callback restores
power and the full saved context after a failed pre-off step.

Five providers pass 55 callback and error-path cases. Separate tests use
the actual TNR condition functions and cover partial-write restoration.
Runtime passes 22 startup and restoration cases. TNR passes six controlled
device cycles and front/main capture while off. Its local thirty-second
RTC test restores all context and returns TNR to off.

The signed thirty-second RTC cycle lasts 29.991 seconds. Timekeeping is
suspended for 28.264 seconds. Every domain restores context and returns
to off. The alarm is cleared and Wi-Fi returns. USB stays disconnected.
The signed five-domain checkpoint passes two ten-minute USB-free tests.

| Wi-Fi | Average current | Average power | Cycle time | Timekeeping suspended |
| --- | --- | --- | --- | --- |
| On | 216.0 mA | 0.864 W | 600.006 seconds | 598.502 seconds |
| Off | 155.9 mA | 0.624 W | 600.227 seconds | 598.894 seconds |

Both logind sleep notices and same-boot RTC wake pass. Every domain
restores its complete context and returns to off. The alarm clears and
Wi-Fi returns. No checked kernel, Wi-Fi, UFS, or PHY fault occurs.
Timer IRQ rates are 1.58 and 1.97 per second. Every CPU
records accepted sleep entries. Protection stays active. The modem stays
registered. No cellular data, SMS, or call test is run.
Both native cameras then capture three buffers. Sensor supplies return
to idle. All five domains stay off. No photo file is saved.

The Wi-Fi radio and PCIe-link difference is
60.1 mA / 0.240 W. The remaining
0.624 W floor is still high. These are single gauge samples.
A one-milliampere-hour counter step changes a ten-minute estimate by
about 6 mA. Temperature and charge differ from the earlier three-domain
pair. Do not assign the version difference to one driver. Repeat matched
thirty-minute tests before the final power budget.

Power 5 and runtime 53 signed builds are
[11632192](https://copr.fedorainfracloud.org/coprs/build/11632192) and
[11632193](https://copr.fedorainfracloud.org/coprs/build/11632193).
COPR source commit is `e68b855`. New userdata images require runtime 53.
No userdata or vendor image is flashed during these tests.

## TPU power control

Power 6 adds the complete public TPU sequence. It saves 36 registers.
After restoring PLL_CON3, it skips the lock wait if bit 31 is clear.
Otherwise, it waits for bit 29 before restoring PLL_CON0. The wait has
a 20 ms limit. A failed check stops restoration and reports the error.
The public power-domain source defines secure-state address 0x1cc10204.
The source audit records both pinned Google revisions.

The private module passes six controlled power cycles on kernel 25.
Both native cameras capture three buffers with TPU off. A thirty-second
RTC wake passes. All six domains restore context and return to off.
The test restores TPU to on before it exits. The two-minute repeat also
passes. Its cycle is 119.769 seconds, with 113.456 seconds of timekeeping
suspension. The alarm clears and Wi-Fi returns. USB is connected. No TPU
power saving is measured.

Local tests pass PLL skip, lock, timeout, retry, and failed-off recovery.
The full ARM64 module build passes with W=1. The text sections of the
previous five modules match their earlier checked builds. Runtime 55
requires power 6. It verifies all six modules before releasing references.
Its 25 tests include sixth-domain failure and earlier-domain restoration.
Signed power 6 and runtime 55 now pass normal boot with kernel 25.
All six loaded module build notes match the RPM. The normal RTC wake
and both native cameras pass. All six domains restore context and
return to off. USB is connected. TPU power savings remain unmeasured.

See the [signed kernel 25 checkpoint](../../README.md#signed-kernel-25-checkpoint)
for normal startup, RTC wake, and current power limits.
