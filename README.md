# Fedora kernel for Pixel 6a

Build an aarch64 RPM with the Linux v7.3 kernel, matching modules, and the
Bluejay Device Tree. The kernel source archive is checked by SHA-256.

```sh
sudo dnf install rpm-build gcc make clang lld llvm bc bison flex m4 lz4 kmod curl
make build
make srpm
make clean
```

Use the `fedora-45-aarch64` COPR chroot and the custom SRPM method. Set the
SRPM build file to `.copr/Makefile`. The files go in `out/`. Clean removes
build output and keeps the downloaded kernel archive.

The RPM puts `vmlinuz`, `Image.lz4`, `config`, and
`dtb/exynos/google/gs101-bluejay.dtb` in `/usr/lib/modules/<release>/`.
The boot builder uses the same module release. The kernel builds the UFS
driver as a module so the initial RAM boot can omit it.
