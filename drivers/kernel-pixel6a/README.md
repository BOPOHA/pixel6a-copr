# Stable Pixel 6a kernel

Build Linux 7.3 for Fedora 45 aarch64 and Google Pixel 6a, Bluejay.
The RPM version is `7.3.0-1.fc45`. The kernel ABI is
`7.3.0-pixel6a.fc45.aarch64`. The RPM release is separate from the ABI.
The stable source patches and configuration are unchanged.

The RPM contains the compressed kernel, modules, configuration, and
Bluejay Device Tree. The devel RPM contains the completed configuration,
generated headers, module symbols, and Kbuild tools.
External modules must require the exact ABI.

## Interfaces and limits

The kernel supplies touch, protected battery access, thermal zones,
CPU frequency control, USB networking, and the interfaces for the
separate display, GPU, audio, Wi-Fi, Bluetooth, NFC, and video RPMs.
Runtime services check hardware values before they load external modules.
Keep the tested thermal, charge, speaker, and fixed GPU limits.

RTC class, GNSS class, WWAN, and memoryless force feedback are disabled.
The Device Tree has no modem PCIe controller node. The new manual test
packages do not change these kernel settings. Camera capture, full CPU
limits, dynamic GPU control, suspend, and enforcing SELinux need tests.
Earlier device results remain in Git and the image builder documentation.
Test the normalized RPMs on the device before release.

## Build

```sh
make copr-build package=kernel-pixel6a
```

Push the source commit first. COPR creates the source RPM from Git.
The build checks the resolved configuration and Device Tree resources.
It also compiles an external module against the packaged devel files.
Do not build an SRPM on the development host.

## Sources

- https://android.googlesource.com/kernel/devices/google/bluejay/+/4dfaec9d2702c67a33093e2bf8cab0c9dd9db075/display/panel-samsung-s6e3fc3_6a.c
- https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-7.3.tar.xz
- https://gitlab.nura.eco/nura/linux/-/tree/e8f42849a581ea8e915ad0f10c25951e696dc6b5/drivers/input/touchscreen/fts_spi
- https://android.googlesource.com/kernel/google-modules/soc/gs/+/204078758737776959ecc85c527a00fd2cabb62f/
- https://github.com/Rocho-EL-Locho/linux-gs101/tree/6128a6d38e88848ea4b3d9ce2ece221c9b46de50
- https://github.com/Rocho-EL-Locho/linux-gs101/blob/6128a6d38e88848ea4b3d9ce2ece221c9b46de50/drivers/thermal/samsung/gs101-acpm-tmu.c
- https://android.googlesource.com/kernel/devices/google/gs101/+/refs/tags/android-16.0.0_r0.9/dts/gs101.dtsi

## License

The spec uses MIT. Linux patches use GPL-2.0-only. Preserve imported
license and copyright headers. Original Device Tree files can use
GPL-2.0-only OR MIT. Existing GPL-only files keep their licenses.
No proprietary firmware or calibration data is included.
