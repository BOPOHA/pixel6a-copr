# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global kver 7.3.0-pixel6a.37.fc45.aarch64

Name:           pixel6a-display-cal-kernel37
Version:        7.3
Release:        1%{?dist}
Summary:        GS101 DSIM register library for Pixel 6a kernel 37
License:        GPL-2.0-only
URL:            https://android.googlesource.com/kernel/google-modules/display/samsung/
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{version}.tar.xz
Patch0:         0090-display-import-gs101-dsim-cal.patch
Patch1:         0091-display-build-dsim-cal-modules.patch
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kmod
Provides:       pixel6a-display-cal-uname-r = %{kver}

%description
Original GS101 DSIM register code and the Google secure-call interface.
Build for exact kernel 37. This is native display preparation. It has no
display Device Tree node, hardware probe, or automatic startup service.
Keep simpledrm and installed kernel 33 recovery. Firmware is not included.

%prep
%autosetup -p1 -n linux-%{version}

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/drivers/gpu/drm/pixel6a" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/drivers/gpu/drm/pixel6a" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-display-cal \
    INSTALL_MOD_STRIP=1 DEPMOD=/usr/bin/true modules_install
find %{buildroot} -name modules.order -o -name modules.builtin | xargs -r rm -f

%check
for name in pixel6a-exynos-el3 pixel6a-dsim-cal; do
    module=drivers/gpu/drm/pixel6a/$name.ko
    test "$(modinfo -F vermagic "$module" | cut -d ' ' -f 1)" = '%{kver}'
    test "$(modinfo -F license "$module")" = GPL
    if llvm-nm "$module" | grep -wq init_module; then
        exit 2
    fi
done

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license COPYING LICENSES/preferred/GPL-2.0
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-display-cal/

%changelog
* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-1
- Import original GS101 DSIM CAL and secure-call source.
- Keep display hardware setup disabled until dependencies pass.
