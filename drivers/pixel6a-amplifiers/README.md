# Protected Pixel 6a speakers

This package builds the CS35L41 drivers and the Bluejay speaker overlay
for the exact kernel in the spec. The overlay uses AOC EP2 for PCM
playback and EP1 for microphone capture. Release 2 adds native EP5 modem
playback and EP4 modem capture through the AOC voice platform.

Use the protected Fedora audio setup to load the module. Check AOC
authentication and both factory calibration readbacks before playback.
The package contains no firmware or calibration data.

Use the same overlay sources for each new exact-kernel package. Keep
the EP2 ALSA UCM route and complete a protected RAM boot test for that
kernel before a release.

The phone exposes media PCM 2 and PCM 3, call playback PCM 4, and call
capture PCM 5. Preparing PCM 4 starts the native modem audio path.
Runtime release 16 supplies the Voice Call profile and keeps these native
handles open during calls. The user confirmed speech in both directions
on 27 December 2026. Call volume needs further tests.
