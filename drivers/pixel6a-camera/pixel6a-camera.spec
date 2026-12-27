# SPDX-License-Identifier: MIT
%global debug_package %{nil}
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}
Name:           pixel6a-camera
Version:        7.3.0
Release:        3%{?dist}
Summary:        Manual camera clock and PMIC tests for Pixel 6a
License:        GPL-2.0-only AND MIT
URL:            https://github.com/BOPOHA/pixel6a-copr
Source0:        pixel6a_camera_clock.c
Source1:        pixel6a_camera_pmic.c
Source2:        Kbuild
Source3:        README.md
Source4:        GPL-2.0-only.txt
Source5:        MIT-LICENSE
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  kernel-pixel6a-devel >= 7.3.0-5
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kernel-pixel6a >= 7.3.0-5
Requires:       pixel6a-camera-gpio = 7.3.0-1%{?dist}
Requires:       kmod

%description
Manual Bluejay camera preparation modules. The clock module reads four
camera clocks and their parents. The PMIC module uses the stock GPIO
sequence, reads PMIC registers, and switches PMIC power off before it
returns. It does not write sensor, LDO, or OTP registers. Neither module
starts automatically. Camera capture is not provided.

%prep
%setup -q -c -T
cp %{SOURCE0} %{SOURCE1} %{SOURCE2} %{SOURCE3} %{SOURCE4} %{SOURCE5} .

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 W=1 M="$PWD" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-camera INSTALL_MOD_STRIP=1 \
    DEPMOD=/usr/bin/true modules_install
find %{buildroot} \( -name modules.order -o -name modules.builtin \) -delete
install -d %{buildroot}%{_prefix}/lib/modprobe.d
printf 'blacklist pixel6a_camera_clock\nblacklist pixel6a_camera_pmic\n' \
    > %{buildroot}%{_prefix}/lib/modprobe.d/pixel6a-camera.conf

%check
for module in pixel6a_camera_clock pixel6a_camera_pmic; do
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
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-camera/
%{_prefix}/lib/modprobe.d/pixel6a-camera.conf

%changelog
* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-3
- Include CIS_CLK3 and the rear IMX363 26 MHz requirement.
- Keep the audit read-only and sensor power off.
* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-2
- Report exact camera clock choices from the existing parent rates.
- Keep shared PLLs, clock parents, and rates unchanged.
- Build against the tested kernel release 5.
* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
