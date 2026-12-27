# Pixel 6a vibration preparation

This package provides manual CS40L26A controller and force-feedback tests
for `7.3.0-pixel6a.fc45.aarch64`. It has no startup service.
The identification module does not start a vibration. A separate native
CS40L26 test driver can send a bounded effect after explicit loading. That driver loads stock firmware only after explicit
loading and creation of its test node.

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

This option requires the trigger to be low at the start.
It accepts either saved reset level. It asserts reset first and keeps
the trigger low. It applies the stock reset pulse and waits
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
The original Samsung GPIO driver has no direction-read handler.
Kernel release 3 adds direction reads for GS101 PERIC banks.
Kernel release 2 failed during a GSA register read. Do not use it.
No reset or identification started. No startup setting was added.

This is controller preparation, not a force-feedback driver.
Native firmware startup, cleanup, and physical vibration tests remain open. The stable kernel has `CONFIG_INPUT_FF_MEMLESS`
disabled. CS40L25A and CS40L50 are different controllers. Do not use
their drivers for Bluejay. The stock Bluejay limits are 10 V boost,
4 A peak current, 170 Hz default resonance, and 13 ohms default load.
The native manual driver uses these limits. Keep the bounded test gain.
Keep all proprietary firmware out of Git and COPR.


## Native force-feedback preparation

Release 3 includes the stock CS40L26 driver and Cirrus DSP support from
the same pinned source commit. The source checksums are in
`sources.sha256`. Preserve the Cirrus copyright and GPL-2.0 license headers.
The port uses the Linux 7.3 I2C, timer, and Device Tree interfaces.
It removes Android trace hooks and requires explicit loading on Bluejay.

The native driver provides periodic effects and standard Linux rumble.
It converts rumble to the stock sine generator. Initial gain is limited
to ten percent. Each effect is limited to 100 ms. The trigger stays low.
The test node checks GPIO ownership and starting state. It restores that
state when the node is removed. The driver asserts reset during cleanup.
The stock protection code keeps the Bluejay boost and current limits.

This is a manual test path. COPR build 11598867 compiled and linked all
three modules. The kernel version and empty device aliases passed.
Firmware startup, output, and cleanup need device tests before automatic
startup is added. Stock firmware extraction passed on the phone.
The builder does not install this test RPM in userdata.

The manual extraction tool reads retained vendor through the runtime
`read-stock-vendor.py` tool. It installs five checked CS40L26 files under
`/usr/lib/firmware/`. Later runs skip extraction after the completion
stamp and file checks. The super partition stays read-only.
No proprietary firmware is included in Git, COPR, or builder inputs.

Release 5 requires corrected kernel release `7.3.0-3` or later.
The corrected kernel reached Fedora in the RAM boot test. GPIO direction
checks passed. The first identification read returned no I2C acknowledgement.
The earlier reset guard stopped because reset was already released.
Release 5 asserts reset first and restores either saved reset level.
After identification passes with that kernel, use a separate
180-second recovery timer and keep SSH and protection services active:

```sh
/usr/libexec/pixel6a/extract-vibration-firmware.py
insmod "$(modinfo -n pixel6a_cs40l26)" enable=1
insmod "$(modinfo -n pixel6a_vibration_node)" enable=1
```

Check the I2C driver binding, input device, firmware state, and protection
state before sending one short effect. Remove the node first:

```sh
rmmod pixel6a_vibration_node
rmmod pixel6a_cs40l26
```

Check the GPIO restore result and phone health before stopping recovery.

## Device identification and transfer correction

With kernel release 3 and vibration release 5, the manual reset test
read device ID `0x40a260`, revision `0xa1`, and power control zero.
GPIO directions and output values returned to their saved state.
SSH, Phosh, CPU protection, charge policy, and protected audio remained
active. The original read without a reset pulse returned no acknowledgement.

Native startup read the same ID and started the retained firmware load.
A 4096-byte memory write timed out in the GS101 I2C controller.
Cleanup restored the GPIO state. No vibration effect was sent.
Release 6 tried regmap configuration limits. The I2C bus overrides them.
Release 7 sets `CL_DSP_MAX_WLEN` to 128 in the firmware writer itself.
All firmware and coefficient writes use that bounded loop. Repeat native
startup and verify binding, firmware state, and the input device before output.

Release 7 started stock firmware 7.2.81 and the input device on the phone.
One 50 ms rumble upload, play, stop, and erase sequence completed.
GPIO restoration passed. Managed IRQ removal then tried to use disabled
power management and logged error -13. Release 8 removes the requested
IRQ handlers and the regmap IRQ chip before power management teardown.
It tracks successful requests for partial probe cleanup.
Repeat startup, output, and removal before automatic startup is added.

## Runtime startup

Release 9 moves retained firmware extraction to `pixel6a-runtime`. It
removes the driver package dependency on runtime. Runtime release 18
requires this driver and supplies the startup service, input rule, and
bounded incoming call feedback theme. The kernel driver is unchanged
from the tested release 8. Manual tests require runtime for the firmware
extraction command. No proprietary firmware is included in either package.
