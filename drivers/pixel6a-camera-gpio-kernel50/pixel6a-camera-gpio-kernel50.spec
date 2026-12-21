# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global kver 7.3.0-pixel6a.50.fc45.aarch64
Name:           pixel6a-camera-gpio-kernel50
Version:        7.3
Release:        1%{?dist}
Summary:        Guarded S2MPG11 camera GPIO interface for Pixel 6a kernel 50
License:        GPL-2.0-only
URL:            https://github.com/Rocho-EL-Locho/linux-gs101
Patch0:         0001-gpio-import-pinned-s2mpg11-source.patch
Patch1:         0002-gpio-check-s2mpg11-platform-child.patch
Patch2:         0003-gpio-check-registration-without-output-changes.patch
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kmod

%description
The checked S2MPG11 MFD child interface. Default probe only reads input,
output, and direction. Explicit enable registers six GPIO lines and
checks unchanged output and direction. Do not control S2MPG10. This
package does not request GPIO lines or enable camera supplies. Automatic
module loading is blocked. Use a tested guarded service for startup.

%prep
%setup -q -c -T
%autopatch -p1
printf 'obj-m += gpio-s2mpg11.o\n' > Kbuild

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-camera-gpio INSTALL_MOD_STRIP=1 DEPMOD=/usr/bin/true modules_install
find %{buildroot} -name modules.order -o -name modules.builtin | xargs -r rm -f
install -d %{buildroot}%{_prefix}/lib/modprobe.d
printf 'blacklist gpio_s2mpg11\n' > %{buildroot}%{_prefix}/lib/modprobe.d/pixel6a-camera-gpio50.conf

%check
test "$(modinfo -F vermagic gpio-s2mpg11.ko | cut -d ' ' -f1)" = '%{kver}'

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-camera-gpio/
%{_prefix}/lib/modprobe.d/pixel6a-camera-gpio50.conf

%changelog
* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-1
- Import the pinned S2MPG11 GPIO source through a documented Patch.
- Add the checked register base and unchanged-state registration guard.
- Keep automatic loading and camera power off.
