# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global upstream_version 7.3
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}

Name:           pixel6a-bluetooth-input
Version:        7.3.0
Release:        1%{?dist}
Summary:        UHID input support for Pixel 6a Bluetooth devices
License:        GPL-2.0-only
URL:            https://www.kernel.org/
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{upstream_version}.tar.xz
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       bluez
Requires:       kmod
Provides:       pixel6a-bluetooth-input-uname-r = %{kver}

# Replace the previous package name during an RPM upgrade.
Provides:       pixel6a-bluetooth-input-kernel51 = %{version}-%{release}
Obsoletes:      pixel6a-bluetooth-input-kernel51 < %{version}-%{release}

%description
Unchanged Linux 7.3 UHID input support for BlueZ Bluetooth mice and
keyboards. Build for exact stable kernel ABI.
This package contains no firmware, identities, or calibration data.

%prep
%autosetup -n linux-%{upstream_version}
mkdir -p drivers/hid/pixel6a-input
cp drivers/hid/uhid.c drivers/hid/pixel6a-input/
printf '# SPDX-License-Identifier: GPL-2.0-only\nobj-m += uhid.o\n' > drivers/hid/pixel6a-input/Kbuild

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/drivers/hid/pixel6a-input" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/drivers/hid/pixel6a-input" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-bluetooth-input \
    INSTALL_MOD_STRIP=1 DEPMOD=/usr/bin/true modules_install
find %{buildroot} -name modules.order -o -name modules.builtin | xargs -r rm -f

%check
test "$(modinfo -F vermagic drivers/hid/pixel6a-input/uhid.ko | cut -d ' ' -f 1)" = '%{kver}'

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license COPYING
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-bluetooth-input/

%changelog
* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
