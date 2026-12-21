# Bluetooth input for exact kernel 37

The current kernel 37 configuration has HID core and generic HID support,
but it lacks UHID and HIDP. BlueZ 5.88 uses userspace HID by default.
Mouse and keyboard input therefore need /dev/uhid.

Build unchanged drivers/hid/uhid.c from the Linux 7.3 Source0 archive.
Keep its original GPL-2.0-only header. The spec creates only an external
module Kbuild file. No downstream source is imported. The module uses
existing exact kernel 37 HID exports. No new kernel or partition write
is required. The package contains no firmware or calibration data.

Public signed build 11571658 passes. Native build, module registration,
and synthetic mouse creation, start, and removal pass. The user confirms
a paired mouse and its pointer. The Bluetooth Settings page opens after
the session radio fix. Controller cold startup passes during NFC release
2 RAM tests. Saved mouse reconnection, buttons, wheel, data, audio, and
suspend remain untested. Keep kernel 33 installed recovery. Keep audio muted. No
partitions were flashed during this work.
