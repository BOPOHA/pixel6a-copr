# Pixel 6a aoc driver

Build signed Fedora 45 aarch64 driver RPMs from the adjacent spec.
The package uses the exact stable Pixel 6a kernel ABI.
Keep the documented source patches and their original licenses.
COPR creates the source RPM from public Git. Do not build a host SRPM.

The runtime RPM supplies hardware startup. Test new hardware changes
with USB SSH and timed recovery before enabling automatic startup.
No proprietary firmware or device records are included.

Release 3 implements the native call receive-volume controls. The desktop
range is 0 to 100. The driver maps it to native telephony receive gain in dB.
One hundred percent is 0 dB. Zero percent mutes the call. Both call control names use the same native mixer. The
runtime starts each call at 35 percent volume. The kernel ABI is unchanged.

Restart the phone after an AOC RPM update. Do not reload AOC in the same
boot. A second firmware load can stop the phone.

Release 2 used a PCM mixer command for telephony source 8. That command
caused an AOC watchdog on the phone. Use release 3 or later.


Release 4 checks the result of the timed transport read. A failed read
returns `-EAGAIN` and clears the active-reader state. It cannot return
a false successful byte count. Sixteen actual wrapper cases pass
locally. This correction does not explain the FF1 memory-vote reply
mismatch. Device validation remains required. No AoC command or reset
is added.
