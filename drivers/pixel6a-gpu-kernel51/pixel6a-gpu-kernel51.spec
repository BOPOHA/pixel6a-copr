# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global kver 7.3.0-pixel6a.51.fc45.aarch64
Name:           pixel6a-gpu-kernel51
Version:        7.3
Release:        2%{?dist}
Summary:        Mali-G78 Panfrost module for Pixel 6a kernel 51
License:        GPL-2.0-only
URL:            https://github.com/Rocho-EL-Locho/linux-gs101
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{version}.tar.xz
Patch0:         0001-panfrost-import-reference-g78-model.patch
Patch1:         0002-panfrost-separate-g78-features-and-revision.patch
Patch2:         0003-gpu-add-fixed-gs101-board-interface.patch
Patch3:         0004-gpu-add-read-only-stock-temperature-helper.patch
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kmod
Provides:       pixel6a-gpu-uname-r = %{kver}

%description
Pinned Mali-G78 model and revision data with a fixed GS101 board interface.
Use an exact kernel 51 build. Keep the first clock at 151 MHz with one
operating point. ACPM controls rail voltage. The package does not enable
hardware nodes or automatic startup. Rendering requires a hardware test.
The optional helper reads stock GPU temperature and ACPM clock rates.
Set enable=1 only during a guarded test. It changes no hardware state.
Keep kernel 33 RAM recovery files and the existing Fedora root.

%prep
%autosetup -p1 -n linux-%{version}

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    CONFIG_DRM_PANFROST=m M="$PWD/drivers/gpu/drm/panfrost" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/drivers/gpu/drm/panfrost" INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-gpu INSTALL_MOD_STRIP=1 DEPMOD=/usr/bin/true modules_install
find %{buildroot} -name modules.order -o -name modules.builtin | xargs -r rm -f

%check
for module in panfrost gpu-thermal-read; do
    test "$(modinfo -F vermagic drivers/gpu/drm/panfrost/$module.ko | cut -d ' ' -f1)" = '%{kver}'
done

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license COPYING LICENSES/preferred/GPL-2.0
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-gpu/

%changelog
* Tue Dec 22 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-2
- Add the tested read-only stock GPU sensor and clock helper.
- Keep the signed Panfrost source and fixed operating point unchanged.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-1
- Add documented G78 model and fixed GS101 board interfaces.
- Keep hardware nodes disabled until rendering tests pass.
