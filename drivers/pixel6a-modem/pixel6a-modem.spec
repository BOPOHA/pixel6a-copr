# SPDX-License-Identifier: MIT
%global debug_package %{nil}
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}
Name:           pixel6a-modem
Version:        7.3.0
Release:        2%{?dist}
Summary:        Manual Pixel 6a modem preparation tests
License:        GPL-2.0-only AND MIT
URL:            https://github.com/BOPOHA/pixel6a-copr
Source0:        pixel6a_modem.c
Source1:        sit-frame.h
Source2:        sit-frame-test.c
Source3:        Kbuild
Source4:        README.md
Source5:        GPL-2.0-only.txt
Source6:        MIT-LICENSE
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
Read-only SPI9 clock, PCIe channel 0, HSI1, and reserved-memory checks.
Includes a checked single-frame SIT codec. Modem power, firmware, DMA, and automatic startup stay unchanged.

%prep
%setup -q -c -T
cp %{SOURCE0} %{SOURCE1} %{SOURCE2} %{SOURCE3} %{SOURCE4} %{SOURCE5} %{SOURCE6} .

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 W=1 M="$PWD" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-modem INSTALL_MOD_STRIP=1 \
    DEPMOD=/usr/bin/true modules_install
find %{buildroot} \( -name modules.order -o -name modules.builtin \) -delete
install -d %{buildroot}%{_prefix}/lib/modprobe.d
printf 'blacklist pixel6a_modem\n' > %{buildroot}%{_prefix}/lib/modprobe.d/pixel6a-modem.conf

%check
for module in pixel6a_modem; do
    test "$(modinfo -F vermagic "$module.ko" | cut -d ' ' -f1)" = '%{kver}'
    test -z "$(modinfo -F alias "$module.ko")"
done
clang -std=c11 -O2 -UNDEBUG -Wall -Wextra -Werror sit-frame-test.c -o sit-frame-test
./sit-frame-test

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license GPL-2.0-only.txt MIT-LICENSE
%doc README.md
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-modem/
%{_prefix}/lib/modprobe.d/pixel6a-modem.conf

%changelog
* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-2
- Check native SPI9 clocks and the modem PCIe address.
- Check HSI1 and the four stock reserved-memory regions.
- Keep hardware state and automatic startup unchanged.

* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
