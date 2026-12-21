# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global kver 7.3.0-pixel6a.51.fc45.aarch64
%global driver_dir drivers/gpu/drm/pixel6a-native

Name:           pixel6a-display-native-kernel51
Version:        7.3
Release:        6%{?dist}
Summary:        Native GS101 display modules for Pixel 6a kernel 51
License:        GPL-2.0-only
URL:            https://github.com/Rocho-EL-Locho/linux-gs101
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{version}.tar.xz
Patch0:         0097-display-import-native-reference.patch
Patch1:         0098-display-adapt-bluejay-kernel40.patch
Patch2:         0099-display-import-bluejay-panel.patch
Patch3:         0100-display-preserve-bluejay-panel-handover.patch
Patch4:         0101-display-add-staged-dsi-probe.patch
Patch5:         0102-display-set-iommu-module-owner.patch
Patch6:         0103-display-use-opaque-primary-plane.patch
Patch7:         0106-display-send-sleep-before-host-stop.patch
Patch8:         0107-display-delay-te-until-frame.patch
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kmod
Provides:       pixel6a-display-native-uname-r = %{kver}

%description
Pinned GS101 DRM and SysMMU v8 source with a standard Bluejay panel port.
Use the stock 684 Mbps clock and fixed 60 Hz mode. Verify the active panel
before handover. Keep display power and clocks during the first tests.
The package does not enable hardware nodes or automatic startup.
The DRM and SysMMU modules require a cold RAM reboot after a load test.
Keep installed kernel 33 recovery and the existing Fedora root.
Firmware and calibration are not included.

%prep
%autosetup -p1 -n linux-%{version}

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
* Tue Dec 22 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-6
- Keep TE off until the panel start commands finish.
- Enable TE pins before the first frame.

* Tue Dec 22 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-5
- Send the stock sleep command before the DSI host stops.
- Keep unprepare limited to panel reset and VCI release.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-4
- Limit the first native primary plane to opaque XRGB8888 frames.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-3
- Set the IOMMU operations module owner for Linux 7.3 registration.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-2
- Add staged DSI probing without a DRM master.
- Require active power domains and keep PHY state at probe.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-1
- Import documented GS101 DRM and SysMMU v8 source.
- Use verified Bluejay clocks and checked panel handover.
- Keep hardware nodes and automatic startup disabled.
