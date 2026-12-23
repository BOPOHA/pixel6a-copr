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

[Source archive](https://gstreamer.freedesktop.org/src/gst-plugins-good/gst-plugins-good-1.28.10.tar.xz) · [Fedora source record](https://src.fedoraproject.org/rpms/gstreamer1-plugins-good/blob/f45/f/sources)
