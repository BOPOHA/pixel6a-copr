# Protected Pixel 6a speakers

This package builds the CS35L41 drivers and the Bluejay speaker overlay
for the exact kernel in the spec. The overlay uses AOC EP2 for PCM
playback and EP1 for microphone capture.

Use the protected Fedora audio setup to load the module. Check AOC
authentication and both factory calibration readbacks before playback.
The package contains no firmware or calibration data.

Use the same overlay sources for each new exact-kernel package. Keep
the EP2 ALSA UCM route and complete a protected RAM boot test for that
kernel before a release.
