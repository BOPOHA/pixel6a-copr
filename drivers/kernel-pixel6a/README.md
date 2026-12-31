# Stable Pixel 6a kernel

Build Linux 7.3 for Fedora 45 aarch64 and Google Pixel 6a, Bluejay.
The current source RPM version is `7.3.0-22.fc45`. The kernel ABI is
`7.3.0-pixel6a.fc45.aarch64`. The RPM release is separate from the ABI.
Release 3 limits GPIO direction reads to GS101 PERIC banks.
It rebuilds the module index after a kernel RPM upgrade.
Release 4 adds checked GPA6 direction reads. Release 5 enables the RTC
class for read-only time access. The kernel ABI stays the same.

The RPM contains the compressed kernel, modules, configuration, and
Bluejay Device Tree. The devel RPM contains the completed configuration,
generated headers, module symbols, and Kbuild tools.
External modules must require the exact ABI.

## Interfaces and limits

The kernel supplies touch, protected battery access, thermal zones,
CPU frequency control, USB networking, and the interfaces for the
separate display, GPU, audio, Wi-Fi, Bluetooth, NFC, and video RPMs.
Runtime services check hardware values before they load external modules.
Keep the tested thermal, charge, speaker, and fixed GPU limits.

Release 5 enables RTC class, sysfs, and device access. Automatic clock
reads and writes and update IRQ emulation remain disabled. GNSS class and memoryless force feedback remain disabled.
Release 6 enables the WWAN framework. It adds HSI1 clock support, a
disabled modem PCIe channel 0 node, and four named CP memory nodes.
It retains the inherited stock physical memory reservations. The new manual test
packages do not change these kernel settings. Camera capture, full CPU
limits, dynamic GPU control, suspend, and enforcing SELinux need tests.
Earlier device results remain in Git and the image builder documentation.
Test the normalized RPMs on the device before release.

## GPIO direction reads

Release 3 reads the pin function through the native Samsung GPIO driver.
It enables the callback only for GS101 PERIC banks (`gpp*`).
These banks supply the vibration and GNSS GPIOs.
GSA registers belong to secure firmware. Release 2 caused an SError
when Linux read a GSA bank during GPIO registration. Do not use Release 2.
The handler takes the bank lock and enables the peripheral clock for the
read. It handles banks with two function registers. It reports GPIO
input, GPIO output, and interrupt input. Other peripheral functions
return an error. It does not change a pin function or output value.

The manual vibration and GNSS tests need this handler to save and check
GPIO state. Controller identification and physical output still need
device tests. This change does not enable force feedback or GNSS startup.

## Modem kernel stage

Release 6 imports the public HSI1 clock table and channel 0 resources from
Rocho-EL-Locho/linux-gs101 at commit
`6128a6d38e88848ea4b3d9ce2ece221c9b46de50`. The current Wi-Fi channel 1
resources stay unchanged. The HSI1 GPIO clock replaces the previous dummy
clock. Release 7 removes the new GPH0/GPH1 and GPA8/GPA9 direction reads.
GPIO registration can call direction reads automatically. GSA stays excluded.

The clock source passes an exact kernel header syntax check. The Device
Tree compiles. Kernel 6 did not restore USB in its first RAM test. Kernel 7
restored USB. HSI1 and all four named CP memory records pass the resource
checks. Protected audio, native display, GPU, Phosh, GNSS, RTC, CPU
protection, and charge policy checks pass on kernel 7.

The first channel 0 probe failed address translation. The SoC range ends
at `0x40000000`. The PCIe window and configuration region are above that
limit. Release 8 puts the modem PCIe node below the root bus, as the
tested Wi-Fi node does. COPR build 11601428 passes the exact register and
range checks. RAM and CP boot tests remain open. The modem controller stays disabled. No modem power,
firmware transfer, or automatic startup is enabled by this kernel stage.

## UFS suspend change

Release 9 keeps UFS device state when the link enters Hibern8.
The previous GS101 suspend callback asserted device reset for every
link state. Resume then tried to leave Hibern8 with lost device state.
It reported a power control error and started link recovery.
Reset is now asserted only when the core sets the link off. That path
uses full device initialization on resume. The PHY sequence is unchanged.

Signed COPR build [11602727](https://copr.fedorainfracloud.org/coprs/build/11602727)
passed. The patch applies to the exact Linux 7.3 source. Kernel, Device
Tree, configuration, and external module checks passed. The kernel ABI
stays unchanged. Rebuild boot because initramfs contains the UFS driver.
The release 9 RAM test still reported the Hibern8 exit failure.
The reset change alone is not sufficient. Release 10 also keeps the
GS101 PHY state in Hibern8. Full link-off keeps its previous PHY sequence.
Wake messages use dynamic debug. The default kernel log remains unchanged.
Local checks compile the actual UFS callbacks. They check active, Hibern8,
and link-off states and balanced PHY calls. Release 10 passed RAM boot and
normal startup. One suspend cycle still reported the Hibern8 exit failure.

Release 11 writes PHY Hibern8 settings before it stops the clocks. Stock
Android uses this order. The earlier order stopped the PHY register clock
before these writes. Release 11 also adds a missing end entry in the
GS101 pre-power table. Package checks compile the actual UFS callbacks
and PHY table. They check clock order, table bounds, reset state, and
balanced PHY power calls. Release 11 passed RAM startup. One suspend
cycle still reported the Hibern8 exit failure. Modem IRQ `190` caused
early wake. Phosh, Wi-Fi gateway traffic, modem registration, and protection
services passed after wake. No modem PCI error or kernel fault appeared
in that cycle.
COPR build [11602861](https://copr.fedorainfracloud.org/coprs/build/11602861)
passed all package checks and published the signed RPMs.

Release 12 adds the GS101 device reference-clock stop control. It keeps
other SoC clock masks and the PHY register-clock bit unchanged. Dynamic
debug can record the device reset and internal clock state at Hibern8
entry and exit. The C tests cover both clock masks and retained bits.
COPR build [11602955](https://copr.fedorainfracloud.org/coprs/build/11602955)
passed and published signed RPMs. RAM startup passed. Both a USB-connected
cycle and a USB-free cycle still reported the Hibern8 exit failure.
Dynamic debug showed normal clock-gating exits working before system sleep.
The failure occurred during storage resume after VCC was restored.

Release 13 enables the UFS core VCC supply delay for GS101. The fixed
regulator has no startup delay in the Device Tree. The core now waits
one millisecond before reference-clock and link restoration. Local checks
compile the actual core function. They test power and link states, absent
and always-on supplies, and regulator errors. This change needs a signed
build and a phone test. Signed build
[11603019](https://copr.fedorainfracloud.org/coprs/build/11603019) passed.
The RAM test also passed startup. One system sleep cycle still reported
the same five UFS power and link error lines. Modem IRQ `190` caused early
wake. The supply delay alone did not fix the fault.

Release 14 selects the stock GS101 system-sleep mode in driver init.
Stock `exynos_ufs_override_hba_params()` sets `UFS_PM_LVL_5`. This mode
uses full device power-off and link-off, then full initialization on wake.
The native driver had kept the core default, `UFS_PM_LVL_3`, and attempted
Hibern8 exit after system sleep. Runtime idle keeps its current mode.
The C test compiles GS101 init and checks the system mode, runtime mode,
clock controls, and error return. The existing callback tests also cover
balanced PHY power calls and device reset in the link-off path. Signed
build [11603055](https://copr.fedorainfracloud.org/coprs/build/11603055)
passed all three C test groups. The RPM passed signed installation. The
normal boot image passed RAM startup. The phone reported system mode 5
and runtime mode 3. One sleep cycle had no fatal Hibern8 exit error. PHY
calibration still produced three error lines. Peer attribute `0x4021`
also produced one error. Modem IRQ `190` caused early wake. Wi-Fi and
registration recovered. Modem 15 did not change these UFS results.

Release 15 leaves PHY power-on to full link initialization after GS101
link-off sleep. The resume callback had called calibration before host
reset and link setup. The existing link startup callback now returns PHY
initialization errors. GS101 also sets the connection idle before it
changes peer attributes. Other controllers keep their power-on behavior.
Tests cover deferred power-on, connection state, initialization order,
and a PHY error. Signed COPR build
[11603119](https://copr.fedorainfracloud.org/coprs/build/11603119) passed
all four C test groups. The RPM signature passed on the host and phone.
The kernel is installed. The normal rootless boot image passed its
checks. The UFS module in initramfs matches the signed kernel package.
The phone sleep test remains required.

Kernel 15 and modem 16 passed RAM startup. One phone sleep cycle had zero
UFS and PHY errors. PCI power errors, Wi-Fi errors, and kernel faults were
also zero. Modem IRQ `190` still caused early wake. Repeat sleep and full
physical wake remain required.

Release 16 balances PHY initialization after full link-off sleep. The
PHY can be initialized with its power count at zero. The old link startup
code did not release that initialization before a fresh init call. The
new code releases the existing init before restart. The C test covers ten
full restarts and final cleanup. It rejects the old code. All four local
C test groups pass. Signed COPR build
[11604633](https://copr.fedorainfracloud.org/coprs/build/11604633) passed
all four groups. The RPM signature passed on the host. The normal `make -B boot` target passed. The 64 MiB image passed header,
compression, AVB, and initramfs UFS module checks. The image belongs to
the host user. Phone tests remain required.

## CPU idle and sleep power

Kernel 16 keeps CPU idle and idle tick suppression disabled. The spec
checks the disabled CPU idle setting. The live phone has no CPU idle
driver, although the Device Tree includes PSCI idle-state nodes.

A 708.565-second USB-free whole cycle through logind passed resume.
The gauge difference gave a coarse whole-device estimate of 244 mA
and 1.02 W. A modem wake GPIO request was recorded around the early
resume. This test does not identify which hardware uses the power.

A second USB-free cycle stayed off until Power for 1401.790 seconds.
Resume passed. The coarse whole-cycle estimate was 257 mA and 1.06 W.
This confirms the power gap. It does not identify its hardware source.

Idle tick suppression and PSCI idle states need separate kernel tests.
Keep the current voltage and frequency limits. Check the kernel ABI and
rebuild external modules if it changes. Keep automatic suspend disabled
until repeated power and wake tests pass.

## Release 17 idle tick suppression

Release 17 selects `CONFIG_NO_HZ_IDLE=y`. The RPM build checks this option
and its two selected dependencies. CPU idle stays disabled. CPU voltage,
frequency limits, Wi-Fi D0, and Device Tree settings stay unchanged.

The local kernel, modules, and Bluejay Device Tree compile. All four UFS
test groups pass. Thirty-five public layout values match kernel 16. No
old kernel export is removed or changed. RAM boot passes Phosh, modem
registration, Wi-Fi scans, small LAN transfers, Bluetooth discovery,
and protection startup.

A USB-free sleep cycle lasted 2667.245 seconds. Modem IRQ 190 caused wake.
Wi-Fi restored D0 without a timeout. The gauge used 160000
microampere-hours. The coarse whole-cycle estimate was 216 mA and 0.88 W.
Timer interrupt counts fell. This single cycle does not qualify low power
or show which hardware uses the remaining power. CPU idle and the modem
wake message remain open. Keep automatic suspend disabled.

The two temporary test services failed after resume. Their recovery timer
had expired during the long sleep. Reboot was refused while suspend was
still active. The measurement had saved both sleep notices and all gauge
values before timer cleanup failed. The boot ID stayed unchanged. No
system service failed after the two test failures were cleared.

## Release 18 GS101 sleep fallback

Release 18 enables PSCI CPU idle and keeps idle tick suppression enabled.
GS101 firmware returns locally from CPU_SUSPEND without CPU context loss
in the tested suspend path. Linux returns `-95`, and the idle core repeats
the failed entry. This can cause millions of timer interrupts.

The GS101 non-domain sleep callback now waits with WFI after a failed
entry. CPU PM has returned before the wait. The idle core counts the
failed state as rejected. Normal idle and domain callbacks are unchanged.
The clean patch contains no diagnostic counters or register writes.
The RPM check compiles the actual callbacks. It checks successful and
failed returns, WFI waits, counters, balanced context calls, and GS101
selection. All four UFS check groups remain enabled.

The clean kernel and modules compile. Thirty-five public layout values
match kernel 16. No existing export is removed or changed. RAM startup
passes all eight CPU idle states, both SSH paths, and protection services.
The clean USB-free sleep cycle lasted 2732.097 seconds. Power button
IRQ 133 caused wake. The desktop returned in 1–2 seconds. Timer IRQs
increased by 1515, or about 0.55 per second over the full cycle. Wi-Fi,
modem registration, Bluetooth discovery, services, and hardware error
checks passed after resume. No diagnostic counters were present.

The coarse whole-cycle estimate was 224 mA and 0.89 W. This is not a
controlled power comparison. Deep PSCI sleep remains unresolved. The
message from an earlier modem wake is unidentified. Keep automatic
suspend disabled.

Signed COPR build [11611162](https://copr.fedorainfracloud.org/coprs/build/11611162)
passed from source `436ef93`. Host and phone RPM signatures passed. The
normal boot image builder passed header, AVB, LZ4, and kernel content
checks. The installed RPM and boot_a contain kernel 18. Full partition
readback passed. Two normal boots passed with the temporary RAM recovery
guard removed. Slot confirmation, Phosh, protection services, modem
registration, Wi-Fi, and Bluetooth checks pass. No system service failed.
Known startup notices match the prior RAM boot. No other checked hardware
fault occurred. The WFI fallback is persistent. A watched sleep test of
this signed image remains open.

## Build

```sh
make copr-build package=kernel-pixel6a
```

Push the source commit first. COPR creates the source RPM from Git.
The build checks the resolved configuration and Device Tree resources.
It also compiles an external module against the packaged devel files.
Do not build an SRPM on the development host.

## Sources

- https://android.googlesource.com/kernel/devices/google/bluejay/+/4dfaec9d2702c67a33093e2bf8cab0c9dd9db075/display/panel-samsung-s6e3fc3_6a.c
- https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-7.3.tar.xz
- https://gitlab.nura.eco/nura/linux/-/tree/e8f42849a581ea8e915ad0f10c25951e696dc6b5/drivers/input/touchscreen/fts_spi
- https://android.googlesource.com/kernel/google-modules/soc/gs/+/204078758737776959ecc85c527a00fd2cabb62f/
- https://github.com/Rocho-EL-Locho/linux-gs101/tree/6128a6d38e88848ea4b3d9ce2ece221c9b46de50
- https://github.com/Rocho-EL-Locho/linux-gs101/blob/6128a6d38e88848ea4b3d9ce2ece221c9b46de50/drivers/thermal/samsung/gs101-acpm-tmu.c
- https://android.googlesource.com/kernel/devices/google/gs101/+/refs/tags/android-16.0.0_r0.9/dts/gs101.dtsi

## License

The spec uses MIT. Linux patches use GPL-2.0-only. Preserve imported
license and copyright headers. Original Device Tree files can use
GPL-2.0-only OR MIT. Existing GPL-only files keep their licenses.
No proprietary firmware or calibration data is included.


## Bluejay camera source, 30 December 2026

Release 19 source adds the public IMX355 24.576 MHz oscillator entry.
Four lanes use a 368.64 MHz link. The existing 19.2 and 24 MHz settings
remain available. No shared PLL rate is changed.

The manual front sensor trial stops at S2MPG11 LDO15S enable with EPERM.
The common Device Tree omits the regulator constraints. Add the stock
Bluejay 1.8 V camera I/O definition. Keep always-on and boot-on absent.
No sensor node or automatic camera startup is added. The complete patched
Device Tree compiles. The same fragment passes checks against the signed
kernel 18 Device Tree. A new kernel boot must test the supply change.

Signed COPR build [11620829](https://copr.fedorainfracloud.org/coprs/build/11620829)
passes. Kernel and development RPMs include the three source corrections.
Signed installation and two normal kernel 19 boots pass.


## SPI polling correction, 30 December 2026

Release 19 source corrects PIO transfer selection. The driver sets polling
when DMA channels are absent, but ignored this setting above 32 bytes.
The Bluejay GNSS 35-byte interrupt transfer stops with TX FIFO level 34,
RX level zero, and no interrupt. The existing polling path completes the
same transfer with RX level 35 and TX level zero. The correction honors
the existing setting. DMA selection and error IRQ handling stay active.

Sixty-four cases test polling, interrupt, DMA, and FIFO boundaries from
the actual transfer function. The old source fails. The new source passes.
The guarded diagnostic module compiles for the exact kernel 18 ABI.
All manual GPIO, supply, and controller state is restored after the tests.
The signed kernel and GNSS 7 repeat sends all 45 bytes without a SPI
transfer timeout. No valid startup reply arrives. Supply, controller, and
protection state is restored. Firmware startup remains open.


On signed kernel 19, the camera I/O supply enables at 1.8 V and returns
to disabled state. Four front IMX355 sensor ID checks pass. The manual
camera test requires the native controller clock request. These checks
do not prove capture. Shared PLL rates stay unchanged.

## Camera subdevice lifetime

Release 20 keeps IMX355 state until the driver and the last subdevice file
release it. Control and subdevice state cleanup is deferred to final
release. The V4L2 core clears the device-node pointer before it calls the
release callback. That callback can free the sensor object.

The signed camera 16 repeat test finds this lifetime fault in IMX386.
Camera 17 fixes the rear sensors and requires kernel 20. Source tests
check both reference-release orders, failed probe cleanup, and no device
node write after final release. Native driver compilation passes. Signed
build and device validation are pending. No power sequence is changed.

## Camera file lifetime in release 20

Release 20 retains IMX355 state until the driver and the final subdevice
file release their references. The V4L2 core clears the device-node
pointer before the release callback. That callback can free the sensor.
The core does not access the sensor after the callback returns.

Signed build 11621634 passes. The standard image builder produces a
checked boot image. RAM boot matches the installed kernel. Camera 17
and private libcamera 0.7.2-3 pass two Camera app sessions for each
sensor. Six JPEG captures and 120 RAW buffers pass. Module removal,
hardware restoration, and protection checks pass. WirePlumber has no
restart. No kernel fault is found. Normal boot verification passes.

The kernel ABI remains 7.3.0-pixel6a.fc45.aarch64. No camera power
startup service is added. Automatic sensor power remains open.

## Persistent kernel 20 camera checkpoint

Kernel 20 is installed in boot_a. The full partition readback matches
its image. Normal boot, kernel build ID, hardware startup, and protection
checks pass. Camera 17 passes capture and removal for all three sensors.
See the [camera results](../pixel6a-camera/README.md). The kernel ABI is unchanged.

## Ten-minute signed-kernel sleep power check

On 30 December 2026, signed kernel 20, camera 25, runtime 47, and RTC 4
pass a 599.626-second USB-free suspend-to-idle cycle. The RTC wakes the
phone. Both logind notices pass. The boot ID stays unchanged. The test
alarm is cancelled and empty afterward.

Battery charge falls from 81 to 80 percent. The gauge difference is
44000 microampere-hours at a mean 4.029 V. The coarse whole-cycle estimate
is 264.2 mA and 1.064 W. Temperature falls from 31.3 to 28.6 C. This sample
includes preparation and resume. It does not prove deep hardware sleep.
Sleep power remains high.

CLOCK_MONOTONIC advances 1.671 seconds. Timekeeping is suspended for
597.954 seconds. ARM timer IRQs increase by 1637, or 2.73 per second over
the cycle. Accepted PSCI sleep counters stay at zero. The failed-entry
storm does not return. No checked kernel, UFS, PHY, Wi-Fi, modem, PCIe
transport, or camera fault is found. Three Wi-Fi endpoint notices report
missing sarconfig.info after resume. This is separate from modem errors.

Camera sensors return to idle. CSI runtime state is suspended. Protection
services, package verification, kernel verification, and Wi-Fi SSH pass.
CPU guard and WirePlumber have no restart. No system service has failed.
The temporary test timer is removed.

Next, audit retained device power and the GS101 PSCI entry prerequisites.
Keep the tested protection, Wi-Fi D0, and modem settings. Test each safe
candidate in a matched ten-minute pair. Keep automatic suspend disabled.

## WLAN I/A resources

Release 22 adds the public WLAN I/A range at 0x14500000, size 0x1000.
It adds GEN4A clock IDs 7, 8, and 30 with their named bindings. Only four
WLAN DT properties change. Every modem and other DT property stays the
same. The kernel ABI and CPU, UFS, protection, and freeze settings stay
the same. Build checks verify the range, names, and clock IDs.

The exact change passes a private kernel 21 RAM boot. All 9423 core
symbol CRCs match. Signed Wi-Fi 12 supplies the WLAN-only L1 selector.
L1-off and L1-on RTC tests pass with Wi-Fi on and off. Both native
cameras capture afterward. All five unused domains restore context and
return to off. The modem stays registered with L1 disabled. No checked
kernel, Wi-Fi, UFS, or PHY fault occurs.

The driver reports WLAN L1.1 before sleep and L1.2 after wake. USB stays
connected in these functional tests. Measured power saving and signed
kernel 22 normal boot remain pending. L1 stays off by default. The
separate private ACPM diagnostic is not in this package.

## WLAN L1 power pair, 31 December 2026

The exact WLAN I/A RAM image and signed Wi-Fi 12 pass two USB-free
ten-minute RTC tests. Wi-Fi stays connected in both tests. Only WLAN L1
changes. Power 5 and runtime 53 keep all five unused domains off.

| WLAN L1 | Average current | Average power | Cycle time | Timekeeping suspended |
| --- | --- | --- | --- | --- |
| On | 119.9 mA | 0.486 W | 600.347 seconds | 598.770 seconds |
| Off | 192.1 mA | 0.772 W | 599.555 seconds | 598.045 seconds |

The measured WLAN L1 saving is 72.2 mA / 0.286 W. Timer IRQ rates are
2.41 and 2.20 per second. Both RTC wakes, empty alarms, Wi-Fi returns,
and all five restored domain contexts pass. No checked kernel, Wi-Fi,
UFS, or PHY fault occurs. The modem stays registered with L1 disabled
and zero L1 sequence counts. No cellular traffic test is run.

These are single gauge samples. A 1 mAh step changes each ten-minute
estimate by about 6 mA. Temperature changes from 27.6 to 25.2 C in the
on arm and 25.5 to 24.7 C in the off arm. Repeat matched thirty-minute
tests before the final standby power claim. The remaining 0.486 W is
still high. Firmware CPU, cluster, MIF, and SoC residency checks are next.

Runtime 54 selects WLAN-only L1 before Wi-Fi firmware startup. It checks
I/A resources, all clock names and IDs, the HSI2 provider, the running
kernel, and one pcie_aspm=off boot option. Missing prerequisites keep L1
off. The modem policy stays off. Kernel 22 and Wi-Fi 12 are required.
Five startup tests and all existing runtime tests pass. Signed runtime
54 build [11633313](https://copr.fedorainfracloud.org/coprs/build/11633313)
passes. Host and device signatures pass. Kernel 22 and runtime 54 are
installed. The packaged helper, exact RAM image check, five domain
contexts, protection services, and modem policy pass. Normal signed
boot and automatic startup remain pending.

## Cluster power-down

Release 23 adds checked cluster power-down in the existing GS101 PMU
owner. The Bluejay middle and big CPU clusters use current timer
deadlines and the stock 10 ms target. Cluster 0 stays excluded.
Shared state handles the last entry, first exit, CPU hotplug, reboot,
and complete failed-entry restoration. A restoration error stops new
requests. The full system suspend path stays separate.

Two 120-second RTC tests pass on the RAM candidate. The middle and big
clusters record about 118.5 seconds of completed power-down per test.
Both cameras, one CPU hotplug cycle, Wi-Fi, protection services, and
the five local domain checks pass. Hardware and restoration errors
stay at zero. USB is connected, so no power saving is claimed.

The package checks the actual PMU sequence, shared state, eligibility
boundaries, 50000 condition samples, and 600 CPU PM callback cycles.
The candidate preserves all 9423 core export checks and 3065 DT
properties from release 22. Normal signed-boot validation is pending.


## Read-only firmware diagnostics

Release 24 adds `acpm_protocol.residency_stats`. Its default is false.
Set the parameter on the kernel command line for a diagnostic boot.
Root can read CORE_STATS, SOC_STATS, FLEXPMU_DBG, and IPC_STATS under
`/sys/kernel/debug/acpm-residency/`. The reader uses the current ACPM
SRAM mapping. It sends no IPC and changes no firmware or hardware state.
Unknown layouts fail. Reads have count, size, and retry limits.

CORE_STATS and SOC_STATS store 64-bit completed tick fields. Their
firmware clock is 49152000 Hz. FLEXPMU event fields are 32-bit. Apply
unsigned wrap handling to those event deltas. The files are separate
snapshots. They do not form one atomic record. IPC_STATS also has
separate stable channel snapshots. It excludes payloads and addresses.
A quiet queue snapshot is not a safe SICD entry guard.

The private firmware reader passed short RTC device tests. Its format
test has 39 cases and 50000 bounds cases. The queue reader has 14 actual
cases and an ARM object build. Normal signed-boot checks remain required.
Keep SuspendState=freeze. This release adds no SICD entry or reset.


## Per-channel diagnostic errors

Release 25 changes IPC_STATS to format 2. A failed channel reports
valid=0 and its error. It has no queue or busy result. Valid channels
keep the bounded snapshot checks. One failed channel does not discard
later valid channels. The reader stays off by default. Fifteen local
cases and the ARM object build pass. Kernel 25 RAM checks report six
valid ring channels and nine separate single-slot errors. Both RTC
wake tests, CPU hotplug, and front/main capture pass.
Do not use an invalid result as a SICD entry condition. Signed kernel 25
normal boot and RTC wake pass. Diagnostics stay off in that boot.

See the [signed kernel 25 checkpoint](../../README.md#signed-kernel-25-checkpoint)
for normal startup, RTC wake, and current power limits.
