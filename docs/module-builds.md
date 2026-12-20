# Kernel and driver build reuse

## Current limit

COPR builds each kernel in a clean build directory. The recorded kernel
28 build used native aarch64 Clang and four compiler jobs. The spec has
no ccache configuration. No persistent compiler cache is verified.
Do not claim that repeated full kernel builds reuse compiled objects.

The rootfs and boot sysroot are reused on the host. A kernel-only DNF
update keeps the device rootfs. These steps do not reuse kernel objects.

## Matching development package

Kernel 31 supplies `kernel-pixel6a-devel`. It contains the completed
configuration, generated headers, Kconfig files, module symbols, and
Kbuild tools for the exact Pixel kernel release. The files are under
`/usr/src/kernels/KERNEL_RELEASE`. The standard `build` link points there.
The exported Makefile keeps the same local version by default.
Candidate 31 exports that setting to the Kbuild version script.
Build 30 stopped because the script did not receive the release suffix.
Public COPR build `11567081` passed the exact release and external-module
checks. Both RPM signatures passed. The module was compiled against the
exported directory after RPM build-root processing. Its vermagic starts
with `7.3.0-pixel6a.31.fc45.aarch64`.

The package omits the full kernel image and driver object tree. The
runtime kernel package does not require the development package.
Install the development package only in a driver build environment.
A standard Fedora `kernel-devel` package has a different release and
configuration. It cannot replace these matching build files.

COPR compiles a small external module against the packaged directory.
The check verifies that Kbuild can find its headers and tools. It also
checks the module vermagic. A package build is not complete until that
check passes. The test module is not installed or loaded on the phone.

## Driver-only RPM path

Use the matching development RPM in the COPR aarch64 build root.
An external driver spec must require the exact build release:

```spec
BuildRequires: kernel-pixel6a-devel-uname-r = KERNEL_RELEASE
BuildRequires: clang
BuildRequires: lld
BuildRequires: llvm
BuildRequires: make
Requires: kernel-pixel6a-uname-r = KERNEL_RELEASE
```

Use external Kbuild for a driver that supports it:

```sh
make -C /usr/src/kernels/KERNEL_RELEASE ARCH=arm64 LLVM=1 \
    M="$PWD" modules
```

Keep the kernel release fixed for these driver builds. Kernel ABI,
configuration, built-in driver, and Device Tree changes still need a
full kernel build. An external module cannot add an absent kernel API.
The development package does not supply missing Device Tree nodes.

Keep downstream imports in documented RPM `Patch` sources. Submit
driver RPMs through public COPR SCM builds. Do not build a source RPM
on the user's host. `packaging/pixel6a-wifi.spec` is the first driver-only
candidate. The root SCM entry selects it by spec name. Public build
`11567167` passed. Its build phase took 38 seconds. Release 2 build
`11567199` passed in 40 seconds of build time. Native signed DNF upgrade,
module selection, and all three firmware radio sections passed on
kernel 31. Firmware then trapped on an H2D message. No interface or scan
passed. Release 3 tests the message epoch and reserves control buffers.
It keeps the kernel 31 release fixed. See `drivers/wifi/README.md`.

Release 4 build `11567248` passed. Its build phase took 37 seconds.
The signed native DNF upgrade and Wi-Fi scan passed on Bluejay. Both
2.4 GHz and 5 GHz access points appeared. The full kernel, root file
system, and boot images were reused. Association and data tests remain
pending. Driver warnings still need correction.

Release 5 build `11567304` passed in 36 seconds of build time. The signed
native update passed. Its clean RAM test passed scanning without packet
ID allocation warnings. Association failed at the firmware join format.
Release 6 adds a message layout test and the BCM4389-only join conversion.
The full kernel, rootfs, and boot images remain unchanged.

Release 6 build `11567324` passed in 37 seconds of build time. Its three
production tests and native signed update passed. Association, DHCP,
and ping passed on Bluejay. A larger TCP transfer stalled. Release 7
tests common header phase changes on ring wrap. It uses the same kernel
31 development package and does not rebuild the full kernel.

Release 7 build `11567445` passed in 36 seconds of RPM build time.
Association, DHCP, ping, and an initial DNS query passed. The 1 MiB
transfer stopped after 648 KiB. A clean boot returned HTTP status 403
from the user test IP address. Release 8 explicitly keeps `CONFIG_BRCMDBG=y` in
the external module build. The base configuration already enables it. It adds receive buffer counts and ring
state to the existing debugfs report. It reuses kernel 31 development
files. No full kernel or local source RPM build is needed.

The packaged host tools are aarch64 executables from the native COPR
build. Use an aarch64 build root. A cross build on an x86_64 host needs
separate native host tools. It is not the initial reuse path.

Release 8 build `11567458` and the signed native update passed. Direct IP
HTTP returned status 403. The 1 MiB transfer stopped after 632 KiB.
The transmit ring held 510 outstanding packets and 209 queued packets.
Release 9 tests the existing TCM ring index fallback for BCM4389 only.
Its production helper test passes. Hardware results remain pending.

Release 9 build `11567465` passed. Source build took 55 seconds and RPM
build took 38 seconds. All three production tests and the signed native
update passed. TCM indices repeated the full transmit ring and transfer
stall. Release 10 restores advertised DMA indices and tests the BCM4389
version 7 host capability field. No full kernel rebuild is needed.

Release 10 build `11567474` passed. Source and RPM builds each took
38 seconds. The signed native update passed. The host capability test
failed at firmware start and created no Wi-Fi interface. Release 11
excludes the failed TCM and host capability patches. It tests complete
flow creation message initialization against the release 8 transport.

Release 11 build `11567484` passed. Source build took 34 seconds and RPM
build took 37 seconds. The signed native update, direct IP HTTP, and ping
passed. The transfer stopped after 640 KiB. The log proved stale priority
and interrupt vector fields in a reused control slot. Clearing the fields
did not fix the full transmit ring. Release 12 tests the version 7 shared
buffer ABI and host trap storage. It reuses kernel 31 development files.
