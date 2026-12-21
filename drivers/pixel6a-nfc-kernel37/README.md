# NFC support for exact kernel 37

The driver extends the original Bluejay direct NCI transport. Patch0
adds the documented ST HAL NFC On command, reset handling, and a second
core initialization. Normal ST idle bytes do not stop the interrupt.
The patch keeps its GPL-2.0-only license. It contains no firmware or
card data.

Native exact kernel 37 build, mode setup, bounded ISO 14443 polling,
and two separate target detections pass. Signed COPR build 11571816 and installation
pass. The current hardware test uses the native build of the same source.
Repeated detection, card reading, NDEF, cold startup, and suspend remain
untested. NFC bus activation stays manual. Keep installed kernel 33
recovery and timed RAM tests.
Keep audio muted. No partitions were flashed.

The mode sequence follows public ST HAL source at commit
`91b182c6f6efcfb2b01ce0f77930c6a814314b5c`. The driver sends proprietary
NCI mode command `2f02020201`, waits for reset notification, and sends
second core initialization `2001020000`. No firmware download or NFC
calibration write is part of this test.

Release 2 adds the original MIT startup script, service, and preset.
The controller starts after SSH, Phosh, and CPU protection. The helper
uses a separate recovery timer. It sends no card command. The exact
kernel 37 condition keeps kernel 33 recovery unchanged. Build and cold
startup tests for release 2 are pending. Release 1 detection results
remain valid.
