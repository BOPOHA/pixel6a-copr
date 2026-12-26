# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global upstream_version 7.3
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}

Name:           pixel6a-nfc
Version:        7.3.0
Release:        1%{?dist}
Summary:        NFC mode setup for Pixel 6a stable kernel
License:        GPL-2.0-only AND MIT
URL:            https://www.kernel.org/
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{upstream_version}.tar.xz
Source4:        MIT-LICENSE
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

# Replace the previous package name during an RPM upgrade.
Provides:       pixel6a-nfc-kernel51 = %{version}-%{release}
Obsoletes:      pixel6a-nfc-kernel51 < %{version}-%{release}

%description
Direct NCI transport with documented ST NFC mode setup and idle handling.
Build for exact stable kernel ABI. The runtime package supplies NFC startup. This package contains no
firmware, card identifiers, or calibration data.

%prep
%autosetup -p1 -n linux-%{upstream_version}
cp %{SOURCE4} MIT-LICENSE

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
%license COPYING MIT-LICENSE
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-nfc/

%changelog
* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
