# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global kver 7.3.0-pixel6a.51.fc45.aarch64

Name:           pixel6a-nfc-kernel51
Version:        7.3
Release:        3%{?dist}
Summary:        NFC mode setup for Pixel 6a kernel 51
License:        GPL-2.0-only AND MIT
URL:            https://www.kernel.org/
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{version}.tar.xz
Source1:        nfc-setup51.sh
Source2:        pixel6a-nfc-setup51.service
Source3:        90-pixel6a-nfc51.preset
Source4:        MIT-LICENSE
Patch0:         0001-nfc-bluejay-mode-and-idle.patch
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
BuildRequires:  systemd-rpm-macros
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kmod
Requires:       systemd
Requires:       openssh-server
Provides:       pixel6a-nfc-uname-r = %{kver}

%description
Direct NCI transport with documented ST NFC mode setup and idle handling.
Build for exact kernel 51. Keep kernel 33 recovery installed. NFC tests
use guarded automatic bus activation and timed recovery. This package contains no
firmware, card identifiers, or calibration data.

%prep
%autosetup -p1 -n linux-%{version}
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
install -D -m 0755 %{SOURCE1} %{buildroot}%{_libexecdir}/pixel6a/nfc-setup51.sh
install -D -m 0644 %{SOURCE2} %{buildroot}%{_unitdir}/pixel6a-nfc-setup51.service
install -D -m 0644 %{SOURCE3} %{buildroot}%{_prefix}/lib/systemd/system-preset/90-pixel6a-nfc51.preset
find %{buildroot} -name modules.order -o -name modules.builtin | xargs -r rm -f

%check
test "$(modinfo -F vermagic drivers/soc/google/nfc/pixel6a_st21nfc.ko | cut -d ' ' -f 1)" = '%{kver}'

%post
/usr/sbin/depmod -a %{kver} || :
%systemd_post pixel6a-nfc-setup51.service

%preun
%systemd_preun pixel6a-nfc-setup51.service

%postun
/usr/sbin/depmod -a %{kver} || :
%systemd_postun_with_restart pixel6a-nfc-setup51.service

%files
%license COPYING MIT-LICENSE
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-nfc/
%{_libexecdir}/pixel6a/nfc-setup51.sh
%{_unitdir}/pixel6a-nfc-setup51.service
%{_prefix}/lib/systemd/system-preset/90-pixel6a-nfc51.preset

%changelog
* Tue Dec 22 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-3
- Check the installed kernel 51 package during automatic NFC startup.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-2
- Build unchanged driver source for exact RAM kernel 51.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-2
- Add guarded automatic NFC setup and persistent service files.
- Keep kernel 33 recovery and muted audio.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-1
- Add documented NFC mode setup and correct ST idle handling.
- Keep installed kernel 33 recovery and use RAM driver tests.
