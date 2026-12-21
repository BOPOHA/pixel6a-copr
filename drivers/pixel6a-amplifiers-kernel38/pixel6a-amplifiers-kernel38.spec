# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global kver 7.3.0-pixel6a.38.fc45.aarch64

Name:           pixel6a-amplifiers-kernel38
Version:        7.3
Release:        1%{?dist}
Summary:        Protected CS35L41 speaker drivers for Pixel 6a
License:        GPL-2.0-only
URL:            https://android.googlesource.com/kernel/google-modules/amplifiers/
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{version}.tar.xz
Patch76:        0076-amplifiers-import-google-cs35l41.patch
Patch77:        0077-amplifiers-adapt-linux73-build.patch
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
BuildRequires:  glibc-devel
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kmod
Provides:       pixel6a-amplifiers-uname-r = %{kver}

%description
Pinned Google CS35L41 SPI amplifiers and DSP firmware controls.
Keep protection firmware and verified factory calibration before speaker
output. The package contains no firmware or calibration data. Use verified
Bluejay Device Tree nodes and the lowest nonzero volume for night tests.

%prep
%autosetup -n linux-%{version} -p1

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/drivers/soc/google/amplifiers"  modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/drivers/soc/google/amplifiers"  \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} INSTALL_MOD_DIR=updates/pixel6a-amplifiers \
    INSTALL_MOD_STRIP=1 DEPMOD=/usr/bin/true modules_install
find %{buildroot} -name modules.order -o -name modules.builtin | xargs -r rm -f

%check
for module in drivers/soc/google/amplifiers/*.ko; do
    test "$(modinfo -F vermagic "$module" | cut -d ' ' -f 1)" = '%{kver}'
done

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license COPYING
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-amplifiers/

%changelog
* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-1
- Build unchanged driver source for exact RAM kernel 38.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-1
- Build the tested audio source for exact kernel 37.
- Keep the exact kernel 33 packages installed for RAM recovery.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-1
- Import pinned Google source through documented RPM patches.
- Adapt exact kernel 37 builds and keep protected firmware paths.
