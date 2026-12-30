# GStreamer V4L2 seek fix

The package builds the video4linux2 plugin from GStreamer 1.28.10.
The source archive matches the Fedora 45 source record. The patch
blocks the capture buffer callback while the pool stops streaming.
The callback can otherwise try to take the pool lock that its caller
already holds. When streaming starts again, the pool queues the
available capture buffers.

The plugin path is `/usr/lib64/pixel6a-gstreamer-v4l2`. Use it in
`GST_PLUGIN_PATH_1_0` for the affected application. Run
`gst-inspect-1.0 v4l2h264dec` with that path to check selection.
Keep the Fedora plugins for the other media formats and applications.

Release `1.28.10-3` owns `/usr/libexec/pixel6a/showtime-launch.sh`.
The spec supplies the plugin path and version. The wrapper keeps a separate
plugin registry and preserves application arguments. The builder supplies
the desktop and D-Bus launchers that call this path.

The RPM requires `gstreamer1-plugins-good = 1.28.10`. The build requires the
same upstream version of the GStreamer development packages. The wrapper
stops with a clear message if the version differs or the plugin is missing.
Check and rebuild this package before using a new GStreamer version.
Local launcher and install checks passed. COPR build `11598553` passed.
On 26 December 2026, the phone selected the private V4L2 plugin.
The packaged Video Player launcher passed its checks and ran `--help`.
Physical playback on the new image remains open.

[Source archive](https://gstreamer.freedesktop.org/src/gst-plugins-good/gst-plugins-good-1.28.10.tar.xz) · [Fedora source record](https://src.fedoraproject.org/rpms/gstreamer1-plugins-good/blob/f45/f/sources)

## Ten-bit capture mapping, release 4

The GS101 decoder uses Samsung fourcc `PM12` for linear two-plane P010.
The standard plugin knows single-buffer `P010` but has no `PM12` mapping.
A ten-bit HEVC test stopped with an unsupported pixel format. Release 4
adds the `PM12` mapping to `P010_10LE` and marks it as a multi-plane format.
The existing seek correction and standard format mapping are unchanged.
Signed COPR build [11611544](https://copr.fedorainfracloud.org/coprs/build/11611544)
passes. Host and phone signature checks, installation, and normal reboot
pass. HEVC and VP9 each decode all 300 Full HD ten-bit frames. The first
three native P010 frames match software decode. Native DMABuf output uses
`DMA_DRM` with `drm-format=P010`. System-memory output uses `P010_10LE`.
The test compares native pixels without another format conversion.
