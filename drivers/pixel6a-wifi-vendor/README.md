# Google BCM4389 vendor Wi-Fi RPM

Build `pixel6a-wifi-vendor` for exact kernel
`7.3.0-pixel6a.32.fc45.aarch64`. The RPM contains `bcmdhd4389` and a
separate GS101 PCIe module. Firmware and calibration remain private inputs.

## Patch sources

| Patch | Source or change |
| --- | --- |
| 55 | Complete Google BCM4389 source at `3c27c64da28d46fdf0298e0956381cf6fac5d83d`. |
| 56 | Rocho GS101 port at `c5d9fc4948690e13de595bf0cd7a68bcef6ad445`. |
| 57 | GS101 PCIe control at `6128a6d38e88848ea4b3d9ce2ece221c9b46de50`. |
| 58 | Fedora Linux 7.3 APIs, GPIO descriptors, and PCIe resources. |
| 62 | Register and check the real PCI interrupt before firmware start. |
| 63 | Use Bluejay INTx SPI 509. SPI 510 is the separate MSI line. |
| 67 | Keep one station for Phosh. Remove Android dummy and secondary stations. |

The Google import and Rocho import have the same source tree before
port changes. The reviewed newer Google branch did not add a transmit
protocol fix. Keep the complete vendor message protocol. The earlier
brcmfmac test package stalled during repeated traffic and is removed.

Sources:

- https://android.googlesource.com/kernel/google-modules/wlan/bcmdhd/bcm4389/+/3c27c64da28d46fdf0298e0956381cf6fac5d83d/
- https://github.com/Rocho-EL-Locho/bcmdhd-gs101/tree/c5d9fc4948690e13de595bf0cd7a68bcef6ad445
- https://github.com/Rocho-EL-Locho/linux-gs101/blob/6128a6d38e88848ea4b3d9ce2ece221c9b46de50/drivers/pci/controller/dwc/pcie-gs101-exynos.c

The PCIe provider controls WLAN power and channel 1. Initial tests use
Gen1 x1 and manual loading. Runtime idle, L1 substates, and out-of-band
wake are deferred. Do not restore the invalid HSI2 syscon access at
`0x4000` from the first candidate. Do not use success-returning stubs.

## Verified result

Signed release 6, COPR `11567917`, passes firmware, scan, saved connection,
DHCP, Wi-Fi default routing, Internet requests, disconnect, reconnect,
and unload. A 100 MB download took 2.203 seconds. Upload took 2.020
seconds. Both passed SHA256. Direct IP HTTP returned 403. Google HTTPS
returned 200. USB was a local debug link, with no Internet gateway.

The user reported fast.com 170 Mbps down and 120 Mbps up. The same AP
was faster on a Pixel 9a. The driver reported 5200 MHz. Scan selection
and speed work are deferred. Long traffic, fault recovery, and suspend
remain untested.

Release 7, COPR `11567956`, passes native and public builds. Its Phosh
scan correction still needs a device test. Keep tested release 6 loaded
while audio work proceeds.

## Build

Run from the independent repository root:

```sh
make build package=pixel6a-wifi-vendor jobs=4
make native-vendor-source source_archive=out/native-vendor-source.tar.xz
```

Public COPR uses `--subdir drivers/pixel6a-wifi-vendor` and
`--spec pixel6a-wifi-vendor.spec`. See [release commands](../../README.md).

## License

The spec is `MIT`. Linux kernel code patches use `GPL-2.0-only`.
Preserve every imported license and copyright header. Newly authored
Device Tree files may use `GPL-2.0-only OR MIT`. Existing imported
GPL-only Device Tree files remain GPL-only. Firmware is a private input
and is excluded from this repository's open-source license.
