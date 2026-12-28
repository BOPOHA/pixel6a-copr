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


## Sleep wake trace

Release 2 adds an optional receive metadata trace to the existing SIT
reader. Set `MM_SIT_TRACE_METADATA=1` in the ModemManager service environment
for a watched sleep test. The trace is disabled by default.

The INFO records contain boot time in nanoseconds, message type, message ID,
and transaction token. They include validated late responses. Payloads,
subscriber records, phone numbers, and card data are not included.
Receive handling, response matching, and the sleep policy stay unchanged.
Do not enable global DEBUG for this test. Keep one SIT reader per port.
Remove the temporary service environment setting after the test.

The local helper checks confirm the default, transmit, and clock-error
paths produce no trace. Response, indication, and late-response checks
confirm that only the selected header fields are recorded.
