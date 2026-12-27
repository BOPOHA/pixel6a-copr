# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global upstream_version 7.3
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}
%global driver_dir drivers/gpu/drm/pixel6a-native

Name:           pixel6a-display-native
Version:        7.3.0
Release:        2%{?dist}
Summary:        Native GS101 display modules for Pixel 6a stable kernel
License:        GPL-2.0-only
URL:            https://github.com/Rocho-EL-Locho/linux-gs101
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{upstream_version}.tar.xz
Source1:        test-sysmmu-state.py
Patch0:         0097-display-import-native-reference.patch
Patch1:         0098-display-adapt-bluejay-linux.patch
Patch2:         0099-display-import-bluejay-panel.patch
Patch3:         0100-display-preserve-bluejay-panel-handover.patch
Patch4:         0101-display-add-staged-dsi-probe.patch
Patch5:         0102-display-set-iommu-module-owner.patch
Patch6:         0103-display-use-opaque-primary-plane.patch
Patch7:         0106-display-send-sleep-before-host-stop.patch
Patch8:         0107-display-delay-te-until-frame.patch
Patch9:         0115-display-accept-disabled-sysmmu-identity.patch
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
BuildRequires:  python3
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kmod
Provides:       pixel6a-display-native-uname-r = %{kver}

# Replace the previous package name during an RPM upgrade.
Provides:       pixel6a-display-native-kernel51 = %{version}-%{release}
Obsoletes:      pixel6a-display-native-kernel51 < %{version}-%{release}

%description
Pinned GS101 DRM and SysMMU v8 source with a standard Bluejay panel port.
Use the stock 684 Mbps clock and fixed 60 Hz mode. Verify the active panel
before handover. Keep display power and clocks during the first tests.
The package does not enable hardware nodes or automatic startup.
The DRM and SysMMU modules require a cold RAM reboot after a load test.
and the existing Fedora root.
Firmware and calibration are not included.

%prep
%autosetup -p1 -n linux-%{upstream_version}

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/%{driver_dir}" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/%{driver_dir}" INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-display-native \
    INSTALL_MOD_STRIP=1 DEPMOD=/usr/bin/true modules_install
find %{buildroot} -name modules.order -o -name modules.builtin | xargs -r rm -f

%check
python3 %{SOURCE1} %{driver_dir}/drivers/iommu/samsung-iommu.c
for name in gs101-drm pixel6a-sysmmu pixel6a-bluejay-panel; do
    test "$(modinfo -F vermagic %{driver_dir}/$name.ko | cut -d ' ' -f 1)" = '%{kver}'
    test "$(modinfo -F license %{driver_dir}/$name.ko)" = GPL
done
for name in gs101-drm pixel6a-sysmmu; do
    if llvm-nm %{driver_dir}/$name.ko | grep -wq cleanup_module; then exit 2; fi
done

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license COPYING LICENSES/preferred/GPL-2.0
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-display-native/

%changelog
* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-2
- Accept disabled SysMMU identity mode when hardware access passes.
- Keep warnings for translation clients and inaccessible hardware.

* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
