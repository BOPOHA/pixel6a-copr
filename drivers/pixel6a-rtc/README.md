# Pixel 6a RTC

This package provides S2MPG10 RTC time and checked alarms for
`7.3.0-pixel6a.fc45.aarch64`. Runtime owns startup. The driver RPM has
no startup service. No firmware or calibration data is included.

## Options

All options are off by default. Each option is read-only after load.

| Option | Function |
| --- | --- |
| `enable=1` | Permit the module on Bluejay. |
| `latch=1` | Use the stock RTC read latch sequence. |
| `interface=1` | Register the RTC class after valid advancing samples. |
| `write_time=1` | Permit checked UTC calendar writes. |
| `alarm=1` | Permit checked alarm writes and use the native alarm IRQ. |
| `wake_alarm=1` | Permit system wake from RTC alarms. Requires `alarm=1`. |

Runtime 34 loads all six options. It checks the native driver, alarm IRQ,
and wake capability. It keeps the existing boot time and NTP policies.
It does not set an alarm time at startup.

The driver binds the existing `s2mpg10-rtc` MFD child. It uses the native
`rtc` and `pmic` register maps and named `alarm` IRQ. The PMIC driver
owns ACPM access and IRQ routing. Reset, WTSR, SMPL, oscillator, and
alarm 1 registers are unchanged.

Dates use binary 24-hour mode, from 2000 through 2127. The driver calculates
the weekday from the date. Alarm matching uses all date and time fields
except the weekday. Alarm writes first disable matching. The driver checks
update completion and reads the seven alarm bytes from hardware.
Busy updates, I/O errors, invalid dates, and readback errors are reported.

The driver saves the original alarm 0 state before it takes control.
Probe failure and manual removal restore that state. Linux holds a module
reference after it selects a wake-capable RTC. Use a normal reboot for
updates or recovery from that mode. Do not force module removal.

## Source

Register addresses and update sequences come from Google's public GS
source at `204078758737776959ecc85c527a00fd2cabb62f`:

- `drivers/rtc/rtc-s2mpg10.c`
- `drivers/mfd/s2mpg10-core.c`
- `include/linux/mfd/samsung/rtc-s2mpg10.h`

Source: <https://android.googlesource.com/kernel/google-modules/soc/gs/>.
Native routing is checked against `drivers/mfd/sec-acpm.c`,
`drivers/mfd/sec-common.c`, and `drivers/mfd/sec-irq.c` in the stable kernel.
The driver code is original and uses GPL-2.0-only.

## Tests and limits

Release 4 compiles with Clang and `W=1`. The module version and empty
device aliases pass. The C tests use the actual calendar, compare-bit,
and alarm-write functions. They check dates, hardware readback, busy
updates, timeout limits, and every alarm I/O failure.

On 30 December 2026, six awake hardware alarms passed on signed kernel 18.
Each alarm produced native IRQ 128 and RTC flags `RTC_IRQF | RTC_AF`.
The final three-alarm test also passed driver removal and restoration of
the persistent clock services. No suspend or cellular test was used.

Wake from system sleep and backup retention after power removal remain
open. Alarm interrupt tests alone do not prove either function.

For a removable awake test, stop the RTC services first. Keep wake
capability off:

```sh
modprobe pixel6a_rtc enable=1 latch=1 interface=1 write_time=1 alarm=1
```

Use the RTC interface to set one short alarm. Check `alarm_events` and
the IRQ count. Cancel the alarm, remove the test module, and start the
RTC services. Do not remove a wake-capable RTC module by force.

Signed RTC build [11611487](https://copr.fedorainfracloud.org/coprs/build/11611487)
and runtime build [11611499](https://copr.fedorainfracloud.org/coprs/build/11611499)
pass. Host and device signature checks pass. Both packages are installed.
Native startup, UTC reads, IRQ 128, and wake capability pass. A normal
reboot passes with runtime 36. Three further awake alarms pass on the
installed signed driver. All alarms are cancelled. Sleep wake and backup
retention remain open.
