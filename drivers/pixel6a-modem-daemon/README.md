# Exynos modem channel daemon

Build `akita-hwe/exynos-modem`, commit
`7a9e22bac7500766e0b74aa0e18bba03fd4413e8`, with Fedora Rust sources.
COPR runs the upstream RFS and GEMS tests. The local path test rejects
parent-directory components and backslashes in CP file requests.

Use `--boot-dev none` on Bluejay. The upstream boot path is for S5300.
The separate `pixel6a-modem` boot client uses the S5123 SPI procedure.
Start the RFS and OEM readers before CP firmware reaches normal mode.
Use the CP interface node names from the active kernel.

Factory partitions stay read-only. Use a private test state directory
and umask `0077`. CP file writes go to that directory. Keep carrier and
UE capability files on the phone. Do not put these files in Git or COPR.
The test package has no automatic startup service.

## Optional GEMS receive trace

Release 2 can record the boot time, message type, message ID, and token
from the existing GEMS handler. It records no payload, file name, or
subscriber value. It adds no reader and sends no extra command.
The trace is off by default. Set `PIXEL6A_GEMS_TRACE_METADATA=1` in the
`pixel6a-cp-files.service` environment before starting a diagnostic boot.
Do not enable verbose mode for this test.

The trace stops after 256 records per GEMS handler instance. After that
limit, it omits further records. An omitted record does not prove that
no packet arrived. Remove the environment setting after the test.
The runtime RPM owns automatic channel startup.

Cycle 28 recorded `oem_ipc1` as the first received channel after modem
wake. Its message type is not yet known. This trace can identify the
GEMS header. It does not by itself prove that GEMS caused the wake.
The package tests check payload exclusion, opt-in, the record limit,
and the boot clock.

## GEMS temperature responses

Release 3 responds to a GEMS temperature request with the empty
`ModemTemperatureSetResponse` defined by the protocol. It keeps the
message ID and transaction token. It sends no reply to a response,
indication, wrong message ID, or empty temperature payload.
It uses the existing reader and reply path. It changes no temperature
limit and writes no device register.

Cycle 29 recorded a temperature request, message `0x0a`, as the first
GEMS message after the early modem wake. The preceding request arrived
about ten seconds earlier. The old handler left these requests unanswered.
This is a confirmed handler defect. Cycle 30 then passed an 85.5-second
sleep cycle with release 3, runtime 29, and Wi-Fi 9 D0 mode. There was no
early modem wake. The desktop returned in 2.6 seconds. The next temperature
request arrived 4.4 seconds after sleep exit. Repeat long cycles before
making D0 mode persistent. Keep automatic suspend disabled.
