# Pixel 6a boot support

This noarch RPM supplies USB networking and root verification for Fedora 45.
Build the RPM once per package version in COPR. Reuse it in each image build.
The image builder still creates an initramfs for the installed kernel.
The RPM contains scripts and settings. It contains no prebuilt initramfs.

The package owns its dracut module, USB helper, systemd units, udev rules,
and NetworkManager connection. The image builder only installs the RPM,
enables the USB unit, and runs dracut.

Commit and push the reviewed package source before the COPR build.
From the root of `pixel6a-copr`, run:

```sh
make copr-build package=pixel6a-boot-support
```

The SCM build uses the standard package path and does not need Linux sources.
The package must be available in COPR before `pixel6a-builder` can build images.


## USB networking

The initramfs starts an ECM USB network device by default.
The installed system uses the same device and address.
The initramfs unit does not disconnect USB when systemd starts the installed system.
The installed unit keeps an existing matching device when it starts.
NetworkManager selects its connection by the device MAC address.
The RPM installs the connection file with permissions `0600`.

The phone uses `172.16.42.1/24`. Set the host USB network interface to
`172.16.42.2/24`. Do not set a gateway on this connection.
For example, replace `USB_INTERFACE` with the host interface name:

```sh
nmcli connection add type ethernet ifname USB_INTERFACE con-name pixel6a-usb \
    ipv4.method manual ipv4.addresses 172.16.42.2/24 \
    ipv4.never-default yes ipv6.method disabled
nmcli connection up pixel6a-usb
```

The host can need administrator permission to change its network configuration.
The image build still runs without host root access.
USB networking supports SSH, file transfer, and other IP services.
It does not supply DHCP or Internet sharing by default.
SSH starts after the installed system boots. It does not start in the initramfs.
Configure an SSH public key for user `pixel6a` before an SSH login.
The builder does not supply login credentials.

Set one USB mode in `pixel6a-builder/config/boot.cmdline`, then build new images:

| Boot parameter | Result |
| --- | --- |
| `rd.pixel6a.usb=ecm` | Use ECM. This is the default. |
| `rd.pixel6a.usb=rndis` | Use RNDIS for a host that requires it. |
| `rd.pixel6a.usb=off` | Disable USB networking during boot and after boot. |

To disconnect USB networking after boot, run
`systemctl stop pixel6a-usb.service` as root on the phone.
To connect it again, run `systemctl start pixel6a-usb.service`.
The service removes only its own USB network device.
Other USB accessories also need the correct USB host or device role.

Pixel 6a does not support native DisplayPort output through USB-C.
A standard USB-C display cable will not work.
USB networking does not change this hardware limit.
USB graphics adapters need separate Linux driver support and device tests.

## Root checks

Release 1-2 or later requires `root=PARTLABEL=userdata` in the boot image.
The image `fstab` also uses `PARTLABEL=userdata`.
Verification selects the existing GPT partition named `userdata`.
It does not use a filesystem UUID, partition UUID, or filesystem `LABEL`.
Build this updated release in COPR before building images with this root selector.

The initramfs keeps UFS partitions read-only.
Before systemd can check or mount the root filesystem, verification requires:

- Exactly one UFS partition with `PARTLABEL=userdata`.
- An ext4 filesystem.
- A read-only block device.
- A regular `/.pixel6a-fedora-root` marker, with no symbolic link.

The marker check mounts ext4 with `ro,noload,nodev,nosuid,noexec`.
The `noload` option prevents journal replay.
Verification unmounts the probe before it permits writes to userdata.
Other UFS partitions stay read-only.
If a check fails, systemd does not run root filesystem checks or mount userdata.
The marker detects an incorrect installation. It is not an authentication check.

SELinux still starts in permissive mode and relabels the filesystem on first boot.
Wait for the relabel operation and automatic restart.
These changes do not need a manual `setfiles` command.

## Checks

The scripts passed USB and root checks with simulated hardware.
Dracut installation and systemd ordering checks passed.
A complete image build and phone tests remain.
