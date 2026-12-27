# Samsung SIT modem tools

Build the public ModemManager Samsung SIT port at commit
`140f3e62f3cd01af373175ec2052de57b8257494`.
The source supports the legacy `cpif` transport and `umts_ipc` ports.
It uses `libsamsung-sit` for protocol encoding and decoding.
COPR runs the upstream tests.

All files are installed below `/usr/libexec/pixel6a/modem-tools`.
The test package does not replace Fedora ModemManager. Its service,
D-Bus activation files, and udev rules stay in the test directory.
Use the tools manually after CP boot and firmware checks pass.
Keep one owner for each SIT port. Two readers can lose responses.

Firmware, factory calibration, carrier files, and subscriber records
remain on the phone. Do not include these files in Git or COPR.
