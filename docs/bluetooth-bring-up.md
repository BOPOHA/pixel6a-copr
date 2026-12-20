# Bluejay Bluetooth candidate

Kernel 32 prepares the next Bluetooth test. Hardware results are pending.
The base OS remains Fedora 45. No Android service is required by this
candidate. The existing manual module keeps the UART disabled at boot.

## Patch sources

Patch 59 corrects two APM clock selector fields. Google CAL defines both
fields at bit 0 with width 2. Linux 7.3 uses bit 4 with width 1 and bit 3
with width 1. The correction keeps real parent clock rates.

Pinned Google source:
https://android.googlesource.com/kernel/gs/+/dc4f2a1370b8853b485f8e8e0713aa686334c749/drivers/soc/google/cal-if/gs101/cmucal-sfr.c

Patch 60 uses selected changes from the community BCM4389 UART port.
It enables normal RTS mode at power on. ROM subversion `0x6209` uses
fast firmware download. Write RAM and Launch RAM commands do not wait
for Command Complete. The UART caller waits for pending output before
changing speed. It stops a stalled transfer. Other chips retain the
normal firmware path. The initial Bluejay UART speed stays at 115200.

Pinned community source:
https://github.com/Rocho-EL-Locho/linux-gs101/tree/6128a6d38e88848ea4b3d9ce2ece221c9b46de50/drivers/bluetooth

Patch 61 preserves `bt_addr` and `wlan_mac1` from the original
`/chosen/config` node during the Fedora Device Tree handoff. It copies
only bounded strings. The Bluetooth driver accepts only a valid address.
No device address or other identity property is stored in public source.

## Build and device tests

Use a public COPR SCM build for the full kernel and matching development
RPM. The clock driver is built into the kernel. An external UART module
alone cannot apply the clock correction. Use the existing rootfs and a
RAM boot image. Do not flash phone partitions for these tests.

Test USB SSH, Phosh, battery temperature, and the clock summary first.
Then start the manual Bluetooth test with a short recovery timer.
Check HCI responses, firmware load, a valid controller address, power on,
scan, pairing, reconnect, and later suspend. Keep Wi-Fi unloaded during
the first Bluetooth test. A compile result does not prove controller use.

Kernel 31 sent UART bytes but received no initial HCI response.
Controller initialization, firmware load, scan, and pairing have not
passed on Bluejay. The community Pixel 6 result is a reference only.
