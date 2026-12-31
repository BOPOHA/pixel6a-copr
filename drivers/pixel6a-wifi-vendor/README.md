# Pixel 6a wifi-vendor driver

Build signed Fedora 45 aarch64 driver RPMs from the adjacent spec.
The package uses the exact stable Pixel 6a kernel ABI.
Keep the documented source patches and their original licenses.
COPR creates the source RPM from public Git. Do not build a host SRPM.

The runtime RPM supplies hardware startup. Test new hardware changes
with USB SSH and timed recovery before enabling automatic startup.
No proprietary firmware or device records are included.

## Suspend and resume test

On 26 December 2026, the first manual `freeze` (`s2idle`) cycle completed.
Resume reported a PCI state warning and a Wi-Fi firmware crash.
The second attempt failed in `dhdpcie_pci_suspend` because a wake lock
was held. Wi-Fi endpoint `0000:01:00.0` returned `-1`.
Kernel statistics record device suspend as the failed step.
The exact cause of the first firmware crash is not confirmed.
Suspend and resume need fixes and repeat tests. Deep suspend was not tested.
No power management setting was changed after these tests.

## Release 5 suspend change

Release 5 keeps the Wi-Fi PCIe link on during suspend-to-idle. Linux
must read the real PCI configuration before the DHD resume callback.
The port returned zero while the link was off. This could cause an
incorrect endpoint restore and a firmware crash.

The driver also keeps the saved D0 state flag for Linux sleep callbacks.
The 27 December baseline test confirmed that clearing this flag caused
the PCI warning. Wi-Fi reconnected, but the PCI warnings remained.

The DHD firmware suspend request and endpoint D3hot state remain active.
Deep suspend and the modem channel keep their previous behavior.
The kernel ABI and exported module interface are unchanged.
The release 4 test build was stopped before device testing.
Signed COPR build [11602587](https://copr.fedorainfracloud.org/coprs/build/11602587)
passed. The exact kernel ABI check and project signature check passed.
The first device cycle passed with the modem enabled. Wi-Fi reconnected,
and three small gateway packets passed. The Wi-Fi saved-state warning
and root-port power error were absent. The modem root-port and UFS
resume errors remained. The second cycle resumed after the user pressed Power. Wi-Fi reported a
firmware trap and a five-second `excess_pm_period` command timeout.
The display wake helper also timed out while the user session was frozen.
Wi-Fi reconnected, and the small gateway test passed afterward.
System sleep statistics show two returns and no suspend errors. These
counters do not test firmware health. Keep Wi-Fi suspend partial.

Release 6 uses Linux system sleep for the firmware sleep settings. The
previous source selected Android early-suspend hooks. Fedora has no such
hooks or Android resume command. Both firmware transitions now use the
Linux notifier. Sleep power use is untested.

The phone initially used a clock value before the new RPM signature.
This stopped RPM verification during Wi-Fi startup. Setting the correct
clock and updating `/usr/lib/clock-epoch` restored verified startup.
Runtime release 21 requires this Wi-Fi release and updates the existing
clock floor after a verified runtime upgrade. Fresh image builds set the
clock floor after package installation.

## Manual modem controller test

Release 2 restores the public channel 0 controller match and MSI handler.
The handler uses the Linux 7.3 IRQ domain interface. The channel 0 IRQ
comes from its Device Tree node. The Wi-Fi INTx path stays unchanged.

The modem parameter defaults to false. The kernel 6 modem controller node
stays disabled. This release does not power or boot the modem at startup.
Test the controller with timed recovery before enabling the CP interface.

Release 3 adds a devel subpackage. It supplies the exact PCIe headers and
`Module.symvers` for the CP interface build. The driver source stays at
the release 2 test version. The modem package uses this build interface
and requires the matching Wi-Fi vendor driver.

## Release 6 device checks

Signed COPR build [11602684](https://copr.fedorainfracloud.org/coprs/build/11602684)
passed. Runtime release 22 passed signed build
[11602688](https://copr.fedorainfracloud.org/coprs/build/11602688).
The phone installed both RPMs and passed a normal reboot. RPM verification,
Wi-Fi, Phosh, and ModemManager startup passed. No system units failed.

Three short suspend-to-idle cycles returned after about one, one, and
eight seconds. Firmware sleep settings were applied and restored in each
cycle. Three small Wi-Fi gateway packets passed after each cycle. No cycle
reported a firmware trap, command timeout, Wi-Fi saved-state warning,
or display helper failure. The modem requested wake in all three tests.
Stopping ModemManager for the third test did not prevent the wake request.
ModemManager was started again. The kernel drivers stayed loaded.

Runtime 22 waits for the user session to thaw before a display request.
It retries temporary D-Bus failures. Longer sleep and physical screen wake
still need tests. Modem power transitions and UFS resume errors remain
open. Keep automatic suspend disabled.

## Release 7 modem root-port access

Linux reads PCI root-port configuration during suspend-to-idle.
The modem can already have its link off. The previous driver rejected
these reads and writes. Linux then reported an inaccessible power state.

Release 7 prepares the modem controller clocks during probe. During
suspend-to-idle, it enables these clocks for real DBI configuration access
when the modem link is fully off. It disables the clocks after access.
A lock excludes link power transitions. Failed clock enable prevents MMIO.
Wi-Fi and deep suspend keep their previous behavior.

Signed COPR build [11602763](https://copr.fedorainfracloud.org/coprs/build/11602763)
passed. Tests compile the actual access functions. They check clock
balance, real read data, clock failure, transition exclusion, and the
Wi-Fi and deep-suspend guards. Device tests must confirm power recovery.

Release 7 still reported modem root-port power errors on the phone.
The CP driver had not requested the rail hold, so the guard stayed false.
Release 8 also permits real root-port access during normal operation.
Dynamic debug reports failed offline reads and their state. Deep suspend
and transition guards remain active. Modem release 12 supplies the
missing rail hold. The signed release 8 and modem release 12 passed normal
startup and one suspend cycle with zero modem PCI power errors. Offline
reads returned real register values with rails held. Wi-Fi gateway traffic
passed after wake. No firmware trap or command timeout occurred. The first
wake interrupt was modem IRQ `190`. UFS still failed at Hibern8 exit.
Longer sleep and repeated cycles remain required.


## Longer system sleep check

Cycle 19 used Wi-Fi release 8 with kernel 16, modem 17, and runtime 27.
The phone remained in the suspend path for about seven minutes. Power
restored the desktop. UFS and PCI power errors stayed at zero. Wi-Fi had
one five-second command timeout and firmware `TRAP 4` during resume.
Its existing reset path restored association and gateway traffic. Both
USB and Wi-Fi SSH returned. This is not an error-free Wi-Fi resume pass.

The earlier preparation-stall diagnosis used journal receipt timestamps.
Original kernel source timestamps show normal preparation before sleep.
Use `_SOURCE_MONOTONIC_TIMESTAMP` from journal JSON for event intervals.
Compare a watched 60-second sleep with this longer cycle. Check firmware
wake, host-ready, PCI state, and interrupt restoration before the first
resume command. Keep automatic suspend disabled until repeated cycles
pass without a command timeout or firmware trap.


Cycle 20 repeated the test with about 75 seconds between the Wi-Fi sleep
and wake callbacks. It again had one command timeout and firmware trap.
The user saw the desktop six to seven seconds after Power. UFS and PCI
power errors were zero. Registration, gateway traffic, both SSH paths,
and protection passed after recovery. The fault also occurs after a
shorter sleep. It is not explained by the old preparation-gap claim.

## Cycle 21 and optional endpoint D0 test

Cycle 21 used installed kernel 16, modem 17, runtime 28, and Wi-Fi 8.
The extra ARP and filter sleep settings were temporarily disabled through
`SETSUSPENDOPT 1`. The normal firmware D3 request and PCI D3hot transition
remained active. The separate excess-PM settings also remained active.

The screen stayed off until Power wake. About 80 seconds passed between
firmware D3 ACK and PCI resume. Host-ready was sent. The first restore
command, `excess_pm_period`, timed out after about five seconds. Firmware
reported the same TRAP 4. This rules out the extra ARP and filter settings
as the sole cause. The desktop returned in 6–7 seconds. Wi-Fi recovered.
USB SSH, Wi-Fi SSH, three small LAN gateway packets, and protection checks
passed. UFS, PHY, PCI power, and kernel error counts stayed at zero.
The temporary settings were restored. The recovery timer was stopped.

Release 9 adds an optional `s2idle_keep_d0` module parameter. It is disabled
by default. When enabled on GS101, it retains endpoint D0 during s2idle.
The firmware D3 request and host-ready wake still run. The saved D0 state
also prevents the PCI core from selecting D3 in the noirq phase. Each
device records whether it retained D0. Resume uses this record even if
the parameter changes. Deep sleep and normal PCI power control stay unchanged.

The callback tests cover the default mode, deep sleep, non-GS101 systems,
an endpoint already in D3, a failed state save, independent devices, a
parameter change before resume, and five repeated retained-D0 cycles.
The initial device validation was pending. The completed long tests
are recorded below.

Signed [COPR build 11606589](https://copr.fedorainfracloud.org/coprs/build/11606589)
passed both callback test groups. The host and phone verified the RPM
signature. Installation passed. The shared PCI module build ID and
`Module.symvers` match release 8. The loaded Wi-Fi module build ID matches
the signed release 9 RPM.

The first normal reboot exposed an old boot clock floor. The phone clock
was earlier than the RPM signature. RPM rejected the header until the
clock was corrected from the trusted build host. The corrected time was
saved in the existing `/usr/lib/clock-epoch` file. A second normal reboot
passed automatic Wi-Fi, modem, audio, and protection startup. No system
units failed. Registration and three small LAN gateway packets passed.
D0 mode was disabled at that checkpoint. The later watched tests are
recorded below.

The runtime package currently updates the clock floor on its own upgrade.
A module-only upgrade can need a newer clock floor. A common runtime
transaction trigger for module upgrades is a separate maintenance task.
Keep RPM signature verification active.


## Repeated long resume tests

Release 9 D0 mode passed three watched cycles with kernel 16, modem 17,
runtime 29, and modem daemon 3. Kernel intervals were 85.5, 301.2, and
307.7 seconds. The screen stayed off until Power. Both SSH connections,
association, and three small LAN gateway packets passed after each wake.
No firmware trap, command timeout, storage fault, PCI power error, or
kernel fault occurred. The CPU guard did not restart.

Runtime release 30 selects `s2idle_keep_d0=Y` after loading the module.
The module default remains disabled for use outside that runtime.
Client operation and the listed resume tests pass. Sleep power use,
access point mode, and long Bluetooth coexistence remain untested.

## USB-free resume and power estimate

With runtime 33, kernel 16, and modem 17, release 9 passed resume after a
708.565-second whole cycle through logind. The firmware D3 handshake and
retained D0 resume passed. No Wi-Fi timeout occurred. A modem wake GPIO
request was recorded around the early resume.

Gauge readings gave a coarse whole-device estimate of 244 mA and 1.02 W.
This does not identify Wi-Fi power. CPU idle and idle tick suppression
are disabled in kernel 16. These functions and the later modem wake need
separate tests. Keep the tested D0 setting and automatic suspend disabled.

A second USB-free whole cycle lasted 1401.790 seconds. The user confirmed
that the screen stayed off until Power. Wi-Fi D0 resume passed. The CPU
guard had no restart. The boot ID stayed unchanged, and no system service
failed. Charge use was 100000 microampere-hours. The coarse whole-cycle
estimate was 257 mA and 1.06 W. No SIT receive header was recorded during
sleep. Headers appeared after resume. This does not identify the earlier
unrequested wake. Temporary tracing and recovery were removed.

A 605.212-second Bluetooth discovery test passed with ten Wi-Fi scans,
thirty LAN echo replies, and sixty Bluetooth state checks. Wi-Fi remained
connected at 5200 MHz. Discovery stopped correctly. There was no CPU guard
restart or failed system service. Headset traffic, 2.4 GHz Wi-Fi, and
access point mode remain untested.

## WLAN-only L1 test control

Wi-Fi 12 keeps the existing L1 switch off. Its read-only
`l1ss_wlan_only` parameter defaults to true. Every link-entry, resume,
control, and debug caller uses the channel policy. The modem channel
cannot prepare I/A clocks or enable L1 through this policy. Set the
parameter to false at module load only for a separate modem test.

The shared switch previously applied to both channels. The modem can
stop and start its PCIe link during normal idle. A WLAN-only test cannot
rely on keeping that link up. The selector keeps modem L1 control off
while WLAN firmware download and L1 transitions are tested.

Per-channel source tests pass. The normal L1-off behavior is unchanged.
Signed COPR build [11633167](https://copr.fedorainfracloud.org/coprs/build/11633167)
passes. Its signatures, installation, loaded module notes, and RAM startup
pass. All 21 exported PCIe symbol CRCs match release 11.

The private kernel 21 WLAN I/A change passes L1-off and L1-on RTC tests
with Wi-Fi on and off. The enabled link reports L1.1 before sleep and
L1.2 after wake. Both native cameras then capture three buffers. All five
unused domains restore context and return to off. The modem stays
registered with L1 disabled and zero L1 sequence counts. No checked
kernel, Wi-Fi, UFS, or PHY fault occurs.

These are USB-connected functional tests. Measured power saving remains
pending. Do not enable L1 at startup before that test passes.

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
contexts, protection services, and modem policy pass. Signed kernel 22
now passes normal boot with automatic WLAN-only L1. The driver reports
L1.2. Modem L1 remains off, with zero sequence counts. Kernel and slot
checks pass. The original packaged kernel guard is restored. No system
service fails. No userdata or vendor image is flashed.

The signed thirty-second RTC test lasts 29.903 seconds. Timekeeping is
suspended for 28.261 seconds. The alarm clears, Wi-Fi returns, and all
five domain contexts restore and return to off. WLAN L1 stays enabled.
Modem L1 stays off. Protection and service checks pass. USB stays connected
for this functional test. It does not measure battery power.
