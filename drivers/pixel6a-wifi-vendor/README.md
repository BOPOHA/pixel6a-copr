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
Linux notifier. This change needs a device test. Sleep power use is untested.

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
