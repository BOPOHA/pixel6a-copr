# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global upstream_version 7.3
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}

Name:           pixel6a-aoc
Version:        7.3.0
Release:        4%{?dist}
Summary:        Authenticated AOC and ALSA transport for Pixel 6a
License:        GPL-2.0-only
URL:            https://android.googlesource.com/kernel/google-modules/aoc/
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{upstream_version}.tar.xz
Patch72:        0072-aoc-import-google-transport.patch
Patch73:        0073-aoc-import-pixel6-linux73-port.patch
Patch74:        0074-aoc-require-authenticated-bluejay-ram-tests.patch
Patch109:       0109-aoc-mask-early-suspend-wake-channels.patch
Patch110:       0110-aoc-add-native-call-volume-controls.patch
Patch111:       0111-aoc-check-timed-read-result.patch
Source1:        aoc-read-timeout-test.c
Source2:        test-aoc-read.py
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  pixel6a-gsa-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
BuildRequires:  glibc-devel
BuildRequires:  python3
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       pixel6a-gsa-uname-r = %{kver}
Requires:       kmod
Provides:       pixel6a-aoc-uname-r = %{kver}

# Replace the previous package name during an RPM upgrade.
Provides:       pixel6a-aoc-kernel51 = %{version}-%{release}
Obsoletes:      pixel6a-aoc-kernel51 < %{version}-%{release}

%description
Google AOC firmware transport, service drivers, and the Bluejay ALSA card.
Require authenticated GSA loading. Keep firmware restart disabled until
the ACPM reset protocol is implemented. Firmware and factory calibration
are private stock inputs. Use verified Device Tree nodes and timed tests.

%prep
%autosetup -n linux-%{upstream_version} -p1

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/drivers/soc/google/aoc" CONFIG_WC_MBOX=m CONFIG_AOC_DRIVER=m GSA_HEADERS=/usr/src/pixel6a-gsa/%{kver} KBUILD_EXTRA_SYMBOLS=/usr/src/pixel6a-gsa/%{kver}/Module.symvers modules
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/drivers/soc/google/aoc-alsa" CONFIG_AOC_ALSA=m KBUILD_EXTRA_SYMBOLS="$PWD/drivers/soc/google/aoc/Module.symvers" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/drivers/soc/google/aoc" CONFIG_WC_MBOX=m CONFIG_AOC_DRIVER=m GSA_HEADERS=/usr/src/pixel6a-gsa/%{kver} KBUILD_EXTRA_SYMBOLS=/usr/src/pixel6a-gsa/%{kver}/Module.symvers \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} INSTALL_MOD_DIR=updates/pixel6a-aoc \
    INSTALL_MOD_STRIP=1 DEPMOD=/usr/bin/true modules_install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/drivers/soc/google/aoc-alsa" CONFIG_AOC_ALSA=m KBUILD_EXTRA_SYMBOLS="$PWD/drivers/soc/google/aoc/Module.symvers" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} INSTALL_MOD_DIR=updates/pixel6a-aoc \
    INSTALL_MOD_STRIP=1 DEPMOD=/usr/bin/true modules_install
find %{buildroot} -name modules.order -o -name modules.builtin | xargs -r rm -f

%check
python3 %{SOURCE2} %{SOURCE1}
for module in drivers/soc/google/aoc/*.ko; do
    test "$(modinfo -F vermagic "$module" | cut -d ' ' -f 1)" = '%{kver}'
done
for module in drivers/soc/google/aoc-alsa/*.ko; do
    test "$(modinfo -F vermagic "$module" | cut -d ' ' -f 1)" = '%{kver}'
done

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license COPYING
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-aoc/

%changelog
* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-4
- Reject failed timed reads and preserve read cleanup.
- Test the actual wrapper on success and error paths.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-3
- Use native telephony receive gain and preserve it through mute changes.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-2
- Add call receive volume controls for the direct telephony mixer.

* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
