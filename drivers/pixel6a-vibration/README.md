# Pixel 6a vibration preparation

This package provides a manual CS40L26A controller test for
`7.3.0-pixel6a.fc45.aarch64`. It does not start a vibration.
It has no startup service and does not load firmware.

## Source

Google amplifier source is pinned at
`33976d763bc0ace11603e7ecb207fc2b6e3f2608`:

- `cs40l26/cs40l26.c`
- `cs40l26/cs40l26.h`

Source: `https://android.googlesource.com/kernel/google-modules/amplifiers/`.
Board wiring comes from `dts/gs101-bluejay-audio.dtsi` at
`4dfaec9d2702c67a33093e2bf8cab0c9dd9db075`.
Source: `https://android.googlesource.com/kernel/devices/google/bluejay/`.
Bluejay deletes the common CS40L25A node and replaces it with CS40L26A.

The controller uses hsi2c_8 at address `0x43`. Reset is `gpp24-0`, active low.
The hardware trigger is `gpp24-3`. The test expects device ID `0x40a260`.
The I2C register address and value are both 32-bit big-endian values.
The driver code is original and uses GPL-2.0-only.
No firmware or calibration data is included.

## Tests

Install a signed COPR test RPM before device tests. Use RAM boot and a
separate 180-second recovery timer. Keep SSH and protection services active.
First run the read-only test:

```sh
insmod "$(modinfo -n pixel6a_vibration)" enable=1
cat /sys/module/pixel6a_vibration/parameters/{device_id,revision,power_control,restored}
rmmod pixel6a_vibration
```

The module finds the checked I2C controller. It reserves address `0x43`
and requests the two GPIO lines without a direction change. It stops
if another client or consumer owns them. The read can fail if the chip
is held in reset. This is a useful result for the next test.

Only after this test, run the separate reset and identification test:

```sh
insmod "$(modinfo -n pixel6a_vibration)" enable=1 power=1
cat /sys/module/pixel6a_vibration/parameters/{device_id,revision,power_control,restored}
rmmod pixel6a_vibration
```

This option requires reset and trigger to be low at the start.
It holds the trigger low. It applies the stock reset pulse and waits
for the control port. It reads ID, revision, and power control only.
It stops if the global output enable bit is set. It asserts reset again,
restores GPIO directions and output values, and checks those states.
It releases the GPIO lines and I2C client before it returns.
It does not write a controller register or enable amplifier output.

## Status and next stage

The aarch64 module compiles and links with Clang and `W=1` against the
exact stable kernel development files. Its kernel version and empty device
aliases passed. The first device test found an adapter lock deadlock.
Release 2 gets the adapter after the I2C scan releases its lock.
The repeated device test returned EOPNOTSUPP at the GPIO direction check.
The native Samsung GPIO driver has no direction-read handler.
No reset or identification started. No startup setting was added.

This is controller preparation, not a force-feedback driver.
Waveforms, stock firmware extraction, actuator limits, and physical
vibration tests remain open. The stable kernel has `CONFIG_INPUT_FF_MEMLESS`
disabled. CS40L25A and CS40L50 are different controllers. Do not use
their drivers for Bluejay. The stock Bluejay limits are 10 V boost,
4 A peak current, 170 Hz default resonance, and 13 ohms default load.
These values are source references, not permission to drive the actuator.
Keep all proprietary firmware out of Git and COPR.
