# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global kver 7.3.0-pixel6a.51.fc45.aarch64
Name:           pixel6a-battery-kernel51
Version:        7.3
Release:        2%{?dist}
Summary:        Guarded stock battery gauge initialization for Pixel 6a kernel 51
License:        GPL-2.0-only
URL:            https://android.googlesource.com/kernel/google-modules/bms
Patch0:         0001-battery-import-pinned-google-m5-source.patch
Patch1:         0002-battery-add-guarded-stock-model-initialization.patch
Patch2:         0003-battery-allow-protected-init-without-usb.patch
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
Initialize the MAX77759 M5 gauge from the exact Bluejay stock model.
Read battery identity and CRC-checked learned state from EEPROM.
Keep EEPROM read-only. Require valid battery measurements and charge inhibit before writes.
Verify model contents, locks, capacity, voltage, and temperature before
clearing the reset flag. Default module loading performs a read-only check.
Use a tested guarded service for automatic startup.

%prep
%setup -q -c -T
%autopatch -p1
printf 'obj-m += pixel6a-gauge-init.o\n' > Kbuild

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-battery INSTALL_MOD_STRIP=1 DEPMOD=/usr/bin/true modules_install
find %{buildroot} -name modules.order -o -name modules.builtin | xargs -r rm -f
install -d %{buildroot}%{_prefix}/lib/modprobe.d
printf 'blacklist pixel6a_gauge_init\n' > %{buildroot}%{_prefix}/lib/modprobe.d/pixel6a-battery51.conf

%check
test "$(modinfo -F vermagic pixel6a-gauge-init.ko | cut -d ' ' -f1)" = '%{kver}'

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-battery/
%{_prefix}/lib/modprobe.d/pixel6a-battery51.conf

%changelog
* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-2
- Permit the stock initialization sequence on battery power.
- Keep all model, calibration, measurement, and charge inhibit checks.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-1
- Import pinned Google M5 registers and stock board models through Patch sources.
- Restore valid learned state without EEPROM writes.
- Require charge inhibit and verified model load before clearing reset.
