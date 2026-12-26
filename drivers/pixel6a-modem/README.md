# Pixel 6a modem preparation

This package provides a manual S5100 PCIe check and an offline Exynos
SIT frame codec for `7.3.0-pixel6a.fc45.aarch64`.
It has no startup service. It does not power, reset, or boot the modem.

## Source

Google Samsung radio source is pinned at
`a8976934fe7f396627f9900958eb1457a74ebcca`:

- `s51xx_pcie.c`
- `boot_device_spi.c`
- `modem_ctrl_s5100.c`
- `include/exynos_ipc.h`

Source: `https://android.googlesource.com/kernel/google-modules/radio/samsung/s5300/`.
This repository includes the S5100 control path used by Bluejay.
Board setup comes from `dts/gs101-cp-s5200-sit.dtsi` in Google's GS101
Device Tree, tag `android-16.0.0_r0.9`.
Source: `https://android.googlesource.com/kernel/devices/google/gs101/`.
The driver and codec code are original and use GPL-2.0-only.

The modem uses PCIe channel 0. Its first boot transfer uses SPI9,
chip select 0, with a board limit of 2.15 MHz. It uses authenticated
firmware, shared memory, mailbox control, and SIT framing.
It is not a USB modem. No firmware or calibration data is included.

## SIT codec

The codec checks little-endian sync `0xabcd`, the 12-byte header,
the 16-bit frame length, and padding to eight bytes. It checks all
buffer limits before it reads payload data. It supports one complete
frame. It returns `-EOPNOTSUPP` for fragmented frames.
It reports frame sequence, channel, channel sequence, and payload length.
The encoder clears reserved header and padding bytes. It also supports
an input payload that overlaps the output buffer.

The test uses fixed byte vectors and invalid, truncated, and maximum
size frames. It checks the 65535-byte wire length and 65536-byte padded
buffer limit. These tests run without hardware. The codec is not yet
connected to DMA queues or a WWAN device.

## Device test

Install a signed COPR test RPM before device tests. Use RAM boot and a
separate 180-second recovery timer. Keep SSH and protection services active.

```sh
insmod "$(modinfo -n pixel6a_modem)" enable=1
cat /sys/module/pixel6a_modem/parameters/{controller_present,controller_active,cpif_present,found,codec_valid}
cat /sys/module/pixel6a_modem/parameters/{device_id,revision,command,bar_lengths,msi_capability,msix_capability}
rmmod pixel6a_modem
```

The module first checks a local synthetic SIT frame. It then checks
whether the modem PCIe controller and CP interface nodes exist.
It reads configuration only from an existing Samsung endpoint below
the modem controller. It does not scan or enable a PCIe link.
It does not write PCI configuration, map a BAR, set bus mastering,
allocate an interrupt, write shared memory, or send a mailbox command.
It does not touch the Wi-Fi controller.

`codec_valid=Y` means the local codec check passed. `found=N` means no
modem endpoint was found. This is a missing hardware dependency result,
not a modem function pass. The builder's stable kernel DTB has no modem
PCIe controller node. Expect that first check to report the missing node.

## Status and next stage

The aarch64 module compiles and links with Clang and `W=1` against the
exact stable kernel development files. Its kernel version and empty device
aliases passed. Codec vectors and buffer limits passed with AddressSanitizer
and UndefinedBehaviorSanitizer. On 26 December 2026, the synthetic codec
passed on the phone. Controller, CP interface, and endpoint checks
returned absent. No modem was started.

The stable kernel has `CONFIG_WWAN` disabled. The native modem PCIe node,
protected power sequence, authenticated boot, mailbox and DMA queues,
fragment handling, WWAN ports, ModemManager, calls, and data remain open.
Do not enable the unused controller from this preparation test.
Add each dependency as a separate hardware test. Keep firmware and all
modem calibration partitions unchanged until the boot path is verified.
