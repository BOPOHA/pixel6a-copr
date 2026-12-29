# Pixel 6a RTC preparation

This package provides a manual S2MPG10 RTC test for
`7.3.0-pixel6a.fc45.aarch64`. The driver RPM has no startup service. Runtime release 5 owns the optional
read-only startup policy.
Release 3 permits checked hardware time setting only with `write_time=1`.
The default stays read-only. Alarm and reset controls stay disabled.

## Source

Register addresses and the read latch sequence come from Google's GS
source at `204078758737776959ecc85c527a00fd2cabb62f`:

- `drivers/rtc/rtc-s2mpg10.c`
- `drivers/mfd/s2mpg10-core.c`
- `include/linux/mfd/samsung/rtc-s2mpg10.h`

Source: `https://android.googlesource.com/kernel/google-modules/soc/gs/`.
Native routing is checked against `drivers/mfd/sec-acpm.c` at
`6128a6d38e88848ea4b3d9ce2ece221c9b46de50` in
`https://github.com/Rocho-EL-Locho/linux-gs101`.
The test uses the native S2MPG10 register map named `rtc`. The PMIC driver
owns ACPM routing and register access locks. Native routing uses IPC
channel 2, RTC bank 2, and PMIC bus channel 0. The driver code is original and uses
GPL-2.0-only. No firmware or calibration data is included.

## Tests

Install a signed COPR test RPM before device tests. Use RAM boot and a
separate 180-second recovery timer. Keep SSH and protection services active.
First run the read-only snapshot test:

```sh
insmod "$(modinfo -n pixel6a_rtc)" enable=1
cat /sys/module/pixel6a_rtc/parameters/{control,first,second,valid,advancing,timestamp}
rmmod pixel6a_rtc
```

This reads control and two seven-byte time samples, 1.1 seconds apart.
Without a read latch, the hardware can return an old sample.
`valid=Y` means that the second sample has a valid binary 24-hour date.
`advancing=Y` means that its seconds field changed. Check the full date
against a trusted clock. These flags do not prove backup power retention.

Only after the snapshot test, run the separate read latch test:

```sh
insmod "$(modinfo -n pixel6a_rtc)" enable=1 latch=1
cat /sys/module/pixel6a_rtc/parameters/{first,second,valid,advancing,timestamp}
rmmod pixel6a_rtc
```

The latch option writes only the stock read-update bit sequence in
`RTC_UPDATE`. It stops if a time or alarm write-update bit is active.
It does not write any calendar, alarm, WTSR, SMPL, or oscillator register.

## Status and next stage

The aarch64 module compiles and links with Clang and `W=1` against the
exact stable kernel development files. Its kernel version and empty device
aliases passed. On 26 December 2026, valid snapshots passed on the phone.
The stock read latch gave advancing seconds. Reads without the latch
returned a stale sample. No startup setting was added.

Kernel release 1 has `CONFIG_RTC_CLASS` disabled. Release 1 of this
package does not create `/dev/rtc0`. Release 2 adds the manual read-only
class described below. Time setting, alarms, backup power, boot time
policy, and wake tests remain open.

## Read-only class interface

Release 2 requires kernel release 5, which enables `CONFIG_RTC_CLASS`.
Automatic hardware-to-system clock reads, system-to-hardware writes, and
update IRQ emulation remain disabled. The kernel ABI is unchanged.
The manual `interface=1` option requires `latch=1` and valid advancing
samples. It registers a separate child device under the native PMIC.
The child owns the RTC class resources. Module removal removes that child
and its class device. The native PMIC owns the register map and ACPM locks.

After the signed RPM and matching RAM kernel pass their checks, use:

```sh
insmod "$(modinfo -n pixel6a_rtc)" enable=1 latch=1 interface=1
cat /sys/class/rtc/rtc*/{name,date,time,since_epoch}
rmmod pixel6a_rtc
```

The class supports only time reads. It uses the checked read latch for
each sample. It supports the binary 24-hour date range 2000 through 2127.
Time setting, alarms, oscillator changes, reset controls, firmware, and
automatic startup remain disabled. Class registration and device tests
must pass before any boot time policy is added.

Kernel release 5 passed COPR build 11600777. RTC release 2 passed COPR
build 11600792. Both RPM signatures passed on the host and phone. The
rootless RTC boot image passed its checks and reached Fedora through
Fastboot RAM boot. The test RPMs were installed after boot. The kernel
build ID matched the installed image. GNSS, Phosh, and protection service
checks passed before RTC tests.

On 27 December 2026, the release 2 latch test passed with valid advancing
UTC samples. Two separate class load, read, and remove tests passed.
`/dev/rtc0` and the sysfs date, time, and epoch values were valid. Repeated
`RTC_RD_TIME` ioctls advanced by one second and agreed with sysfs. The
alarm attribute was absent. Each removal removed the class device and
node. No kernel warning or fault appeared during these tests. Phosh and
protection checks passed after each test. Recovery timers were stopped
after cleanup. No time or alarm setting was tested.

The installed boot partition was unchanged. Kernel and RTC RPMs were
restored to releases 4 and 1 after the tests. The signed release 2 RPM
remains available for the next stage. No RTC startup policy was added.
Time setting, alarms, backup power, and boot time policy remain open.

The return to normal boot passed. The kernel build ID matched the installed
image. GNSS startup ran automatically and passed. Phosh, protected audio,
CPU protection, and charge policy were active. No system services failed.
No RTC class device, test module, or recovery timer remained.

Runtime release 5 now supplies the read-only startup policy. It requires
this release and kernel release 5. The manual class tests above qualify
only time reads. RTC time setting, alarms, backup power, and system clock
policy remain open. The runtime service passed its normal reboot test as recorded below.

## Persistent read-only RTC startup

Runtime `1.0-5.fc45` passed signed COPR build
[11600898](https://copr.fedorainfracloud.org/coprs/build/11600898).
All 47 local runtime tests passed. Signatures passed on the host and phone.
The tested kernel release 5 was flashed to `boot_a`. Userdata and vendor
boot were unchanged. The installed signed kernel and RTC RPMs matched the
running kernel build ID. Runtime release 5 owns RTC startup and its preset.

RTC startup passed with an independent recovery timer. A normal reboot
then started the read-only class automatically. `/dev/rtc0` remained
available. Ioctl time reads agreed with sysfs and advanced. GNSS startup
and boot-slot confirmation passed. Phosh and protection services were
active. No system services failed. No recovery timer remained. The RTC
module stays loaded at idle. The service does not set the system clock,
hardware time, or alarms. Boot time policy, time setting, alarms, and
backup power remain open.

A repeated RTC service start also passed with the existing module loaded.


## Checked time setting, release 3

The `write_time=1` option adds calendar writes through `RTC_SET_TIME`.
It requires `enable=1 latch=1 interface=1`. The default rejects writes.
The driver checks binary 24-hour mode and the 2000 through 2127 range.
It computes the weekday from the date. A mutex serializes class reads
and writes. Only the seven calendar bytes and stock `RTC_UPDATE` bit 1
are written. Active time or alarm updates return `EBUSY`. Control,
alarm, oscillator, WTSR, SMPL, and reset registers are not changed.
The stock sequence is from the pinned `rtc-s2mpg10.c` source above.

The test module compiled with Clang and `W=1` against kernel 16. Device
checks passed on 29 December 2026. The default rejected a time write.
With the option enabled, `hwclock --systohc --utc --noadjfile` passed.
Readback matched system UTC within three seconds and advanced. Invalid
calendar dates returned `EINVAL`. A year beyond the advertised range
returned `ERANGE` from the RTC core. The installed read-only module and
startup service were restored. Protection and desktop services passed.

Use the option only with a trusted system clock. No automatic system
clock or hardware clock write policy is added by this driver RPM.
The class driver name retains `pixel6a-rtc-readonly` for compatibility
with existing runtime checks. Alarms need native PMIC IRQ integration.
Alarm wake, backup retention, and physical power-off tests remain open.

## Persistent clock policy, 29 December 2026

The signed RTC release 3 RPM passed installation and normal reboot.
Runtime release 31 owns the clock policy. It enables checked writes, reads
RTC before system initialization, and advances system time only. Its timer
writes hardware UTC after NTP synchronization and checks readback. The
normal boot log shows RTC startup completing before Wi-Fi startup.
Alarm IRQ support and backup retention remain open.
