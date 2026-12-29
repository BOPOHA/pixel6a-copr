# Pixel 6a camera preparation

This is the first camera implementation stage. Use kernel
`7.3.0-pixel6a.fc45.aarch64`. The package has two manual test modules.
It has no startup service. It does not provide camera capture.

Offline checks passed on 26 December 2026. Both modules compile with
Clang and `W=1` against the exact kernel development files. Module linking,
the aarch64 format, kernel version, empty device aliases, and the staged
installation paths passed. The RPM spec parsed. No RPM was built locally.

## Source

The modules use the earlier Bluejay camera clock and PMIC read tests.
The original files are `camera-clock-read.c` and `camera-power-read.c`
in the private driver notes. Those files use GPL-2.0-only.

The stock Bluejay camera and camera PMIC Device Trees are pinned at
`4dfaec9d2702c67a33093e2bf8cab0c9dd9db075` in
`https://android.googlesource.com/kernel/devices/google/bluejay/`.
The files are `dts/gs101-bluejay-camera.dtsi` and
`dts/gs101-bluejay-camera-pmic.dtsi`.

The PMIC register addresses were checked against
`include/linux/mfd/slg51000.h` in Google's GS source at
`204078758737776959ecc85c527a00fd2cabb62f`.
No firmware or calibration data is included.

## Clock test

`pixel6a_camera_clock` reads CIS_CLK0 through CIS_CLK3.
It reports the current rates, the rounded 24 MHz, 19.2 MHz, and 26 MHz rates,
and the current parent rates. It does not prepare, enable, or change a
clock. It does not change a PLL.

The earlier CIS_CLK1 test found 24.576 MHz. The current parents could not
provide the required IMX355 clock. Do not describe 24.576 MHz as 24 MHz.
Do not change the shared PLL used by MIF and CORE to fix the camera.
The Linux IMX355 driver is already in the kernel package. Keep it
unbound until the real sensor clock and supply mapping are verified.

## PMIC test

`pixel6a_camera_pmic` accepts only the Bluejay board and the checked
I2C controller. Native adapter 2 must have parent node
`/soc@0/usi@109600c0/i2c@10960000`. The module reserves address `0x75`.
It stops if another I2C client owns the address.

The S2MPG11 GPIO driver must be registered. All six output bits must be
zero. All six direction bits must be one. The module requests only
boost, buck, and chip-select lines. It does not change their direction.
It uses the stock GPIO order and delays. It reads the matrix register
first and stops if an LDO is enabled. It then reads the pattern, status,
and selected LDO configuration registers.

The module switches PMIC power off in reverse order on success and on
each error after GPIO acquisition. It releases the GPIO lines and I2C
client before it returns. It verifies that the GPIO state is restored.
It does not request sensor reset lines. It does not write an LDO, OTP,
sensor, or calibration register. The I2C address phase selects a read
register; it does not send a register value.

## Device test order

On 26 December 2026, both modules were tested on the phone. The PMIC
sequence and GPIO restoration passed. CIS clocks read 24.576 MHz.
Requests for 24 MHz and 19.2 MHz both rounded to 12.288 MHz.
Camera capture was not tested. For repeat tests, start with the clock
module. Then test the PMIC module. Use signed COPR test RPMs.
Keep an independent recovery timer active during each hardware test.
Keep SSH and the CPU, battery, and charge protection services active.

After package installation, use these commands for the clock test:

```sh
insmod "$(modinfo -n pixel6a_camera_clock)" enable=1
cat /sys/module/pixel6a_camera_clock/parameters/{rates,rounded_24m,rounded_19m2}
dmesg | tail -80
rmmod pixel6a_camera_clock
```

Use these commands only for the separate PMIC power test:

```sh
insmod "$(modinfo -n pixel6a_camera_pmic)" enable=1
cat /sys/module/pixel6a_camera_pmic/parameters/{matrix,restored,output_after,direction_after}
rmmod pixel6a_camera_pmic
```

Expected PMIC values are matrix `0`, restored `Y`, output `0`, and
direction `63`. A successful module load proves preparation only.
Sensor identification, the sensor clock, supply mapping, CSI, ISP,
and capture remain open. Do not add automatic startup from these tests.

## Exact clock parent checks

Release 3 reports the selected parent and all eight parent rates for each
CIS output. The checked divider has values 1 through 32. `parents_24m`,
`parents_19m2`, and `parents_26m` are parent bit masks. A set bit means that
the current
parent rate divided by an integer in that range gives the exact requested
frequency. Zero means that none of the current parent rates can provide it.
These are arithmetic choices. They do not prove physical clock output.

The test does not change a clock parent, rate, divider, gate, or PLL.
It does not power a sensor. Shared PLL changes remain blocked until their
memory, CORE, and firmware users are checked. Use the signed release 3 RPM
with matching kernel release 5 and an independent recovery timer.
COPR build and phone checks passed as recorded below. Camera capture
remains open.

The pinned stock Device Tree selects CIS_CLK3 at 26 MHz for rear IMX363,
CIS_CLK0 at 24 MHz for rear IMX386, and CIS_CLK1 at 24 MHz for front IMX355.
The audit includes CIS_CLK2 to keep the earlier baseline. It makes no
sensor or clock change. Sensor power and capture remain separate stages.

## Camera clock and PMIC device checks

Camera release `7.3.0-3.fc45` passed signed COPR build
[11600906](https://copr.fedorainfracloud.org/coprs/build/11600906).
Both modules compiled and linked with Clang and `W=1` against kernel
release 5. Signatures passed on the host and phone. The RPM was installed
separately. It has no startup service. Each test used an independent
180-second recovery timer.

The pinned stock Bluejay Device Tree selects these clocks:

| Sensor | Output | Required rate | Reported current rate |
| --- | --- | --- | --- |
| Rear IMX363 | CIS_CLK3 | 26 MHz | 24.576 MHz |
| Rear IMX386 | CIS_CLK0 | 24 MHz | 24.576 MHz |
| Front IMX355 | CIS_CLK1 | 24 MHz | 24.576 MHz |

The read-only audit covers CIS_CLK0 through CIS_CLK3. All select `oscclk`
at 24.576 MHz. Requests for 24 MHz and 19.2 MHz round to 12.288 MHz.
A 26 MHz request rounds to 24.576 MHz. None of the eight current parent
rates gives exact 24 MHz, 19.2 MHz, or 26 MHz with the checked divider
range of 1 through 32. The spare PLL reports 2.39616 GHz on this image.
The clock source shares that PLL with memory and CORE paths. Changing the PLL from a camera helper
is not qualified. Clock and firmware ownership need checks.
No clock parent, divider, gate, PLL, sensor reset, or sensor supply changed.
These kernel readings do not prove physical clock pin output.

The separate stock PMIC sequence passed. The matrix read zero. GPIO output
returned to zero and direction returned to 63. Both test modules were
removed. No kernel warning or fault appeared during the tests. Phosh,
protected audio, CPU protection, charge policy, GNSS, and persistent RTC
checks passed. No system services failed. No recovery timer remained.
Sensor clock correction, supplies, identification, CSI, ISP, and capture
remain open. No camera startup policy was added.

## Kernel 16 checks, 29 December 2026

The manual PMIC sequence passed and restored output state. All four CIS
outputs report 24.576 MHz. The rounded 24 MHz request is 12.288 MHz. The
rounded 26 MHz request is 24.576 MHz. All exact 24 MHz and 26 MHz parent
masks are zero. Stock and Fedora Device Tree metadata agree on the
24.576 MHz external oscillator. Do not retune a shared oscillator to hide
this mismatch. Sensor clock control still needs implementation before
supplies, identification, CSI, ISP, and capture tests.
