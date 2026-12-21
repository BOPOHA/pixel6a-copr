# Kernel and driver build reuse

`kernel-pixel6a-devel` supplies the exact completed configuration,
generated headers, Kbuild tools, and module symbols. Its directory is
`/usr/src/kernels/KERNEL_RELEASE`. A standard Fedora kernel-devel package
has a different configuration and cannot replace it.

An external driver spec uses these exact dependencies:

```spec
BuildRequires: kernel-pixel6a-devel-uname-r = KERNEL_RELEASE
Requires: kernel-pixel6a-uname-r = KERNEL_RELEASE
```

The runtime capability is valid RPM syntax. Its value must match
`uname -r`. Rebuild driver RPMs for each new kernel release.
An external module cannot add an absent kernel API or Device Tree node.
Changes to the kernel configuration, ABI, or built-in code need a new
kernel build and a RAM boot test.

## Public release builds

COPR builds source RPMs from the complete repository checkout.
`.copr/Makefile` selects `drivers/PACKAGE/PACKAGE.spec`. The build works
from the selected driver directory or the repository root. `make copr-sync`
sets each package to its current directory and the selected Git ref.
Only the selected spec's local sources and patches enter RPM SOURCES.
The kernel source archive is downloaded and checked with SHA256.

COPR uses native aarch64 Clang and four jobs. Persistent COPR compiler
cache reuse is not verified. Do not claim that a full COPR kernel build
reuses old compiled objects. The development package lets driver-only
RPMs reuse kernel build interfaces.

## Short device builds

Use the source exporters from the repository root. They apply the
selected RPM patches without fuzz. Each archive has the source revision,
expanded spec, exact kernel release, and a checksum manifest.

The image repository builds modules through USB SSH as `pixel6a-build`.
It uses a private copy of the exact development tree, four Clang jobs,
and a 256 MB ccache limit. It checks module symbols and vermagic.
Native vendor Wi-Fi and Trusty builds passed on kernel 32.
The Trusty core build took 10.537 seconds. It used 1.4 MB for source
and objects. A corrected vendor Wi-Fi rebuild took about 9.5 seconds.

Native modules are test candidates. Signed COPR RPMs remain the release
artifacts. Verify signatures and checksums before offline DNF updates.
Reuse the Fedora rootfs. A driver update does not need an image rewrite.
