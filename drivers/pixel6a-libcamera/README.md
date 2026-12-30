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

## Complete request shutdown

Release 4 fixes a WirePlumber abort during repeated Camera app close.
A request can have all its buffers returned while metadata is still
pending. Earlier shutdown cleared the frame tracker without completing
that request. The pipeline request queue then failed its empty assertion.

Shutdown now takes all remaining tracked requests before clearing the
frame state. It clears the conversion queue and cancels each tracked
request once. Late metadata cannot find a stale tracker. The pipeline
assertions stay enabled. The test checks metadata wait, mixed queues,
completed frames, sequence wrap, idle stop, and repeated stop.

Camera 19 requires this correction. Runtime 40 requires camera 19 for
normal front-camera startup. Five native Camera app photo sessions pass
with one WirePlumber process. Supplies are off after each stream. Signed
installation and normal reboot checks are next.

## Software image processor restart

Release 5 removes pending debayer work after the worker stops and all
buffers return. A stopped thread can keep queued messages. Those messages
can reference old buffers after the next stream starts. Repeated signed
app tests found a segmentation fault in `FrameBuffer::planes()` through
`DebayerCpu::process()`. The old worker queue must not survive stop.

The test uses the actual stop method. It checks late worker messages,
buffer cancellation once, and repeated stop. It fails with release 4.
Ten local Camera app photo sessions pass with the corrected library.
WirePlumber keeps one process with no restart. Native supplies are off
after each session. Ten further signed photo sessions pass after normal
reboot. WirePlumber uses the installed private library and has no restart.
Automatic front-camera startup passes with camera 21 and runtime 43.
