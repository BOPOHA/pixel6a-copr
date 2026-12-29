# Pixel 6a nfc driver

Build signed Fedora 45 aarch64 driver RPMs from the adjacent spec.
The package uses the exact stable Pixel 6a kernel ABI.
Keep the documented source patches and their original licenses.
COPR creates the source RPM from public Git. Do not build a host SRPM.

The runtime RPM supplies hardware startup. Test new hardware changes
with USB SSH and timed recovery before enabling automatic startup.
No proprietary firmware or device records are included.

## Native NFC test

The controller registers as `nfc0` through Linux NFC/NCI.
It is not a PC/SC reader. `pcsc_scan` does not test this driver.
Install the Fedora `neard-tools` package. Use its `nfctool` command.
On 27 December 2026, controller enable, initialization, a five-second
initiator poll, and disable passed. The user then ran
`nfctool -d nfc0 -1 -p`. It reported `Targets found for nfc0` and one tag.
This confirms physical target detection. Tag type and data were not recorded.

Run these commands as root on the phone:

```sh
dnf5 install neard-tools
nfctool --list
nfctool -d nfc0 --enable
nfctool -d nfc0 --poll=Initiator
```

Hold a known ISO-DEP tag against the back, between the camera area
and the center. Look for a target discovery event. Polling can end after
detection. If it stays active, press Ctrl+C.
Then disable the controller:

```sh
nfctool -d nfc0 --disable
```

Remove the tag and repeat once. The current driver does not advertise
MIFARE or ISO 15693 support. Use a supported tag for this first test.
Target discovery does not qualify NDEF reading, payments, or card emulation.

## Repeat-scan timeout

The user later reported a polling timeout with `neard` active.
The controlled failure trace queued `CORE_SET_CONFIG` to the transport.
The IRQ count did not change, and no response was recorded.
This does not prove whether the I2C write completed or why the chip
stopped responding. The RX header log is limited by rate.
Missing header messages alone do not prove missing frames.

Stopping `neard` and reloading `pixel6a_st21nfc` restored polling.
The first scan received successful configuration replies and found a tag.
Three separate enable–poll–disable cycles then passed without a module
reload. Two further scans passed with the controller kept powered.
All six standalone scans found a target. Peer data transfer is untested.
Both daemon state and driver state changed during recovery. The exact
cause of the earlier stalled state remains unproved.

Use one user-space controller during a test. Stop `neard` if it is active.
The tested recovery sequence is:

```sh
systemctl stop neard.service
nfctool -d nfc0 --disable
modprobe -r pixel6a_st21nfc
systemctl restart pixel6a-nfc-setup.service
nfctool -d nfc0 --enable
nfctool -d nfc0 --poll=Initiator
```

Disable the controller after detection. Do not use `neard` D-Bus power
commands during the standalone test. The final phone state has `neard`
stopped and NFC disabled. Temporary debug logging and test timers were
removed. No driver code or persistent startup setting was changed.

## Raw card data reading

On 27 December 2026, a temporary Python tool used a Linux `AF_NFC`
`SOCK_SEQPACKET` socket to send read-only ISO-DEP commands to the user's
card. `neard` stayed stopped during the tests.

The standard NDEF application selection returned `6A82` (not found).
Selection of the contactless directory `2PAY.SYS.DDF01` returned a
40-byte response with status `9000` (success). Two separate scans and
reads passed. This confirms raw card data exchange. It does not qualify
NDEF reading or payment functions.

The tool did not decrypt or interpret the response. It saved the bytes
only on the phone, under `/var/tmp/pixel6a-tests/`, with file mode `0600`.
No card data was copied to Git. NFC was disabled after each test.
SSH, Phosh, and protection services passed their checks. The recovery
timer was stopped. No driver code or startup setting changed.

## Standalone polling, 29 December 2026

The current signed driver passed ten enable, poll, and disable cycles.
It also passed twenty polling cycles with the controller kept powered.
No reset or module reload was used between those twenty polls. The tests
read no tag data. These results do not explain the earlier timeout with
neard active. Repeat physical tag removal and data reading. Use one owner
for the NFC controller during that test.
