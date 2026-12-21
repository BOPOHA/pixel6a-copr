# NFC support for exact kernel 37

The driver extends the original Bluejay direct NCI transport. Patch0
adds the documented ST HAL NFC On command, reset handling, and a second
core initialization. Normal ST idle bytes do not stop the interrupt.
The patch keeps its GPL-2.0-only license. It contains no firmware or
card data.

Native exact kernel 37 build, mode setup, bounded ISO 14443 polling,
and three separate target detections pass. The user accepts detection.
Signed release 1 build 11571816 and release 2 build 11572034 pass.
Release 2 is installed with signature checks. The signed module starts
automatically after two kernel 37 cold RAM boots. Repeated long tests,
card reading, NDEF, and suspend remain untested. Keep installed kernel 33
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
kernel 37 condition keeps kernel 33 recovery unchanged. Release 2 build,
installation, and cold startup pass. The helper needs the existing
Phosh and CPU guard services in the tested Fedora root. These service
files are not supplied by this NFC RPM. Release 1 detection results
remain valid. No card command is sent at startup.

Build 11572010 failed during RPM license file processing. The corrected
build 11572034 passes. No failed package was installed. Cold tests also
pass CPU control, Wi-Fi, and Bluetooth controller startup. The saved
audio helper turns PCM and amplifiers off after desktop setup. The final
cold check passes with a muted sink and no manual mute command.
