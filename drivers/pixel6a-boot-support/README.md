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


## Driver policy

Release `1.0-2` owns the UFS driver selection and firmware loading rules.
`95-pixel6a.conf` selects the dracut module and UFS drivers.
`firmware-modules.conf` lists the firmware-dependent modules once.
The RPM build uses this list to generate two files:

- `/usr/lib/dracut/dracut.conf.d/95-pixel6a.conf` excludes them from the initramfs.
- `/usr/lib/modprobe.d/70-pixel6a-firmware.conf` blocks automatic loading in rootfs.

The root config also disables AOC firmware autoload. Runtime services load
the drivers after stock firmware extraction succeeds. Both boot stages
retain this rule. The builder keeps generic dracut options.

The runtime requires boot support `1.0-2`. Build and publish both updated
RPMs before building images. Source checks and COPR build `11598550`
passed. On 26 December 2026, all three images were built and flashed.
Userdata root selection and USB SSH passed. A normal reboot passed.

## USB networking

The initramfs starts an ECM USB network device by default.
Release 1-5 sets its interface name pattern to `p6a-usb%d`.
Linux 7.3 requires exactly one `%d` in this setting.
The kernel creates `p6a-usb0` when the first function starts.
A fixed `p6a-usb0` setting fails before the gadget binds to the USB controller.
The rule is in [Linux 7.3 `gether_set_ifname`](https://github.com/torvalds/linux/blob/v7.3/drivers/usb/gadget/function/u_ether.c).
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
Release 1-3 also supplies an optional SSH server for the initramfs.
The builder enables it when it has an authorized public key.
Configure an SSH public key for user `pixel6a` before an SSH login.
The builder does not supply login credentials.

## Initramfs SSH

Set `PIXEL6A_AUTHORIZED_KEYS` to an authorized public key file before dracut runs.
Set `PIXEL6A_SSH_HOST_KEY` to an Ed25519 private host key file.
The module copies both files into the initramfs. It also installs the SSH server,
its session and authentication helpers, and boot diagnostic commands.
The RPM contains no keys.

SSH listens only on `172.16.42.1`. It accepts root public key authentication.
Password authentication, PAM, and forwarding are disabled.
The SSH unit starts after USB networking. It stops before the root switch.
Use the builder's `known_hosts` file for strict host key checks.
SSH cannot run if the kernel or initramfs fails before the USB service starts.

Set one USB mode in `pixel6a-builder/boot/boot.cmdline`, then build new images:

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
Release 1-6 checks the final `root=` value in the live boot parameters.
The bootloader can add `root=/dev/ram0` before the value from the boot image.
Systemd and the verifier must select the same final value.
The builder still requires one root selector in its packed boot parameters.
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
On 26 December 2026, the complete image build and phone tests passed.
The phone booted from `PARTLABEL=userdata`. USB SSH and slot confirmation
passed after flashing and a normal reboot.
