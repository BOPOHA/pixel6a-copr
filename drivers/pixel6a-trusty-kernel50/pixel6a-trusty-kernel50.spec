# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global kver 7.3.0-pixel6a.50.fc45.aarch64
%global driver_dir drivers/trusty

Name:           pixel6a-trusty-kernel50
Version:        7.3
Release:        4%{?dist}
Summary:        Google Trusty authenticated transport for Pixel 6a
License:        GPL-2.0-only
URL:            https://android.googlesource.com/kernel/google-modules/trusty/
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{version}.tar.xz
Patch64:        0064-trusty-import-google-transport.patch
Patch65:        0065-trusty-adapt-external-core-to-fedora32.patch
Patch66:        0066-trusty-add-bluejay-fast-call-test.patch
Patch68:        0068-trusty-add-temporary-bluejay-node.patch
Patch69:        0069-trusty-adapt-virtio-ipc-to-linux73.patch
Patch75:        0075-trusty-use-virtio-maps-and-safe-ipc-removal.patch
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
Provides:       pixel6a-trusty-uname-r = %{kver}

%description
Google Trusty core, IRQ, Virtio, and IPC transport for exact kernel 50.
Google source and Fedora changes are separate RPM Patch sources.
The temporary Bluejay node needs enable=1. Set virtio=1 for IPC tests.
Use USB SSH and timed RAM recovery. Audio playback needs GSA and AOC.

%package devel
Summary:        Exact Trusty headers and symbols for external drivers
Requires:       %{name} = %{version}-%{release}
Provides:       pixel6a-trusty-devel-uname-r = %{kver}

%description devel
Trusty headers and module symbols for the exact kernel 50 GSA build.

%prep
%autosetup -n linux-%{version} -p1

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/%{driver_dir}" CONFIG_TRUSTY=m CONFIG_TRUSTY_IRQ=y \
    CONFIG_TRUSTY_VIRTIO=m CONFIG_TRUSTY_VIRTIO_IPC=m modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/%{driver_dir}" CONFIG_TRUSTY=m CONFIG_TRUSTY_IRQ=y \
    CONFIG_TRUSTY_VIRTIO=m CONFIG_TRUSTY_VIRTIO_IPC=m \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-trusty INSTALL_MOD_STRIP=1 \
    DEPMOD=/usr/bin/true modules_install
install -D -m 0644 %{driver_dir}/Module.symvers \
    %{buildroot}/usr/src/pixel6a-trusty/%{kver}/Module.symvers
install -d %{buildroot}/usr/src/pixel6a-trusty/%{kver}/include/linux \
    %{buildroot}/usr/src/pixel6a-trusty/%{kver}/include/uapi/linux
cp -a include/linux/trusty %{buildroot}/usr/src/pixel6a-trusty/%{kver}/include/linux/
cp -a include/uapi/linux/trusty %{buildroot}/usr/src/pixel6a-trusty/%{kver}/include/uapi/linux/
find %{buildroot} -name modules.order -o -name modules.builtin | xargs -r rm -f

%check
for name in trusty-core trusty-virtio trusty-ipc pixel6a_trusty_test pixel6a_trusty_node; do
    test "$(modinfo -F vermagic %{driver_dir}/$name.ko | cut -d ' ' -f 1)" = '%{kver}'
done

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license COPYING
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-trusty/

%files devel
/usr/src/pixel6a-trusty/%{kver}/

%changelog
* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-4
- Build unchanged driver source for exact RAM kernel 50.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-4
- Build the tested audio source for exact kernel 37.
- Keep the exact kernel 33 packages installed for RAM recovery.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-4
- Use Linux 7.3 Virtio maps and safe IPC removal.
- Native HWMGR state, IRQ delivery, and removal tests pass.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-3
- Build Virtio and IPC with Linux 7.3 APIs and exact kernel 37.
- Add exact Trusty headers and symbols for authenticated GSA builds.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-2
- Add a temporary Bluejay Trusty node with reversible IRQ mapping.
- Verify core and IRQ binding, shared pages, removal, and reload on kernel 32.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-1
- Build the pinned Google core and IRQ transport with Fedora APIs.
- Add a manual bounded Bluejay fast-call test.
