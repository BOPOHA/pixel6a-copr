# Exact kernel 37 Wi-Fi release 7.1

This package builds the separate Google vendor driver for exact kernel
37. Release 7 removes Android dummy and dual-station paths. Release
7.1 also removes the unconditional WL_STATIC_IF flag with patch 87.
The source import and earlier API patches keep their existing licenses.

Public signed build 11571455 and installation pass. One station interface,
real scan, saved connection, and local 100 MB checksum tests pass. The
Phosh network list works. Kernel 37 cold automatic startup, disconnect,
unload, reload, and reconnect also pass. Local TCP exceeds 500/250 Mbps.
This does not prove Internet speed. Long traffic, firmware fault recovery,
and suspend remain untested.

Keep kernel 33 installed recovery and release 6 RPMs for fallback. Use
RAM boot and timed recovery. Keep firmware and calibration private.
