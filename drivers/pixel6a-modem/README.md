# Pixel 6a modem

This package provides read-only modem resource checks and an offline Exynos
SIT frame codec for `7.3.0-pixel6a.fc45.aarch64`.
Release 10 includes the CP boot port, extended packet channels, and native
packet upload and download queues. It has no startup service.

## Source

Google Samsung radio source is pinned at
`a8976934fe7f396627f9900958eb1457a74ebcca`:

- `s51xx_pcie.c`
- `boot_device_spi.c`
- `modem_ctrl_s5100.c`
- `include/exynos_ipc.h`

Source: `https://android.googlesource.com/kernel/google-modules/radio/samsung/s5300/`.
This repository includes the S5100 control path used by Bluejay.
Board setup comes from `dts/gs101-cp-s5200-sit.dtsi` in Google's GS101
Device Tree, tag `android-16.0.0_r0.9`.
Source: `https://android.googlesource.com/kernel/devices/google/gs101/`.
The driver and codec code are original and use GPL-2.0-only.

The modem uses PCIe channel 0. Its first boot transfer uses SPI9,
chip select 0, with a board limit of 2.15 MHz. It uses authenticated
firmware, shared memory, mailbox control, and SIT framing.
It is not a USB modem. No firmware or calibration data is included.

## SIT codec

The codec checks little-endian sync `0xabcd`, the 12-byte header,
the 16-bit frame length, and padding to eight bytes. It checks all
buffer limits before it reads payload data. It supports one complete
frame. It returns `-EOPNOTSUPP` for fragmented frames.
It reports frame sequence, channel, channel sequence, and payload length.
The encoder clears reserved header and padding bytes. It also supports
an input payload that overlaps the output buffer.

The test uses fixed byte vectors and invalid, truncated, and maximum
size frames. It checks the 65535-byte wire length and 65536-byte padded
buffer limit. These tests run without hardware. The codec is not yet
connected to DMA queues or a WWAN device.

## Device test

Install a signed COPR test RPM before device tests. Use RAM boot and a
separate 180-second recovery timer. Keep SSH and protection services active.

```sh
insmod "$(modinfo -n pixel6a_modem)" enable=1
cat /sys/module/pixel6a_modem/parameters/{controller_present,controller_active,cpif_present,found,codec_valid}
cat /sys/module/pixel6a_modem/parameters/{spi_controller_present,spi_controller_active,spi_driver_bound,spi_clock_mask,spi_clock_error}
cat /sys/module/pixel6a_modem/parameters/{hsi1_present,hsi1_active,memory_region_mask,reserved_memory_mask}
cat /sys/module/pixel6a_modem/parameters/{device_id,revision,command,bar_lengths,msi_capability,msix_capability}
rmmod pixel6a_modem
```

The module first checks a local synthetic SIT frame. It then checks
whether the modem PCIe controller and CP interface nodes exist.
The controller must use the channel 0 ELBI address, `0x11920000`.
The resource test checks the controller address. The manual PCIe driver
uses the public community modem compatible string.
It checks the native SPI9 node at `0x10d20000`, its parent status,
its bound driver, and both clock handles. Clock lookup does not read
clock rates or enable clocks.
It checks the native HSI1 clock provider. It compares the four stock
shared-memory nodes with early reserved-memory records.
Inherited flat Device Tree reservations are a separate check.
A zero node mask does not mean the physical memory is free.
`spi_clock_mask=3` means both clock handles resolved.
`memory_region_mask=15` means all four exact regions are in the Device Tree.
`reserved_memory_mask=15` means all four also have reserved-memory records.
These masks do not prove modem boot or CP interface attachment.
It reads configuration only from an existing Samsung endpoint below
the modem controller. It does not scan or enable a PCIe link.
It does not write PCI configuration, map a BAR, set bus mastering,
allocate an interrupt, write shared memory, or send a mailbox command.
It does not touch the Wi-Fi controller.

`codec_valid=Y` means the local codec check passed. `found=N` means no
modem endpoint was found. This is a missing hardware dependency result,
not a modem function pass. Kernel releases through 5 have no native modem PCIe controller, HSI1
provider, or named CP memory nodes. SPI9 exists with disabled status.
Kernel releases 7 and 8 supply these native resources.

## Status and next stage

The aarch64 module compiles and links with Clang and `W=1` against the
exact stable kernel development files. Its kernel version and empty device
aliases passed. Codec vectors and buffer limits passed with AddressSanitizer
and UndefinedBehaviorSanitizer. On 26 December 2026, the synthetic codec
passed on the phone. Controller, CP interface, and endpoint checks
returned absent. No modem was started.

Kernel releases through 5 have `CONFIG_WWAN` disabled. Release 6 enables it. The native modem PCIe node,
protected power sequence, authenticated boot, mailbox and DMA queues,
fragment handling, WWAN ports, ModemManager, calls, and data remain open.
Do not enable the unused controller from this preparation test.
Add each dependency as a separate hardware test. Keep firmware and all
modem calibration partitions unchanged until the boot path is verified.

## Dependency order

1. Add and test the native HSI1 clock provider and PCIe channel 0 resources.
2. Preserve the four inherited stock CP memory reservations. Add native
   named memory nodes during early boot. A runtime overlay cannot create
   early reserved-memory records or reserve memory already in use.
3. Enable SPI9 in a separate test. Check USI mode, pin state, and cleanup.
4. Add protected CP power and reset control. Keep Wi-Fi channel 1 unchanged.
5. Integrate authenticated firmware boot, mailbox control, and DMA queues.
6. Add WWAN ports and test calls and data.

Do not enable the modem controller or send boot data from this resource test.

## Native resource inspection

On 27 December 2026, read-only checks on kernel release 5 found SPI9 at
`/soc@0/usi@10d200c0/spi@10d20000`. Both the USI parent and SPI controller
are disabled. Linux SPI bus numbers are assigned at startup. Do not use
a Linux bus number to identify the stock SPI9 controller.

The native Device Tree has no PCIe channel 0 controller, HSI1 clock
provider, CP interface node, or named CP shared-memory nodes. The current
PCI list contains the Wi-Fi root bridge and endpoint on channel 1.

All four stock CP physical memory regions are already reserved. The kernel
Device Tree handoff copies stock reservations into the flat reservation
table. A read-only table check returned mask 15. `/proc/iomem` lists all
four ranges as reserved. Keep those reservations when adding native nodes.
Missing named nodes do not mean these physical ranges are free.

## Release 2 device result

Signed COPR build
[11601022](https://copr.fedorainfracloud.org/coprs/build/11601022)
passed Clang module compilation with `W=1`, exact kernel version checks,
empty device alias checks, and SIT codec vectors. Host sanitizer checks
also passed. Signatures passed on the host and phone.

Two manual tests passed on kernel release 5. SPI9 clock mask was 3, with
errors `0,0`. SPI9 stayed disabled and unbound. The modem controller, HSI1
provider, and CP interface remained absent. Both native memory masks were
zero. The separate inherited reservation check returned mask 15.

The PCI list stayed unchanged and Wi-Fi stayed connected. Both tests
removed the module and stopped the recovery timer after health checks.
Phosh, protected audio, CPU protection, charge policy, GNSS, RTC, and
boot-slot confirmation checks passed. No kernel warning or fault appeared.
No system or user services failed. No modem startup was enabled.
These results qualify the read-only resource check, not modem operation.

## Release 3 manual boot port

Release 3 adds the pinned Google S5100 CP interface and SPI boot driver.
The port uses Linux 7.3 GPIO descriptors, timers, and network devices.
It keeps the stock physical GPIO levels and reports probe errors without
a kernel panic. CP diagnostics use the native kernel log. The optional
CP trace path stays disabled. Firmware and modem calibration stay on
the phone. No firmware is included in Git or COPR.

Kernel release 6 provides HSI1 clocks and the four named CP memory regions.
The PCIe node stays disabled until the manual bus test. Wi-Fi vendor
release 2 supplies the manual channel 0 match and MSI handler.

The overlay tool reads exact native phandles. It uses the live SPI bus
number because Linux does not retain the stock SPI9 number. The tool
prepares separate bus and CP interface overlays. The manual modules keep
these overlays until reboot. Keep a separate 180-second recovery timer.

All 21 CP source files pass the exact kernel header check. The core module
passes the object link check. Signed COPR build 11601345 passes. The SPI-only device test passes.
CP boot and data tests remain open.
This is a boot port for testing. It is not a qualified modem release.

## Manual SPI test

The SPI stage can run on kernel release 5. It adds the SPI9 controller and
boot client. It does not start PCIe or change modem power and reset.
Use a separate recovery timer. Reboot after the test. Do not remove a live
overlay or its module.

```sh
systemd-run --unit=pixel6a-test-recovery --on-active=180 \
    --timer-property=AccuracySec=1 /usr/bin/systemctl reboot
install -d -m 0755 /usr/lib/firmware/pixel6a
/usr/libexec/pixel6a/prepare-modem-nodes.py spi > /run/modem-spi.dts
dtc -@ -I dts -O dtb -o /usr/lib/firmware/pixel6a/modem-spi.dtbo /run/modem-spi.dts
modprobe boot_device_spi
modprobe pixel6a_modem_spi enable=1
```

## Manual CP boot test

Kernel release 6 did not restore USB in its first RAM test. Kernel release 7
removes automatic modem GPIO direction reads and restores USB. HSI1 and
all four named memory records pass. The first PCIe probe found an address
translation error. Kernel release 8 uses the root bus for the PCIe window.
Release 5 overlay tools use that root node. Full bus and CP boot tests remain
open. Keep the saved boot image in slot A.

The package has no automatic modem service. The input reader uses the stock
Device Tree, `modem_a`, `efs`, `persist`, and `modem_userdata`. It opens stock
partitions read-only. It checks the firmware section checksums and required
private input sizes. The stock NV sidecar checksum format is not documented.
The reader does not claim that those sidecar checksums passed.

Private inputs stay in `/run/pixel6a-modem` with directory mode `0700` and
file mode `0600`. Keep firmware, calibration, CP identities, and signatures
out of Git and COPR. The current manual test uses stock slot A.

The boot client uses the S5123 SPI boot mode. It downloads the seven stock
sections and checks each real CP acknowledgement. It then checks real
baseband-version and SIM-status SIT responses. A passed offline codec test
cannot qualify these hardware steps. Calls and mobile data need further
userspace work after CP startup.

The protocol reference is public GPL source
[`akita-hwe/exynos-modem`](https://github.com/akita-hwe/exynos-modem), commit
`7a9e22bac7500766e0b74aa0e18bba03fd4413e8`. The S5300 PCIe boot procedure
is not used for the S5123 SPI transfer.

Release 6 closes the SIT port after its two response checks. The boot
port stays open. ModemManager or mm-sit-tool can then own the SIT port.
Keep one reader for each control port.

Release 7 uses `/dev/umts_ipc0` for SIM 0. The kernel 8 RAM test passed
SPI startup, the PCIe root bus, CP interface creation, CP power, and the
SPI boot transfer. PCIe found endpoint `144d:a5a5` on domain 1.
The first CP endpoint probe instead matched a Samsung root port. It
changed BAR resources and then used a missing upstream port. The kernel
reported a fault. Release 7 rejects bridges and other domains. It keeps
the BAR address and size assigned by Linux. Hardware retesting is open.
No complete CP firmware boot or mobile data test has passed.

## Extended packet channels

Bluejay uses native packet channels 181 through 210. The CP interface build
profile enables `CONFIG_CH_EXTENSION`. Without this setting, the driver
classifies these channels as control channels. A data bearer can connect,
but packet transfer fails. The RPM test checks both native channel functions
with the actual build profile and Device Tree binding constants.

## Native packet queues

Bluejay uses separate shared memory queues for packet upload and download.
The build enables `CONFIG_CP_PKTPROC` and `CONFIG_CP_PKTPROC_UL`.
Control messages use separate queues. CP boot, SMS, and data bearer setup
can pass without these packet paths. The driver keeps the stock packet
memory layout. DIT and the optional IOMMU path stay disabled.

Release 10 passes the signed COPR build and a normal phone reboot. LTE DNS
and HTTPS pass through the modem interface. SMS sending and reception pass.
The successful internet check used 9,215 interface bytes. No speed test was
run. The first APN change can cause a new registration and need a second
connection. Calls, IMS, 2G packet service, and long-term stability remain open.

## Release 11 sleep handshake

The modem now changes AP-active during normal device suspend.
The wake worker can finish and release the PCIe link before new requests
are deferred. A one-second wait limits this step. A busy modem keeps its
wake request and restores AP-active. A final noirq check rejects a new
wake request. Normal resume restores AP-active and processes deferred work.
The early PM notifier no longer defers work before this handshake.

Signed COPR build [11602759](https://copr.fedorainfracloud.org/coprs/build/11602759)
passed. Tests compile the actual sleep functions with checked GPIO and
worker states. They cover successful sleep, timeout restoration, a late
wake request, and offline state. Device tests must confirm the handshake.

## Release 12 PHY power hold

The CP port did not call the PCIe layer's modem rail hold.
The layer therefore released its rail references during link idle.
Its offline root-port access guard also remained false.
Release 12 holds the rails before CP power-on. An enable error returns
before CP GPIO changes. Power-off and shutdown release the hold after
CP and PCIe power-off. Runtime idle and suspend keep the hold active.
The release 11 sleep handshake remains in use. Device tests are required.

## Modem power test on 27 December 2026

Signed modem release 12 and Wi-Fi release 8 passed normal startup and one
suspend cycle on kernel release 10. Offline root-port reads returned real
register values with PHY rails held. The cycle had zero PCI power errors.
The modem registered again after wake. Link-down and completion-timeout
counters stayed zero. The first wake interrupt was modem IRQ `190`.
UFS Hibern8 exit still failed. Longer sleep and repeated cycles remain required.

## Power work completion

Release 13 checks the PCI power transition lock and both modem workers
before it completes system sleep. The earlier code checked the power flag
while physical power-off could still run. The wait remains limited to one
second. A busy modem restores AP-active and refuses sleep. The noirq check
preserves new wake requests. Tests compile the actual C callbacks. They
cover incomplete workers, a busy transition, timeout, and late wake.
COPR build [11602956](https://copr.fedorainfracloud.org/coprs/build/11602956)
passed and published the signed RPM. Signature checks passed on the host
and phone. The RPM is installed. RAM startup passed. The USB-connected
test caught a late modem wake request and refused sleep. The USB-free test
entered sleep, then woke early from modem IRQ `190`. Both tests still had
the UFS resume fault. Modem registration returned after wake.

Release 14 also checks the host wake GPIO and reserved message flag.
The power-off worker can leave these pending after physical PCI power-off.
Normal suspend waits for them to clear. The noirq check rejects a new
request. Pending messages and GPIO requests remain intact on timeout.
The C tests cover both new checks. Signed build
[11603020](https://copr.fedorainfracloud.org/coprs/build/11603020) passed.
The signed RPM passed installation. Cold startup and registration passed
on kernel 13 in RAM. One sleep cycle still woke early from IRQ `190`.
The IRQ handler read a real modem wake request. PCI power error counts
stayed zero. Registration returned after wake. The UFS resume fault also
remains. Automatic suspend stays disabled.

## CP ownership of PCI power

Release 15 adds endpoint system PM callbacks for suspend-to-idle.
The CP interface already saves real endpoint configuration and turns off
its physical link. The previous PCI driver had no PM callbacks. Linux
could therefore disable and save the endpoint after the CP link was off,
then try an early restore before the CP wake worker powered it on.

The new noirq callback requires the CP backup and skips PCI bus PM.
The resume callback leaves the backup intact for the CP power-on worker.
The physical PCI power state is unchanged. Other system sleep modes are
rejected. The C tests cover a missing backup, unsupported sleep, and
preservation of the physical state and saved data. Signed COPR build
[11603062](https://copr.fedorainfracloud.org/coprs/build/11603062) passed
all C test groups. Signature checks and installation passed. Cold startup
and registration passed on kernel 14. One sleep cycle still woke early
from IRQ `190`. The handler read a real modem wake request. PCI power
errors stayed zero. Wi-Fi and registration recovered. The kernel 14 PHY
calibration and peer attribute errors remained. Keep automatic suspend
disabled. Longer system sleep is not yet validated.

## Stable sleep transition

Release 16 requires 30 ms of continuous idle after AP-active is lowered.
The previous check could complete at once if PCI power was already off.
The kernel 14 and modem 15 phone test woke early. Its short logged
interval used journal receipt times, so it did not measure hardware timing. The new check keeps handling
requests until GPIOs, workers, and physical power stay idle. It uses the
existing modem quiet interval and resets the interval after activity.
The one-second limit and noirq check remain. A request is not discarded.
Wake IRQs remain enabled. C tests cover a late request, worker completion,
continuous idle, and a busy timeout. Signed COPR build
[11603130](https://copr.fedorainfracloud.org/coprs/build/11603130) passed
all C test groups. Signature checks passed on the host and phone. The RPM
is installed. The phone sleep test remains required.

The kernel 15 and modem 16 RAM test passed startup and registration. One
sleep cycle still woke early from modem IRQ `190`. UFS, PHY, PCI power,
Wi-Fi, and kernel fault errors were zero. The recovered isolation-test
log also had zero UFS and PCI power errors, but Wi-Fi had a firmware trap.
Source timestamps later disproved the apparent preparation stall.

## Sleep timing diagnostics

Release 17 records jiffies, elapsed milliseconds, and boottime when the
sleep wait completes or returns busy. A successful wait also records the
continuous idle tick count. The GPIO handshake, workers, locks, one-second
deadline, and wake IRQ behavior stay unchanged. The records contain no
message payload or subscriber data.

The modem 16 binary contains the expected eight-tick quiet check at
`HZ=250`. Signed COPR build
[11606223](https://copr.fedorainfracloud.org/coprs/build/11606223) passed its
package checks. Signature verification and installation passed on the
host and phone. The loaded module build note matched the signed RPM.

Cycle 19 with kernel 16 and runtime 27 recorded eight quiet ticks, 32 ms
by jiffies, and about 29 ms by boottime. The phone remained in the suspend
path for about seven minutes. Power restored the desktop. Registration,
Wi-Fi traffic, and protection checks passed after wake. UFS and PCI power
errors were zero. Wi-Fi had a command timeout and firmware trap, then
recovered. Repeated error-free system resume remains required.

Use the journal JSON `_SOURCE_MONOTONIC_TIMESTAMP` field for kernel event
intervals. The journal receipt timestamp can be delayed during sleep.
The earlier 1.2 ms wait and 49-minute preparation gap used receipt times.
Source timestamps disproved both conclusions.


## Persistent power checkpoint

The tested kernel 16 boot image was installed in `boot_a`. Its readback
hash matched the RAM-tested image. Read-only access was restored. Normal
reboot passed with kernel 16, modem 17, runtime 28, and Wi-Fi 8 installed.
Userdata and vendor boot were unchanged. Slot `a` is confirmed.

No startup jobs or failed system units remain. Modem setup, CP boot,
file services, RTC, GNSS, vibration, audio, CPU protection, and charging
services are active. Registration state 8, USB SSH, Wi-Fi SSH, and three
small Wi-Fi gateway packets passed. No test recovery timer remains.
The previous boot image is saved on the host. The known Wi-Fi resume
command timeout and firmware trap still need repair. Keep automatic
suspend disabled until repeated error-free resume tests pass.

The user confirmed that the desktop is visible after normal reboot.
The physical desktop check passed for the persistent checkpoint.


## Bounded CP wake trace

Release 18 adds `pixel6a_cpif.wake_rx_trace`. The default is false.
When enabled by root, a real CP-to-AP wake arms a limit of 16 packets.
The current receive path records channel, length, event number, and
boot time. It records a command type and ID only for a valid SIT header.
It does not record packet payloads. It adds no reader or reset.

The packet limit does not have a time limit. A later packet can use a
remaining slot. These records show receive order after the IRQ. They
do not prove that each packet caused the IRQ. The ARM module build and
234 import checks pass. Device validation remains required. Keep the
trace off during a battery power test.
