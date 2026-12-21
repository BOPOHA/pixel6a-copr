# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global kver 7.3.0-pixel6a.37.fc45.aarch64

Name:           pixel6a-nfc-kernel37
Version:        7.3
Release:        1%{?dist}
Summary:        NFC mode setup for Pixel 6a kernel 37
License:        GPL-2.0-only
URL:            https://www.kernel.org/
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{version}.tar.xz
Patch0:         0001-nfc-bluejay-mode-and-idle.patch
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kmod
Provides:       pixel6a-nfc-uname-r = %{kver}

%description
Direct NCI transport with documented ST NFC mode setup and idle handling.
Build for exact kernel 37. Keep kernel 33 recovery installed. NFC tests
use manual bus activation and timed recovery. This package contains no
firmware, card identifiers, or calibration data.

%prep
%autosetup -p1 -n linux-%{version}

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/drivers/soc/google/nfc" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/drivers/soc/google/nfc" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-nfc \
    INSTALL_MOD_STRIP=1 DEPMOD=/usr/bin/true modules_install
find %{buildroot} -name modules.order -o -name modules.builtin | xargs -r rm -f

%check
test "$(modinfo -F vermagic drivers/soc/google/nfc/pixel6a_st21nfc.ko | cut -d ' ' -f 1)" = '%{kver}'

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license COPYING
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-nfc/

%changelog
* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-1
- Add documented NFC mode setup and correct ST idle handling.
- Keep installed kernel 33 recovery and use RAM driver tests.
