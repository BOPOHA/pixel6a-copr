# Pixel 6a bluetooth-input driver

Build signed Fedora 45 aarch64 driver RPMs from the adjacent spec.
The package uses the exact stable Pixel 6a kernel ABI.
Keep the documented source patches and their original licenses.
COPR creates the source RPM from public Git. Do not build a host SRPM.

The runtime RPM supplies hardware startup. Test new hardware changes
with USB SSH and timed recovery before enabling automatic startup.
No proprietary firmware or device records are included.
