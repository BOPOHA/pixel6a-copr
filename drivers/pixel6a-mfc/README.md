# GS101 video decoder for stable kernel

The package builds four modules for exact stable kernel. It provides an
ordinary V4L2 H.264, HEVC, VP8, and VP9 decoder. The start service checks both SysMMUs and
the reserved firmware address range. The firmware comes from the local
stock vendor image and stays outside the RPM.

Patch 1 imports the Samsung MFC driver from Google GS source commit
`204078758737776959ecc85c527a00fd2cabb62f`. Patch 2 adapts the driver
to the Linux 7.3 V4L2 and DMA interfaces. Patch 3 uses the Bluejay
translated DMA domain. Patch 4 implements the stateful buffer, format
change, and drain operations.
[Google GS source](https://android.googlesource.com/kernel/google-modules/soc/gs/+/204078758737776959ecc85c527a00fd2cabb62f/drivers/media/platform/exynos/mfc/)

Patch 5 reuses the licensed SysMMU source from commit `4ef750d` and
adds the tested power sequence. The overlay uses the stock MFC
configuration from GS101 device tree commit
`f87212fc996b154b017736e5cd5497a943b82166`. Patch 6 exposes H.264
input and declares the local firmware path.
[GS101 device tree](https://android.googlesource.com/kernel/devices/google/gs101/+/f87212fc996b154b017736e5cd5497a943b82166/dts/gs101-mfc.dtsi)

Use a RAM boot to test the signed RPM and start service. The service
requires stable kernel and a copy of the verified device firmware at
`/usr/lib/firmware/pixel6a-mfc/mfc_fw.bin`. The kernel argument
`pixel6a.nomfc` skips the start service during recovery.

## Long decode test, 29 December 2026

The current signed driver and private GStreamer plugin passed a ten-minute
1080p H.264 hardware decode. The generated stream contained 18000 frames.
All frames had valid increasing timestamps and the pipeline reached EOS
without an error. The test used `v4l2h264dec` and a synchronized fake sink.
CPU, battery, and audio protection stayed active. Other codecs, desktop
playback, and decoder state across suspend need further tests.

## Native codec extension, release 3

The imported Google driver already has HEVC, VP8, and VP9 decode paths.
The earlier qualification patch exposed only H.264. Release 3 uses one
codec check for both format lookup and enumeration. It also declares
dynamic resolution support for each exposed stateful codec.

The read-only `hevc`, `vp8`, and `vp9` module options default to true.
Set an option to zero during module load to disable that codec for
recovery. H.264 stays enabled. Other codecs stay unavailable.

Separate Full HD, eight-bit HEVC, VP8, and VP9 tests pass on kernel 18.
Each test delivers all 300 frames with valid timestamps. A further HEVC
test passes three stream starts. H.264 regression checks pass. The signed
H.264 module is restored after each qualification test. All tests use
synthetic local files. No cellular traffic is used.

The format tests compile the actual driver functions. They check all
eight codec-option combinations and keep capture format limits intact.
Ten-bit streams, resolution changes, corrupt inputs, desktop playback,
and decoder state across sleep need further tests.
