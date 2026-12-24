# Pixel 6a hardware runtime

This RPM supplies protected hardware startup for Fedora 45.
It uses the existing driver RPMs for exact kernel 51.
It contains no copied kernel modules or device firmware.

The startup source comes from `pixel6a-private/device/runtime/`.
The charge policy comes from `pixel6a-image/device/ram/charge-policy.sh`.
The original MIT license is retained. Release 1-2 adds CPU protection, audio, Bluetooth, native display, GPU,
NFC, camera GPIO, media keys, and display wake. The installed paths use
`/usr/libexec/pixel6a/`. The Wi-Fi helper has no saved network identifier.
The runtime module package requires release 1-2 for eight-byte Device Tree
alignment. All firmware stays local. Audio reads factory calibration from
the device persist partition with `ro,noload`. AOC loads once per boot.
Native display and GPU startup retain live Device Tree checks and fixed
GPU rates. The desktop selects GLES2 only after the GPU shader check passes.
Normal startup uses bounded systemd services. Hardware tests must use a
separate 180-second recovery timer.

Battery startup checks the stock model and learned-state CRC. It checks
voltage, temperature, charge inhibit, and EEPROM readback. It writes only
the volatile gauge through the guarded driver. The timer inhibits charge
at 80 percent and resumes below 78 percent when valid data permit charging.
Missing or invalid battery data keep charging inhibited.

Wi-Fi startup selects the exact vendor modules and checks their kernel ABI.
It requires these stock files under `/usr/lib/firmware/updates/brcm/`:

- `brcmfmac4389c1-pcie.bin`
- `brcmfmac4389c1-pcie.txt`
- `brcmfmac4389c1-pcie.txt_ES21`
- `brcmfmac4389c1-pcie.clm_blob`

Supply these files locally. Keep them out of public Git.
Select a network through Settings or NetworkManager after startup.
The service does not select a saved private connection.

On 24 December 2026, the phone test reports 96 percent, about 29.5 C,
and battery health Good. Charging stays inhibited. Wi-Fi startup and
scanning pass. A second automatic startup and physical cold boot remain open.

Build this package through public COPR SCM:

```sh
make copr-build package=pixel6a-runtime
```
