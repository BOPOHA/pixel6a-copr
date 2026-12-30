# Pixel 6a camera preparation

Signed camera 23, runtime 45, and private libcamera 0.7.2-5 are installed
with kernel 20. Normal reboot starts the front-camera graph automatically.
Camera 21 and runtime 43 passed ten signed Camera app photo sessions
with one WirePlumber process and no restart. Camera 23 changes only the
front rotation metadata. Native supplies are off after every stream. All three
sensors pass the signed RAW, RGB, and GStreamer tests again. Each test
captures 20 RAW buffers, three RGB frames, and three GStreamer frames.
Hardware restoration and automatic front startup pass afterward. All
three sensors have passed bounded Camera app JPEG capture.
Use the exact kernel ABI `7.3.0-pixel6a.fc45.aarch64`.

Camera 23 sets the front sensor rotation to 270 degrees. Libcamera and
PipeWire use that metadata to correct the image. The user confirms that
the front preview is upright with this setting. The native sensor keeps
front location metadata. Signed RPM installation and normal reboot pass. The stream sends
`image-orientation=rotate-90`. A new JPEG has EXIF orientation 6. Photo
capture and decode pass. Sensor supplies are off after the test. Native rear-camera power,
autofocus, image tuning, and camera sleep power remain open.

Offline checks passed on 26 December 2026. Both modules compile with
Clang and `W=1` against the exact kernel development files. Module linking,
the aarch64 format, kernel version, empty device aliases, and the staged
installation paths passed. The RPM spec parsed. No RPM was built locally.

## Native front-camera power

Release 18 adds native front-camera power and persistent graph registration.
Runtime 43 supplies `pixel6a-camera-setup.service`. It starts after CPU,
charge, audio, and camera GPIO protection. The Camera app can open and
close normally. No manual or timed capture session is required.

The native IMX355 driver controls reset, clock, AVDD, DVDD, and I/O power.
The provider keeps factory voltages and the checked output order. Its
output states are 0, LDO2, and LDO2 plus LDO5. It handles either consumer
enable order and restores the previous state after an error. All 39
actual-code supply order and failure cases pass.

Temporary I/O power is required during I2C controller and sensor
registration. Without it, the first sensor read times out. That setup
reference is released before app capture. Native sensor references then
control the supplies. The idle check confirms that I/O, AVDD, DVDD,
boost, buck, and chip-select are off.

A local module passes startup and idle removal on signed kernel 20.
The user confirms app close, reopen, live preview, photo capture, video
capture, and QR scanning. RGB, GStreamer, RAW, memory boundaries, and
hardware restoration pass. Repeated app close found a metadata request
left pending in libcamera. Release 4 cancels all tracked requests on stop.
Ten photo sessions pass with one WirePlumber process after the request
and worker cleanup fixes in private libcamera release 5. Camera 23 also
sets front location and rotation metadata in both front stream overlays.
The compiled device tree and live V4L2 controls report rotation 270 and
front location. Host and phone signature checks pass. Normal reboot
starts the camera service automatically. Camera 21 and runtime 43 passed ten signed photo sessions
with one monitor process and native supplies off between streams.
The user confirms that the front preview is upright. Signed RPM
installation and normal reboot pass. Stream and JPEG rotation metadata
checks pass. Photo capture, decode, and native idle power checks pass.

Stop the service before running the bounded manual tests:

```sh
systemctl stop pixel6a-camera-setup.service
python3 /usr/libexec/pixel6a/camera-stream-test.py imx355 --automatic-front
systemctl start pixel6a-camera-setup.service
```

Startup keeps the graph registered and all owned handles valid. Checked
service stop removes the graph before sensor, controller, and pin cleanup.
A module reference prevents ordinary removal before detach. Failed detach
keeps that reference and rejects a second cleanup attempt. CSI shutdown
checks memory faults even when no frame was captured.

Native rear-camera power, autofocus, image tuning, and sleep power remain
open. No proprietary firmware or calibration is added.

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
provide the stock 24 MHz IMX355 clock. Kernel 19 source adds a checked
24.576 MHz setting to IMX355. Do not describe 24.576 MHz as 24 MHz.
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
and all seven LDO voltage and limit registers. Release 4 also reads the
LDO1/2 range and LDO5/6 bypass bits. All LDO outputs stay off.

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
Allow an extra sixty seconds for SSH recovery before manual recovery.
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
This earlier PMIC-only test does not prove sensor identification or
capture. The later release 6 ID results are recorded below. Do not add automatic startup from these tests.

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
with the exact matching kernel ABI. Do not add a recovery reboot timer.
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


## Camera capture work, 30 December 2026

Bluejay has three sensors: front IMX355, rear IMX363, and rear wide-angle
IMX386. Test each sensor separately.

The public GS101 IMX355 driver at commit
`aa3faa189b75408646eec0577bb38f0eaab7cc2e` in
`https://github.com/Rocho-EL-Locho/linux-gs101` accepts 24.576 MHz.
Kernel release 19 source adds this clock entry. It keeps the existing
19.2 MHz and 24 MHz entries. Four lanes give a 368.64 MHz link.
The exact kernel 18 development files compile the changed module with
Clang and W=1. No shared PLL change is needed for this entry.
This does not prove sensor operation or capture.

Use the Bluejay supply mapping from the pinned Google Device Tree.
For IMX355, use S2MPG11 LDO15, SLG51000 LDO2, and SLG51000 LDO5.
The Oriole camera Device Tree uses a different supply mapping.
Its placeholder supplies do not describe Bluejay. Do not copy that mapping.

Public IMX363 source is available at commit
`fdfc89d0b553e565f6dd7f4c2af5b162cc5a4107` in
`https://github.com/llg179org/linux`, branch `vendor/imx363-sdm670`.
It is Joel Selvaraj's driver. It accepts 24 MHz, while the pinned Bluejay
stock Device Tree selects 26 MHz. Its clock and power paths need a Bluejay
review before a device test. IMX386 and the GS101 CSI driver also compile
against kernel 18. Their board wiring and power transitions remain open.

Current device tests keep sensor supplies off. Keep the known boot image
and protection services available. Do not use automatic recovery or reboot
timers. Do not add automatic camera startup before capture and cleanup pass.


## Manual sensor and CSI modules

Release 4 source adds `imx363`, `imx386`, and `gs101-csis` to this RPM.
The original imports are separate patches. A later patch adds the Bluejay
probe guard and Linux API changes. Each new module requires
`allow_probe=1`. Its default is false. The RPM also blacklists these modules.
Release 7 adds a manual CSI board overlay. No startup service is included.
The kernel RPM keeps
ownership of IMX355. The builder has no copy of these driver sources.

The public CSI and IMX386 source pin is
`aa3faa189b75408646eec0577bb38f0eaab7cc2e` in
`https://github.com/Rocho-EL-Locho/linux-gs101`.
The CSI files are in `drivers/media/platform/samsung/gs101-csis/`.
IMX386 is `drivers/media/i2c/imx386.c`.
The IMX363 source and author are listed in the previous section.
Original license and copyright text stay in the import patches.

All five package modules compile and link with Clang and W=1 against the
exact kernel 18 development files. All three new modules have the expected
kernel version and manual probe parameter. Twelve tests of the actual
clock checks pass. These are source and build tests. No new sensor or CSI
device probe has run on the phone.

IMX386 requires its table clock of 24.576 MHz and a 774.144 MHz link.
IMX363 reads the actual clock and rejects unsupported rates. It does not
change a shared PLL. Its imported table still accepts only 24 MHz.
The current 24.576 MHz output and stock 26 MHz table need further work.

Sensor supply sequencing, reset polarity, and clock pin selection still
need Bluejay integration. The CSI power domain, voltage and clock control,
DMA mappings, and sensor links need checks before register access.
Test front IMX355 first, then rear IMX386, then rear IMX363.
A successful raw frame is the capture checkpoint. ISP processing, camera
application support, autofocus, and image quality are later checkpoints.
Keep these manual modules inactive in the sleep power baseline.


## Camera I/O supply and sensor identification

The front identification trial stops at camera I/O power enable with EPERM.
The common Device Tree omits S2MPG11 LDO15S. Linux therefore has no regulator
constraints and refuses the enable request. Kernel 19 source defines the
stock Bluejay 1.8 V supply. It does not set always-on or boot-on. The fragment
passes checks against the signed kernel 18 Device Tree. A new kernel boot
is required to test the regulator change. Do not rebind the shared PMIC
regulator driver on a running phone.

The separate PMIC read trial passes on kernel 18. It reads all seven factory
voltage settings, their limits, range bits, and bypass bits. The matrix stays
zero. GPIO output returns to zero and direction returns to 63. No voltage,
OTP, sensor, or calibration register is written. These reads are in release
4 source. The front identification trial stays outside the RPM until supply
control, clock pin selection, and cleanup are checked on the new kernel.

Front IMX355, rear IMX363, and rear IMX386 identification and frame capture
remain open. The new sensor and CSI drivers require explicit allow_probe=1.
Keep them unbound during the normal sleep power baseline. Test regulator,
clock, runtime power, and suspend state separately before automatic startup.

## Signed package build

Release 4 passes signed COPR build
[11620834](https://copr.fedorainfracloud.org/coprs/build/11620834).
It requires kernel release 19. Signed installation and two normal kernel
boots pass. Source and build results do not prove full hardware support.


## Manual front sensor test, release 5

Run this command on the Fedora phone after normal startup:

```sh
python3 /usr/libexec/pixel6a/camera-test.py
```

The script reads only the known camera pin controller. It requires unused
clock and I2C pins and a disabled camera I/O supply and controller. It
records all six values for each pin before loading the manual PMIC module.
The module rejects missing or invalid saved pin values. It uses the stock
power sequence, checks both supply voltage status flags, enables the
24.576 MHz clock, releases reset, and reads sensor ID `0x0355`.

The temporary overlay uses native `USI_MODE_I2C`, `samsung,clkreq-on`, and
the stock bus pull-ups. Without the clock request, the read times out even
with both supply status flags set and I2C interrupts arriving. Pull-ups
alone do not fix it. The overlay is removed before power is disabled.
Saved pin values, supplies, reset, and controller state are restored.
The script also checks the protection services after the test.

Four local device checks pass. One uses the initial pin state after a
fresh normal kernel 19 boot. Seventeen source tests check missing pin
values, type errors, and out-of-range values. No voltage, OTP, or
calibration register is changed. The test module is blacklisted and has
no startup service. Rear identification passes in the later release 6 tests. Raw frame capture
remains open. Camera app startup does not prove capture.


## All three sensor IDs, release 6

Release 6 uses one manual helper for the three Bluejay sensors:

```sh
python3 /usr/libexec/pixel6a/camera-test.py --sensor imx355
python3 /usr/libexec/pixel6a/camera-test.py --sensor imx386
python3 /usr/libexec/pixel6a/camera-test.py --sensor imx363
```

All three commands pass with the signed release 6 RPM on kernel 19. IMX355 returns
`0x0355`, IMX386 returns `0x0386`, and IMX363 returns `0x0363`. Every
selected SLG51000 output reports voltage ready. Each command restores
pin, supply, reset, controller, and protection state. The module uses the
stock per-sensor supply sequence. It has no automatic startup.

The helper checks each output enable value. It restores a partial power
sequence without enabling another output. If a write has an uncertain
result, it requests all selected outputs off. The final matrix read must
be zero. All 792 output and cleanup tests pass. The seventeen saved pin
tests and twelve sensor clock tests also pass. Embedded overlay arrays
have the eight-byte alignment required by libfdt.

The IMX363 ID check uses the current 24.576 MHz clock. This does not qualify
its capture table. Its imported stream settings accept 24 MHz, and stock
uses 26 MHz. The shared PLL stays unchanged. Native CSI transfer, raw
capture, ISP, autofocus, and image quality remain open for all sensors.

## Signed release 6 device result

[COPR build 11620983](https://copr.fedorainfracloud.org/coprs/build/11620983)
uses source commit `158ce36`. The build passes all 792 output and cleanup
cases, seventeen saved pin cases, and twelve clock cases. Host and phone
RPM signature checks pass. Signed installation and RPM file verification
pass. The three packaged ID commands return the expected sensor IDs.
Each test restores hardware state and removes its manual module.

GNOME Camera and its portal and libcamera backends are installed on the
phone. App startup passes. The portal reports no capture device. Stream,
CSI, raw capture, ISP, autofocus, and image quality remain open.

The third normal kernel 19 boot passes with release 6 installed. All three
packaged ID commands pass again after startup. No system service fails.
The manual modules are removed, and protection services remain active.

The next raw capture step needs a native CSI board node. The current
Bluejay kernel Device Tree has no matching CSI node. Audit the imported
driver's named resources, bus clocks, PMU, system MMU, S2MPU, and power
paths before a manual CSI device test. An I2C sensor ID does not qualify
the capture path. Keep camera startup manual during sleep power work.


## Manual CSI identity and power test

Release 7 adds `pixel6a_csis_node` and a temporary CSI board node.
The node uses the existing clocks and the native power domain API.
It has all fifteen named receiver regions and twelve interrupts.
It keeps the current clock rates. It does not enable a sensor.

The power sequence uses the public GS101 PMUCAL table from
`drivers/soc/samsung/exynos-pd-gs101-cal.h` at commit
`aa3faa189b75408646eec0577bb38f0eaab7cc2e` in
`https://github.com/Rocho-EL-Locho/linux-gs101`.
`csis-save.h` keeps the 56 public register addresses, masks, and save order.
These constants are GPL-2.0-only. They contain no device calibration data.
The secure calls use the same checked sequence as the MFC power helper.

The receiver returns `link=4 version=0x05040000` on kernel 19.
Two consecutive reads pass. The native power domain completes three
power-on transitions and four power-off transitions in the repeat test.
The test restores all 56 initial context values and the initial active
power state. All 59 source restore cases pass. The test removes its board
node, receiver, and power helper. Protection services remain active.

Run the packaged test with no other manual camera test active:

```sh
python3 /usr/libexec/pixel6a/csis-test.py
```

The helper requires a successful detach before module removal.
If detach fails, it keeps the module and saved context available.
Do not force module removal. Read the test error before manual recovery.
The receiver has no arbitrary debugfs register write interface.

The CSI domain is active at normal idle with no camera driver bound.
This may add to sleep power use. Its effect needs a matched power test.
The manual test restores this baseline. It adds no startup power policy.
Sensor stream, raw capture, ISP, autofocus, and image quality remain open.


## Signed CSI test and front raw capture

Signed release 7 passes [COPR build 11621107](https://copr.fedorainfracloud.org/coprs/build/11621107)
from commit `d22fdce`. Host and phone signature checks pass.
RPM installation and file verification pass. Its packaged CSI test and
all three packaged sensor ID tests pass on signed kernel 19.

Release 8 adds one bounded front RAW10 pattern test. The manual power
owner keeps the checked physical AVDD and DVDD rails enabled. Temporary
native regulator providers report those real rails to IMX355. The power
owner also holds reset. These providers are limited to the manual test.
They do not qualify an automatic sensor power policy.

The first native sensor probe waits for an unbound supply provider.
Registration of both native provider drivers resolves that dependency.
IMX355 then binds, and the CSI media graph selects link 4 with four lanes.
The native oscillator is 24.576 MHz. The link is 368.64 MHz.
ACPM selects the 134 MHz CAM level. No shared PLL is changed.

Two repeat capture tests pass. Each frame has 3280 by 2464 pixels,
a 4112-byte line pitch, and 10131968 bytes. All 96 Bayer color-bar sample
checks pass. The captured file has the expected eight color bars.
DMA reports a complete frame. The buffer boundary is unchanged.
The MMU interrupt and S2MPU fault status are zero. The MMU translation
bit must be clear before this manual DMA path starts.

The receiver counts WRONG_CONFIG from packets without an image channel.
Its imported driver documents this for embedded data packets. CRC, ECC,
frame size, overflow, and DMA faults stay zero in the quad-pixel tests.
A separate dual-pixel comparison causes overflow and an interrupt flood.
The test rejects this result. Keep the default quad-pixel mode.
Embedded metadata still needs qualification.

After capture, the test unregisters the sensor and its temporary providers.
It removes the sensor graph and controller overlay. It restores reset,
pins, clock references, all sensor outputs, the I/O supply, and the initial
CSI power state and 56 context values. Protection services remain active.
No system service fails.

Run the manual capture test:

```sh
python3 /usr/libexec/pixel6a/csis-test.py --capture-front
```

To keep the test frame, add `--output /absolute/path/front-pattern.raw`.
The path must not exist. The helper writes it with mode 0600.
The frame uses built-in color bars. It does not capture a scene.
Keep generated frames and hardware logs out of Git and COPR.

Rear capture, permanent sensor power control, libcamera processing, ISP,
autofocus, and image quality remain open. GNOME Camera is installed.
It still has no normal capture device. No camera starts automatically.


## Shared front and rear wide-angle test

Release 8 passes [COPR build 11621153](https://copr.fedorainfracloud.org/coprs/build/11621153)
from commit `589c1c6`. Release 9 uses one manual helper for IMX355 and IMX386.
It keeps the sensor supply, controller, clock, and CSI link settings in this
RPM. The builder has no duplicate hardware configuration.

IMX355 uses SLG51000 LDO2 and LDO5 and CSI link 4. IMX386 uses LDO1 and
LDO6 and CSI link 1. Both use the checked S2MPG11 1.8 V I/O supply.
The IMX386 node gives its imported `vdd1` and `vdd4` names the correct
Bluejay physical rails. The Oriole LDO4 mapping is not used.

Both shared-source device tests pass. IMX386 captures 4032 by 3016 pixels
with a 5040-byte line pitch and 15200640 bytes. Its 96 Bayer color-bar
samples pass. Its link is 774.144 MHz, and ACPM selects the 233 MHz CAM
level. Buffer, DMA completion, and memory fault checks pass.
Each test restores hardware state and removes its temporary nodes.

Use the release 9 commands:

```sh
python3 /usr/libexec/pixel6a/csis-test.py --capture imx355
python3 /usr/libexec/pixel6a/csis-test.py --capture imx386
```

To keep a test frame, add `--output /absolute/path/pattern.raw`.
The path must not exist. The test uses built-in color bars.
The earlier `--capture-front` command applies to release 8 only.

IMX363 capture remains open. Its current imported clock table accepts
24 MHz. The board supplies 24.576 MHz, while stock selects 26 MHz.
Correct the sensor timing from documented clock and PLL values before
stream tests. Do not change the shared PLL to make this table fit.
Permanent sensor power, Camera app capture, ISP, autofocus, and image
quality still need implementation and device tests.


## Signed release 9 result and service checks

[COPR build 11621171](https://copr.fedorainfracloud.org/coprs/build/11621171)
builds release 9 from `075d58c`. Host and phone signature checks pass.
RPM installation and file verification pass. Both packaged capture tests
pass before and after normal signed-kernel reboot. Each passes all 96
Bayer samples, DMA completion, buffer boundary, memory fault checks, and
hardware state restoration. Protected startup completes. No system service
fails. Main IMX363 capture and normal Camera app capture remain open.

Release 10 checks each required protection service separately before CSI
setup and after cleanup. The combined systemctl command can succeed when
only one service is active. Five regression cases check complete success
and one inactive service at each position. No sensor or receiver register
setting changes in this update. A local main rear camera trial remains
outside the RPM. It reports a frame-height mismatch and an interrupt flood.


## Main IMX363 manual frame capture

Release 11 accepts the actual 24.576 MHz INCK for IMX363. The existing
full-mode OP PLL uses INCK divided by 4, multiplier 223, and divider 1.
The DDR link frequency is 685.056 MHz. The Sony 8.8 INCK field is written
after the existing mode table. The new clock exposes only the checked
4032 by 3024 mode with four lanes. The initial pixel-rate lookup now uses
the correct lane configuration. No shared PLL is changed.

The manual power owner holds the five checked SLG51000 outputs and the
S2MPG11 I/O supply. Native providers report the held LDO3 and LDO6 rails.
The main sensor uses CSI link 0. No voltage or OTP register is changed.

The built-in main color-bar pattern causes VRESOL_MISMATCH and an
interrupt flood. Its DMA buffer is empty. Disabling the pattern through
the native V4L2 control delivers a nonempty RAW10 frame. The fault remains
open. No error interrupt or DMA fault check is bypassed.

The exact release 11 source passes the main frame test and both existing
color-bar tests on signed kernel 19. The main frame has 4032 by 3024 pixels,
a 5040-byte pitch, and 15240960 bytes. DMA completion, buffer boundary,
MMU and S2MPU checks, and full hardware restoration pass. Image quality is
not checked. Front and wide-angle tests still pass all 96 Bayer samples.

```sh
python3 /usr/libexec/pixel6a/csis-test.py --capture imx363
```

This command captures a scene with the main sensor pattern disabled.
Add an absolute output path only to keep the frame. It must not exist.
The file mode is 0600. Keep scene frames and device logs private.
Permanent power control, continuous capture, Camera app integration,
ISP, autofocus, and image quality remain open. No sensor starts at boot.


## Signed release 11 result

[COPR build 11621276](https://copr.fedorainfracloud.org/coprs/build/11621276)
publishes release 11 from `1333a65`. Host and phone signature checks, RPM
installation, and file verification pass. All three packaged capture tests
pass before and after normal kernel 19 reboot. CSI identity and repeat
power transitions pass. Protected startup completes. No system service
fails. Front and wide-angle tests retain all 96 Bayer color-bar checks.

The main rear test delivers 15240960 bytes. It checks a nonempty buffer,
complete-frame DMA, buffer boundary, and zero MMU and S2MPU faults. It does
not check image quality. All 56 CSI context values and the initial power
state are restored. Sensor supplies, pins, clocks, controllers, and
temporary nodes are restored or removed. Camera I/O is disabled afterward.

GNOME Camera and its portal and libcamera backends are installed. No normal
app capture device is ready. Permanent power control, continuous capture,
ISP, autofocus, and image quality remain open. No sensor starts at boot.
The active CSI idle domain still needs a matched sleep power measurement.
No scene frame, proprietary blob, or device key is published.

## Continuous capture and processed preview

Camera release 15 adds a manual 30-second session. It holds only the
selected sensor supplies. The session stops video before it removes the
sensor graph and restores pins, supplies, and the CSI context. No sensor
starts automatically.

Run one test as root:

```sh
python3 /usr/libexec/pixel6a/camera-stream-test.py imx355
python3 /usr/libexec/pixel6a/camera-stream-test.py imx386
python3 /usr/libexec/pixel6a/camera-stream-test.py imx363
```

Each test checks 20 full-size RAW buffers, three 640 by 480 RGB frames
through libcamera, and three preview buffers through GStreamer. It checks
frame sequence, timestamp, payload size, the memory guard, and memory
fault status. Front and wide-angle color bars receive 1920 pixel checks
per test. Main rear capture checks frame size and nonempty data.

The private `pixel6a-libcamera` package supplies the tested full sensor
modes and software image processing. Smaller native front modes failed
with a CSI frame error. No fault check is disabled. Software processing
uses the full sensor mode to produce a smaller preview.

These tests pass on the phone. Automatic sensor power, normal Camera app
capture, focus, color, exposure tuning, and sleep power remain open.

## Controlled Camera app capture

All three sensors pass Camera app JPEG capture and GStreamer decode
with signed camera 15, libcamera 0.7.2-2, and runtime 38. The normal user
runs Camera with the existing desktop Mesa and Cairo settings. The test
restarts WirePlumber after the complete sensor graph is present. It stops
WirePlumber before temporary module removal and restarts it after cleanup.
Each session also passes 20 RAW buffers and complete state restoration.
All test photos are removed.

Automatic sensor power and graph discovery remain open. A monitor started
before graph completion does not provide a ready app viewfinder. Inspect
graph publication and hotplug handling before automatic camera startup.
Image tuning, autofocus, and camera sleep power need further validation.

## Complete graph publication and removal

Camera 16 publishes the media device only after the sensor links and
subdevice nodes are ready. It removes the media device and RAW video node
before the manual sensor session ends. The script waits at most three
seconds for asynchronous monitor cleanup before module removal.

Private libcamera 0.7.2-3 registers GS101 camera removal with its camera
manager. This closes references held by the WirePlumber camera monitor.
The other simple pipeline devices keep their existing behavior.

The locally compiled pair passes Camera app JPEG capture and decode on
IMX355, IMX386, and IMX363 without a WirePlumber restart between sessions.
Each session also passes 20 RAW buffers, memory fault checks, module
removal, and complete hardware restoration. One WirePlumber process
serves all three sessions. All test photos are deleted. Signed package
installation and normal reboot are the next checks.

Automatic sensor power remains open. The current PMIC module holds the
selected supplies for a bounded manual session. Its supply provider has
no enable or disable operation. It cannot support normal app startup.
The next implementation needs a native SLG51000 regulator provider,
checked boost, buck, and chip-select ownership, sensor reset and clock
control, and complete power-off after the last sensor stops. Keep factory
voltages fixed. Test failure cleanup and idle power before startup.

## Sensor file lifetime fault

The signed camera 16 repeat test finds a kernel use-after-free during
IMX386 subdevice close. The driver frees its sensor state when the I2C
client is removed. The camera monitor can close its subdevice file later.
A further close then faults in `subdev_close`. The normal reboot restores
both SSH paths. Protection services stay active during recovery.

Camera 17 gives IMX363 and IMX386 one driver reference and one registered
subdevice reference. Final state and control cleanup occurs after both
references are released. Kernel 20 adds the same fix for IMX355. It also
clears the V4L2 device-node pointer before the release callback, which can
free the containing sensor. This change prevents a write after release.

The three drivers compile. Source tests pass both release orders,
registration retries, failed probe cleanup, and V4L2 final-release order.
Signed builds and device repeat tests are the next checks. Camera 16 is
not a completed cleanup checkpoint. Automatic sensor power remains open.

## Signed lifetime fix device tests

Kernel 20 build 11621634 and camera 17 build 11621635 pass. Host and
phone signature checks pass. Installed module and library files pass
verification. Kernel 20 RAM boot matches the installed image.

IMX355, IMX386, and IMX363 each pass two Camera app captures and two
sets of 20 RAW buffers. All six JPEG files decode and are deleted.
WirePlumber keeps PID 2180 with no restart. Camera nodes and temporary
modules are removed. Supplies, pins, controllers, and all 56 saved
CSI values are restored. MMU and S2MPU fault status remain zero.
No kernel fault or failed system service is found. GNSS version and
state restoration pass after capture. Normal boot verification passes.

Camera 16 is not the cleanup checkpoint. Use camera 17 with kernel 20
for the lifetime fixes. Automatic sensor power, autofocus, image
quality, and sleep power remain open.

## Persistent kernel 20 camera checkpoint

Kernel 20 is installed in boot_a. The full partition readback matches
the tested image. Normal boot passes. Camera 17 and private libcamera
0.7.2-3 are installed. On this boot, each sensor passes 40 RAW buffers,
three libcamera RGB frames, three GStreamer preview buffers, and one
Camera app JPEG capture and decode. All test photos are deleted.
WirePlumber has no restart. No camera node or temporary module remains.
No kernel fault or failed system service is found. Hardware restoration,
GNSS startup, and protection services pass after camera tests.

Automatic sensor power, focus, image tuning, and sleep power remain open.
Front and wide-angle tests use sensor color bars. Main capture uses
scene data. No physical image-quality result is claimed.

## Native front and main camera startup

Camera 24 and runtime 46 register IMX355 and IMX363 in one media graph.
The native sensor drivers control reset, clock, and supplies. The shared
PMIC owner permits one powered sensor at a time. It uses the tested factory
voltage values and ordered output sequence. Supplies turn off after capture.
The runtime service checks both saved pin states and uses automatic CSI
link selection. Checked stop removes the graph before sensor power cleanup.
A failed cleanup keeps the module and its hardware references.

The main sensor passes 20 full-size RAW10 buffers, three processed RGB
frames, three GStreamer buffers, and Camera app JPEG capture and decode.
The combined graph passes repeated RGB capture from both sensors and
complete hardware restoration. Both sensors pass Camera app JPEG capture
and decode. Four switches in one app session pass after the power handoff
fix. CSI link and native power owner match each active sensor. The front
rotation stays at the confirmed
270-degree setting. Main orientation is confirmed in the following update.

Four faults were corrected. Main clock-start errors were lost. The driver
now returns the error and restores reset and supplies. The combined overlay
added the CSI ports node twice. It now uses one fragment. The old startup
helper forced CSI link 4 for every capture. It now selects each sensor's link.
The front driver kept supplies on for one second after stream stop. An
immediate main-camera start returned EBUSY. CSI now completes the sensor
runtime suspend before stream stop returns. It reports power-off errors.

Source tests pass 144 supply order and failure cases, six main sensor power
cases, six CSI power handoff cases, and fifteen graph removal cases. The compiled overlay has one CSI
ports node and two sensor endpoints. Native wide-angle power, autofocus,
image tuning, and camera sleep power remain open. No calibration data or
proprietary firmware is included.

## Signed native startup checkpoint

Signed camera build [11622598](https://copr.fedorainfracloud.org/coprs/build/11622598)
and runtime build [11622599](https://copr.fedorainfracloud.org/coprs/build/11622599)
pass. Host and phone signature checks pass. Both RPMs are installed.
Normal reboot starts both sensors on kernel 20. The service is enabled
and active. Three app JPEG captures and decodes and four further switches
pass on this boot. Sensor power owner and CSI link match the active sensor.
Supplies turn off after every test. Package files and the running kernel
image pass verification. WirePlumber has no restart. Protection services
remain active. No system service has failed.

The saved Camera app selection did not always select the requested sensor
in tests. Its switch button passes repeated selection checks. Physical
main-camera orientation is checked in the following update.

## Main-camera orientation

The user confirms main-camera live preview and requests a 90-degree
clockwise turn. Camera 25 sets main sensor rotation to 270 degrees in all
three stream overlays. The native driver exposes the read-only rotation
control. The front setting stays at 270 degrees. The compiled graph checks
both values. A local main-camera JPEG has EXIF orientation 6 and decodes.
This value specifies a 90-degree clockwise display turn. Sensor supplies
turn off after capture. Runtime 47 requires camera 25.

The user confirms that the main-camera preview is upright with this
setting. Source commit `8da4dc8` is pushed. Signed camera build
[11622631](https://copr.fedorainfracloud.org/coprs/build/11622631) and runtime
build [11622654](https://copr.fedorainfracloud.org/coprs/build/11622654) pass.
Host and phone signature checks pass. Camera 25 and runtime 47 are installed.
Normal reboot starts both native sensors on kernel 20. Package file
verification and protection checks pass. No system service has failed.
The user confirms that both cameras work on the signed packages.

Signed camera 25 passes three app JPEG captures and decodes and four
front/main switches. A further main JPEG after the runtime 47 reboot has
EXIF orientation 6 and decodes. Supplies turn off after capture.
WirePlumber has no restart. Saved app selection can still change during
startup discovery. Switching after discovery passes. Native wide-angle
power, autofocus, image tuning, and camera sleep power remain open.
