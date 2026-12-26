# SPDX-License-Identifier: MIT
%global debug_package %{nil}
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}
Name:           pixel6a-vibration
Version:        7.3.0
Release:        2%{?dist}
Summary:        Manual Pixel 6a vibration preparation tests
License:        GPL-2.0-only AND MIT
URL:            https://github.com/BOPOHA/pixel6a-copr
Source0:        pixel6a_vibration.c
Source1:        Kbuild
Source2:        README.md
Source3:        GPL-2.0-only.txt
Source4:        MIT-LICENSE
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
Manual CS40L26A identification. A separate option enables a reset pulse.
Amplifier output, firmware loading, and automatic startup stay disabled.

%prep
%setup -q -c -T
cp %{SOURCE0} %{SOURCE1} %{SOURCE2} %{SOURCE3} %{SOURCE4} .

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 W=1 M="$PWD" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-vibration INSTALL_MOD_STRIP=1 \
    DEPMOD=/usr/bin/true modules_install
find %{buildroot} \( -name modules.order -o -name modules.builtin \) -delete
install -d %{buildroot}%{_prefix}/lib/modprobe.d
printf 'blacklist pixel6a_vibration\n' > %{buildroot}%{_prefix}/lib/modprobe.d/pixel6a-vibration.conf

%check
for module in pixel6a_vibration; do
    test "$(modinfo -F vermagic "$module.ko" | cut -d ' ' -f1)" = '%{kver}'
    test -z "$(modinfo -F alias "$module.ko")"
done

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license GPL-2.0-only.txt MIT-LICENSE
%doc README.md
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-vibration/
%{_prefix}/lib/modprobe.d/pixel6a-vibration.conf

%changelog
* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-2
- Get the I2C adapter after the device scan releases its lock.

* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
