# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global kver 7.3.0-pixel6a.32.fc45.aarch64
%global driver_dir drivers/trusty

Name:           pixel6a-trusty
Version:        7.3
Release:        2%{?dist}
Summary:        Google Trusty core transport test for Pixel 6a
License:        GPL-2.0-only
URL:            https://android.googlesource.com/kernel/google-modules/trusty/
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{version}.tar.xz
Patch64:        0064-trusty-import-google-transport.patch
Patch65:        0065-trusty-adapt-external-core-to-fedora32.patch
Patch66:        0066-trusty-add-bluejay-fast-call-test.patch
Patch68:        0068-trusty-add-temporary-bluejay-node.patch
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
BuildRequires:  glibc-devel
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kmod

%description
The Google Trusty core and IRQ transport with a separate Bluejay fast-call
test. Build with exact kernel 32 development files. Google source and
Fedora changes are separate RPM Patch sources. The test needs enable=1.
It checks the real firmware version and transport API. No firmware load,
reset, test service, or debug command is sent. GSA, AOC, Virtio, IPC, and
audio playback are separate work. Use USB SSH and timed RAM recovery.

%prep
%autosetup -n linux-%{version} -p1

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/%{driver_dir}" CONFIG_TRUSTY=m CONFIG_TRUSTY_IRQ=y modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/%{driver_dir}" CONFIG_TRUSTY=m CONFIG_TRUSTY_IRQ=y \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-trusty INSTALL_MOD_STRIP=1 \
    DEPMOD=/usr/bin/true modules_install
find %{buildroot} -name modules.order -o -name modules.builtin | xargs -r rm -f

%check
for name in trusty-core pixel6a_trusty_test pixel6a_trusty_node; do
    test "$(modinfo -F vermagic %{driver_dir}/$name.ko | cut -d ' ' -f 1)" = '%{kver}'
done

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license COPYING
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-trusty/

%changelog
* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-2
- Add a temporary Bluejay Trusty node with reversible IRQ mapping.
- Verify core and IRQ binding, shared pages, removal, and reload on kernel 32.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-1
- Build the pinned Google core and IRQ transport with Fedora APIs.
- Add a manual bounded Bluejay fast-call test.
