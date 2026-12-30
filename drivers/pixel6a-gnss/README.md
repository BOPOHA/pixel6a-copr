# Pixel 6a GNSS preparation

This package provides two manual modules for
`7.3.0-pixel6a.fc45.aarch64`. One adds a dedicated SPI5 test node.
The other checks GPIO state, performs a timed handshake, and can read
one SSI frame. It has no startup service. It does not load firmware.

## Source

Google Broadcom GPS source is pinned at
`f0c16ad0a6db43a0e043e8deba287fd8c59daf30`:

- `bcm_gps_spi.c`
- `bcm_gps_spi.h`

Source: `https://android.googlesource.com/kernel/google-modules/gps/broadcom/bcm47765/`.
Board wiring comes from `dts/gs101-common-gps.dtsi` and
`dts/gs101-slider2-gps.dtsi` in Google's GS101 Device Tree,
tag `android-16.0.0_r0.9`. Bluejay includes both files.
Source: `https://android.googlesource.com/kernel/devices/google/gs101/`.

The test uses SPI5, chip select 0, and SPI mode 3. The dedicated GPIO
chip select is `gpp10-3`, active low. Native SPI5 uses `gpp10-0` through
`gpp10-2` for the bus. The transfer test uses 1 MHz. The board limit
remains 26 MHz. Google uses full-duplex SSI READ command `0x70` with a
two-byte little-endian length. The test uses that same header.

| Signal | GPIO | Active level |
| --- | --- | --- |
| MCU request | gpp1-1 | High |
| MCU response | gpp0-0 | High |
| Host request | gpa6-4 | High |
| Standby | gpp0-2 | Low |

The driver code and Device Tree are original and use GPL-2.0-only.
The header build script uses MIT. No firmware or location data is included.

## Test order

Install a signed COPR test RPM before device tests. Use the exact kernel
ABI. Allow an extra sixty seconds for SSH before manual recovery. Keep SSH
and protection services active. Do not add an automatic recovery reboot.
First add the test node and read GPIO state:

```sh
insmod "$(modinfo -n pixel6a_gnss_node)" enable=1
insmod "$(modinfo -n pixel6a_gnss)" enable=1
cat /sys/module/pixel6a_gnss/parameters/{gpio_state,restored}
rmmod pixel6a_gnss
```

The node module requires the USI5, I2C5, UART5, and SPI5 nodes to be
disabled. It stops if another function is active. It enables the
dedicated SPI controller only for the manual test. No normal driver
matches the new test-compatible string. The GPIO test makes no GPIO
direction or value changes. Values are logical values. Their order is
MCU request, standby, MCU response, and host request.

Then run the separate handshake test:

```sh
insmod "$(modinfo -n pixel6a_gnss)" enable=1 wake=1
cat /sys/module/pixel6a_gnss/parameters/{handshake,restored}
rmmod pixel6a_gnss
```

It requires MCU request low, standby asserted, and both response lines
set as inputs. It first drives standby asserted and enables the three
checked GNSS supplies. It then releases standby and raises MCU request.
Stock GPS settings require a 250 ms delay after standby release. The test
waits for that delay and checks both driven GPIO values. It polls MCU
response at most 100 times, with a 500 ms deadline. It retries
MCU request after each 20 failed polls, as the Google driver does.
It restores GPIO directions, output values, and supply state on success
and on error. The supply checks reject missing or dummy regulators and
voltages other than the checked 1.2 V core and 1.8 V RF and auxiliary
settings. No voltage setting is changed.

Only after the handshake, run the separate receive test:

```sh
insmod "$(modinfo -n pixel6a_gnss)" enable=1 wake=1 receive=1
cat /sys/module/pixel6a_gnss/parameters/{handshake,transport,status,announced,received,restored}
rmmod pixel6a_gnss
rmmod pixel6a_gnss_node
```

The receive test reads a three-byte SSI header, then at most 32 payload
bytes. It rejects the SSI protocol-error bit and a length above the
Google frame limit. It sends no firmware or application command.
The SSI read header and clock bytes are the only transmitted data.
Payload bytes stay in a read-only module parameter for local checks.
Do not put location data or raw device records in public reports.

`transport=Y` reports a completed SSI transfer with checked status and
length. It does not prove satellite reception or a position fix.
The chip can return no payload before firmware and application startup.
Remove the transport test module before the node module.

## Status and next stage

Both aarch64 modules compile and link with Clang and `W=1` against the
exact stable kernel development files. Their kernel versions and empty
device aliases passed. The overlay compiles and applies to the builder's
stable kernel DTB. On 26 December 2026, the test node loaded and unloaded
on the phone. GPIO preflight returned EOPNOTSUPP. The native Samsung
GPIO driver has no direction-read handler. Handshake and receive were
skipped. No startup setting was added.

The stable kernel has `CONFIG_GNSS` disabled. This package does not provide a
GNSS class device, gpsd integration, firmware loading, or a satellite
fix. Test the controller, GPIOs, and handshake first. Then add the native
GNSS interface and stock firmware path. Keep proprietary data out of Git.

## Corrected GPIO preflight

Kernel release 3 reads GPIO direction for PERIC banks. The repeated
GNSS test reached host request on GPA6 and returned EOPNOTSUPP.
No handshake or SPI receive started. The test modules were removed.
SSH, Phosh, CPU protection, charge policy, and protected audio stayed active.
Kernel release 4 also enables direction reads for GPA6. GSA stays excluded.
GNSS release 2 requires that kernel and reports each GPIO direction and
logical value. Repeat the read-only check before handshake and receive.

Kernel release 4 passed the RAM boot and all four GPIO direction reads.
The first wake test returned ETIMEDOUT. GPIO restoration and phone health
checks passed. The saved stock Device Tree confirms the GPIO wiring and
SPI feedback delay one. Release 3 adds that delay and the stock MCU request
retry sequence. Repeat the handshake before any SSI receive test.

The stock GPS settings set `CustGpioDelayMs` to 250. Release 4 waits
250 ms after standby release before MCU request. It reads back both
driven GPIO directions and values. Stock LHD names the retained
`/vendor/firmware/SensorHub.patch` file. It is 336212 bytes. No firmware
was loaded or included in this package. Native firmware startup and a
satellite fix remain separate work.

Release 4 passed GPIO reads and output readback. MCU wake still returned
ETIMEDOUT after 100 polls and four retries. All three native GNSS supplies
were disabled. Google keeps S2MPG11 LDO9S, LDO10S, and LDO11S always on.
They supply GNSS core, RF, and auxiliary power. Release 5 obtains the
corresponding native regulators by their checked Bluejay names and adds
one enable reference for each manual wake test. It removes only those
references after GPIO restoration and checks the saved enable states.
The read-only GPIO test does not change supply state. No startup service
or firmware loader was added.

## Release 5 device tests

COPR build 11600623 passed. RPM signatures passed on the host and phone.
The manual tests used kernel release 4 in RAM. GPIO reads passed. MCU wake
passed on the first poll with the three supplies enabled. This confirms
that missing GNSS power control blocked the earlier wake tests.

The separate SSI test passed its handshake and read a header with status
zero and length zero. No payload was received. No firmware or application
command was sent. This checks the manual transport path. It does not prove
firmware startup or satellite reception.

GPIO directions, output values, and supply enable states were restored.
The three supplies returned to disabled. Both modules were removed. USI5,
I2C5, UART5, and SPI5 returned to disabled. SSH, Phosh, CPU protection,
charge policy, and protected audio stayed active. The recovery timer was
stopped after those checks. Manual overlay removal still logs property
memory leak warnings. No automatic startup was added.

Runtime release 4 supplies `pixel6a-gnss-check.service`. Its preset enables
the tested wake and SSI header check at boot. The service removes both
modules and restores supply and GPIO state. Its normal reboot test passed.
Firmware startup, the native GNSS interface, and a satellite fix remain
open. The GNSS RPM still has no device alias or direct automatic loading.

## Release 6 receive checks

Release 6 rejects an oversized length in the second SSI header. The first
header already had this check. The previous second header could accept an
invalid length and report only the first 32 bytes. Both headers now reject
a length above 8189 bytes before data are accepted.

Nine C tests execute the receive function from the driver source. They
cover both header limits, protocol error bits, SPI failures, empty data,
and valid bounded data. The oversized second-header test fails with the
release 5 source and passes with release 6. Both modules compile with
Clang and `W=1` against kernel release 16.

The candidate module passed the phone test on 29 December 2026. MCU wake
and SSI transport passed. The header returned status zero and length
zero. GPIO and supply state were restored. Both test modules were removed.
Wi-Fi LAN traffic, SSH, Phosh, and protection services remained available.
This test did not load firmware or produce a satellite fix.


## Manual BBD synchronization, 30 December 2026

Release 7 source adds `synchronize=1`. It requires `wake=1`. The default is
false. Startup checks keep their existing receive test. No firmware is
included or started. No new service or Linux GNSS class is added.

The manual test sends 32 autobaud bytes in two SSI stream writes. It sends
one BBD synchronization request with ID one. It checks the reply framing,
CRC-8, internal flag, payload length, and ID. It stops after 100 receive
polls. It restores GPIO and supply state on success and failure.
The reply check accepts one complete frame within the bounded 32-byte
sample. It is not a continuous stream parser or firmware loader.

The wire format is public. Google source commit
`f0c16ad0a6db43a0e043e8deba287fd8c59daf30` defines full-duplex SSI commands.
The BBD request and reply are documented at commit
`892cef589a83ec7222384b2ee26f229ae9a964a6` in
`https://github.com/omnipha/linux-samsung-s10-exynos9820`, file
`Documentation/beyond2lte/gnss-bcm4773.md`.
The public `ETCHDEV/bcm47765-gnss` test at commit
`1778947d755f169f33ac20b0108a34d2f626aee0` uses the same request.
Its BCM47765 device test is still open. Do not assume that this receiver
will reply before firmware startup.

The exact kernel 18 development files compile the module with Clang and
W=1. Nine receive tests and fourteen synchronization and write tests pass.
The tests use the actual C functions and the public golden reply.

The first device test reaches MCU wake but its 35-byte SPI write times out.
The native controller selects its interrupt path above 32 bytes. This
transfer path remains unqualified. The second test uses valid shorter SSI
stream writes. All 45 payload bytes are sent. One hundred receive polls
return no synchronization reply. GPIO, the three supply states, the USI
controller state, and protection services are restored. No new module
remains loaded. These results do not prove firmware startup or a fix.

A read-only stock inventory finds `/vendor/bin/hw/lhd`,
`/vendor/bin/hw/gpsd`, and `/vendor/firmware/SensorHub.patch`.
The programs require `/system/bin/linker64` and Android libraries.
Stock gpsd also needs sensor-service and RIL integration.
Copying the firmware alone cannot provide GPS support. Keep these private
files out of Git and COPR. Do not start another SIT reader.


## SPI polling correction

A diagnostic copy of the native driver tests only the disabled Bluejay
GNSS controller. The 35-byte interrupt transfer stops with TX FIFO level
34, RX level zero, and no interrupt. The existing polling path completes
the same transfer with RX level 35 and TX level zero. It sends all 45
startup payload bytes, but still receives no valid BBD reply.

The native driver selects polling when the Device Tree has no DMA channels.
Its PIO path ignored this setting above 32 bytes. Kernel 19 source corrects
that selection. Normal interrupt mode, DMA selection, and error IRQ handling
stay available. Sixty-four transfer-selection tests pass. The old source
fails the polling regression. This correction fixes the measured transfer
fault. It does not provide firmware startup or a satellite fix.

The temporary controller and GNSS modules are removed. GPIO values, all
three supplies, and USI state return to their saved state. The later signed kernel 19 test is recorded below. Keep the short-write
limit until firmware startup passes. No persistent GNSS application service
is enabled.

## Signed package build

Release 7 passes signed COPR build
[11620835](https://copr.fedorainfracloud.org/coprs/build/11620835).
It requires kernel release 19. Signed installation and two normal kernel
boots pass. Source and build results do not prove full hardware support.


The signed GNSS 7 test on kernel 19 completes all 45 transmit bytes.
The MCU handshake and empty SSI transport check pass. One hundred bounded
polls receive no valid synchronization reply. The module returns a timeout
and restores all three supplies, GPIO, and controller state. No SPI transfer
timeout occurs. Firmware startup and satellite positioning remain open.
The runtime keeps its existing empty-header check. It does not start a GPS
application or leave the manual synchronization module loaded.

A separate temporary node test adds the native controller clock-request
property. All 45 startup bytes still transfer, but one hundred polls return
no reply. Supply, GPIO, and controller restoration passes. This comparison
does not fix firmware startup. The temporary change stays outside the RPM.


## Single-transfer autobaud comparison

A local kernel 19 comparison sends the 32-byte autobaud sequence in one
35-byte SPI transfer. The MCU wake handshake passes on its first poll.
All 45 startup bytes are sent. One hundred receive polls still return no
synchronization reply. The timeout is the BBD reply deadline. The SPI
transfer has no timeout.

All three supplies, GPIO values and directions, and controller state are
restored. Both manual modules are removed. No system service fails. This
comparison stays outside the RPM because it does not fix startup. Firmware
startup, useful payloads, Linux GNSS integration, and satellite positioning
remain open. No cellular traffic or location test was run.

## BBD startup and chip version

Release 8 preserves BBD frame state across SSI reads. It accepts multiple
frames in one read. The previous parser discarded a frame after one read
and returned after the first reply. This lost the version reply when it
followed an acknowledgement or crossed an SSI read boundary.

The receiver passes startup and the public version request on the phone.
It reports ASIC `0x4776a00c`, ROM `0x063c3b05`, and patch level zero.
Five diagnostic power cycles and three clean source cycles pass. Each
cycle restores all supplies, GPIO values and directions, and controller
state. The clean tests use no diagnostic register command.

Runtime 37 provides the manual test:

```sh
/usr/libexec/pixel6a/gnss-check.sh --startup
```

The normal boot check keeps its single SSI header read. No receiver stays
on after the check. This milestone proves SPI transport and BBD startup.
It does not provide a satellite position. Linux GNSS integration, firmware
loading, and position processing remain open. No proprietary data is
included in the RPM.

The public protocol reference is `ETCHDEV/bcm47765-gnss`, commit
`bebb919cf2719baaaadcd24755a88d2d000983e0`.
