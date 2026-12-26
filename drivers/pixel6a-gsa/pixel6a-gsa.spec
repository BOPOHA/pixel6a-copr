# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global upstream_version 7.3
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}
%global driver_dir drivers/soc/google/gsa
%global trusty_dir /usr/src/pixel6a-trusty/%{kver}

Name:           pixel6a-gsa
Version:        7.3.0
Release:        1%{?dist}
Summary:        Authenticated Google GSA transport for Pixel 6a
License:        GPL-2.0-only
URL:            https://android.googlesource.com/kernel/google-modules/gsa/
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{upstream_version}.tar.xz
Patch70:        0070-gsa-import-google-transport.patch
Patch71:        0071-gsa-adapt-external-build-to-linux73.patch
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  pixel6a-trusty-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
BuildRequires:  glibc-devel
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       pixel6a-trusty-uname-r = %{kver}
Requires:       kmod
Provides:       pixel6a-gsa-uname-r = %{kver}

# Replace the previous package name during an RPM upgrade.
Provides:       pixel6a-gsa-kernel51 = %{version}-%{release}
Obsoletes:      pixel6a-gsa-kernel51 < %{version}-%{release}

%description
Google GSA mailbox authentication and Trusty HWMGR control for AOC.
Build with exact stable kernel ABI and Trusty headers and symbols. Keep image
signature authentication enabled. Firmware is a private stock input.
The module needs a verified Bluejay Device Tree node and timed recovery.

%package devel
Summary:        Exact GSA headers and symbols for AOC builds
Requires:       %{name} = %{version}-%{release}
Provides:       pixel6a-gsa-devel-uname-r = %{kver}

Provides:       pixel6a-gsa-kernel51-devel = %{version}-%{release}
Obsoletes:      pixel6a-gsa-kernel51-devel < %{version}-%{release}

%description devel
GSA headers and module symbols for the exact stable kernel ABI AOC build.

%prep
%autosetup -n linux-%{upstream_version} -p1

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/%{driver_dir}" CONFIG_GSA=m TRUSTY_HEADERS=%{trusty_dir} \
    KBUILD_EXTRA_SYMBOLS=%{trusty_dir}/Module.symvers modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/%{driver_dir}" CONFIG_GSA=m TRUSTY_HEADERS=%{trusty_dir} \
    KBUILD_EXTRA_SYMBOLS=%{trusty_dir}/Module.symvers \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} INSTALL_MOD_DIR=updates/pixel6a-gsa \
    INSTALL_MOD_STRIP=1 DEPMOD=/usr/bin/true modules_install
install -D -m 0644 %{driver_dir}/Module.symvers \
    %{buildroot}/usr/src/pixel6a-gsa/%{kver}/Module.symvers
install -d %{buildroot}/usr/src/pixel6a-gsa/%{kver}/include/linux \
    %{buildroot}/usr/src/pixel6a-gsa/%{kver}/include/uapi/linux
cp -a include/linux/gsa %{buildroot}/usr/src/pixel6a-gsa/%{kver}/include/linux/
cp -a include/uapi/linux/gsa.h %{buildroot}/usr/src/pixel6a-gsa/%{kver}/include/uapi/linux/
find %{buildroot} -name modules.order -o -name modules.builtin | xargs -r rm -f

%check
test "$(modinfo -F vermagic %{driver_dir}/gsa.ko | cut -d ' ' -f 1)" = '%{kver}'
modinfo -F depends %{driver_dir}/gsa.ko | grep -q trusty-ipc

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license COPYING
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-gsa/

%files devel
/usr/src/pixel6a-gsa/%{kver}/

%changelog
* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
