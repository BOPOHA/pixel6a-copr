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

All four codecs pass three Full HD, eight-bit stream starts on kernel 18.
Each codec delivers all 900 frames with valid timestamps. H.264 and HEVC
pass changes from 720p to 1080p and then 360p, with 30 frames at each size.
All four eight-bit codecs pass pixel comparisons with software decode.
HEVC and VP9 also pass 300 ten-bit frames each. Their first three native
P010 frames match software decode. GStreamer release 4 supplies the
required two-plane capture mapping.

Signed COPR build [11611543](https://copr.fedorainfracloud.org/coprs/build/11611543)
passes. Host and phone signature checks, installation, and normal reboot
pass with runtime 36. After reboot, all four codecs pass stopped and
truncated streams, cleanup, and a further complete 300-frame stream.
The decoder stays loaded from the signed RPM. Synthetic local files are
used. No cellular traffic is used.

The format tests compile the actual driver functions. They check all
eight codec-option combinations and keep capture format limits intact.
More profiles and damaged streams, desktop playback, and decoder state
across sleep need further tests.

## Repeat the stream recovery check

On a host with FFmpeg and the four encoders, create a directory called
`streams`. Generate 300-frame, 1080p test files:

```sh
mkdir -p streams
ffmpeg -y -f lavfi -i testsrc2=size=1920x1080:rate=30 -frames:v 300 -an -c:v libx264 -preset ultrafast -pix_fmt yuv420p streams/h264-1080p.mkv
ffmpeg -y -f lavfi -i testsrc2=size=1920x1080:rate=30 -frames:v 300 -an -c:v libx265 -preset ultrafast -x265-params pools=2 -pix_fmt yuv420p streams/hevc-1080p.mkv
ffmpeg -y -f lavfi -i testsrc2=size=1920x1080:rate=30 -frames:v 300 -an -c:v libvpx -deadline realtime -cpu-used 8 -pix_fmt yuv420p streams/vp8-1080p.mkv
ffmpeg -y -f lavfi -i testsrc2=size=1920x1080:rate=30 -frames:v 300 -an -c:v libvpx-vp9 -deadline realtime -cpu-used 8 -pix_fmt yuv420p streams/vp9-1080p.mkv
```

Copy the files and `test-recovery.py` to the phone. Run the check with the
private plugin. Close other video applications first.

```sh
GST_PLUGIN_PATH_1_0=/usr/lib64/pixel6a-gstreamer-v4l2 python3 test-recovery.py streams
```

The check stops each codec early, reads a truncated file, and then reads
the complete file. It checks timestamps, frame counts, and bounded cleanup.
It removes its truncated files. It does not replace modules or firmware.
