# Pixel 6a RTC preparation

This package provides a manual S2MPG10 RTC test for
`7.3.0-pixel6a.fc45.aarch64`. It has no startup service.
It does not set the system clock, hardware time, alarms, or reset controls.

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

Kernel release 1 has `CONFIG_RTC_CLASS` disabled. This package does not create
`/dev/rtc0`. A native RTC class driver, time setting, alarms, backup power,
and wake tests remain open. Add the RTC class only after the read test.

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
build 11600792. Both RPM signatures passed on the host and phone. Both
test RPMs are ready. The rootless RTC boot image and image checks passed.
The repeated release 1 latch baseline passed with valid advancing UTC
samples. Its module was removed, and phone protection checks passed.
The matching RAM boot and class device tests wait for Fastboot readiness.

The installed kernel and RTC RPMs were restored to releases 4 and 1 while
waiting for Fastboot. This keeps normal boot and persistent GNSS startup
matched. Install the test RPMs after the RAM kernel starts, before the RTC
class tests.
