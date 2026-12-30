# SPDX-License-Identifier: MIT
%global debug_package %{nil}
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}
Name:           pixel6a-rtc
Version:        7.3.0
Release:        4%{?dist}
Summary:        S2MPG10 RTC time and checked alarms for Pixel 6a
License:        GPL-2.0-only AND MIT
URL:            https://github.com/BOPOHA/pixel6a-copr
Source0:        pixel6a_rtc.c
Source1:        Kbuild
Source2:        README.md
Source3:        GPL-2.0-only.txt
Source4:        MIT-LICENSE
Source5:        test-rtc.py
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  kernel-pixel6a-devel >= 7.3.0-18
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
BuildRequires:  python3
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kernel-pixel6a >= 7.3.0-18
Requires:       kmod

%description
Manual S2MPG10 RTC snapshots and checked calendar writes. Separate
options enable alarm writes, the native PMIC alarm interrupt, and system
wake capability. Reset and oscillator controls stay unchanged. Runtime
owns automatic startup.

%prep
%setup -q -c -T
cp %{SOURCE0} %{SOURCE1} %{SOURCE2} %{SOURCE3} %{SOURCE4} %{SOURCE5} .

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 W=1 M="$PWD" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-rtc INSTALL_MOD_STRIP=1 \
    DEPMOD=/usr/bin/true modules_install
find %{buildroot} \( -name modules.order -o -name modules.builtin \) -delete
install -d %{buildroot}%{_prefix}/lib/modprobe.d
printf 'blacklist pixel6a_rtc\n' > %{buildroot}%{_prefix}/lib/modprobe.d/pixel6a-rtc.conf

%check
python3 test-rtc.py
for module in pixel6a_rtc; do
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
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-rtc/
%{_prefix}/lib/modprobe.d/pixel6a-rtc.conf

%changelog
* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-4
- Use the native MFD child and alarm IRQ.
- Check alarm dates, update completion, and hardware readback.
- Save and restore the original alarm for manual tests.
- Add separate alarm and wake options. Test alarm I/O failures.

* Tue Dec 29 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-3
- Add optional checked RTC calendar writes with the stock update sequence.
- Serialize class reads and writes and retain the default read-only mode.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-2
- Register a manual read-only RTC class after valid advancing samples.
- Require RTC class support from kernel release 5.
- Keep time writes, alarms, and automatic startup disabled.
* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
