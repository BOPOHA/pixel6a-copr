# GS101 camera image processing

This package uses libcamera 0.7.2, source commit
`191e202178f02430b5942397c70d215cdd2056fa`.
The source archive SHA-256 is
`edc431e93c5a4030480a0784300486507662fa0bce910e203a5643861828528f`.

The simple pipeline supports `gs101-csis` and software image processing.
It uses the tested full sensor modes. Smaller sensor modes caused a CSI
frame error in the front sensor test. Software processing can produce a
smaller preview from the full sensor image.

The libraries and IPA workers use private directories. Fedora libraries
remain installed. PipeWire and WirePlumber select the private libraries. WirePlumber loads
the libcamera device monitor.
The camera heap rule permits access by the `video` group.

All three sensors passed three 640 by 480 RGB preview frames on the phone.
The normal user receives GStreamer preview frames. The desktop camera
portal detects the temporary device. Image color, exposure, focus, and
automatic app discovery remain to be checked. Controlled Camera app
JPEG capture and decode pass on all three sensors after monitor restart.
No proprietary data is included. Sensor power remains manual.

## GS101 camera removal

Release 3 enables the standard camera removal handler for GS101.
The simple pipeline previously retained its camera and open device nodes
after the manual sensor graph was removed. The new handler notifies the
camera manager. WirePlumber then releases the camera references.

The local compile passes Camera app JPEG capture and decode on all three
sensors with one WirePlumber process. Sensor and CSI module cleanup pass
without a monitor stop. Signed installation and reboot remain to be
checked. Sensor power remains manual. No test image is published.

## Signed camera 17 repeat tests

Signed release 3 is installed with camera 17 and kernel 20. In the
kernel 20 RAM boot, each sensor passes two Camera app JPEG captures
and decodes. One WirePlumber process serves all six sessions with no
restart. The camera manager releases removed camera nodes. Driver
removal and complete hardware restoration pass. All test photos are
deleted. Normal boot verification passes. Automatic sensor power,
image tuning, and focus remain open.

## Persistent kernel 20 camera checkpoint

Signed release 3 passes Camera app JPEG capture on all three sensors
after normal kernel 20 boot. WirePlumber keeps PID 2138 with zero
restarts. Camera removal and hardware restoration pass with camera 17.
See the [camera results](../pixel6a-camera/README.md). Automatic sensor power
and image tuning remain open.
