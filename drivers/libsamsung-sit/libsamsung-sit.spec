# SPDX-License-Identifier: MIT
%global debug_package %{nil}
%global commit 7a9e22bac7500766e0b74aa0e18bba03fd4413e8
Name:           libsamsung-sit
Version:        0.1.0
Release:        1%{?dist}
Summary:        Samsung SIT and AIMS protocol library
License:        GPL-2.0-or-later AND MIT
URL:            https://github.com/akita-hwe/exynos-modem
Source0:        https://github.com/akita-hwe/exynos-modem/archive/%{commit}.tar.gz
Source1:        https://crates.io/api/v1/crates/binrw/0.15.1/download#/binrw-0.15.1.crate
Source2:        https://crates.io/api/v1/crates/binrw_derive/0.15.1/download#/binrw_derive-0.15.1.crate
Source3:        COPYING
BuildRequires:  cargo-rpm-macros
BuildRequires:  rust
BuildRequires:  cargo
BuildRequires:  gcc
BuildRequires:  python3
BuildRequires:  crate(cbindgen/default) >= 0.29
BuildRequires:  crate(array-init/default) >= 2
BuildRequires:  crate(bytemuck/default) >= 1
BuildRequires:  crate(either/default) >= 1
BuildRequires:  crate(owo-colors/default) >= 4
BuildRequires:  crate(proc-macro2/span-locations) >= 1.0.53
BuildRequires:  crate(quote/default) >= 1
BuildRequires:  crate(syn/default) >= 2
BuildRequires:  crate(syn/extra-traits) >= 2
BuildRequires:  crate(syn/fold) >= 2
BuildRequires:  crate(syn/full) >= 2
BuildRequires:  crate(syn/visit) >= 2
Provides:       bundled(crate(binrw)) = 0.15.1
Provides:       bundled(crate(binrw_derive)) = 0.15.1

%description
A C interface for the public Samsung SIT and AIMS protocol codecs.
The package has no hardware startup service and no private modem inputs.
Two missing Rust source crates are included from crates.io.
All other Rust dependencies come from Fedora source packages.

%package devel
Summary:        Samsung SIT C headers and package metadata
Requires:       %{name}%{?_isa} = %{version}-%{release}

%description devel
C headers and pkg-config metadata for Samsung SIT consumers.

%prep
%autosetup -n exynos-modem-%{commit}
tar -xf %{SOURCE1}
tar -xf %{SOURCE2}
cp %{SOURCE3} COPYING
python3 - <<'PYTHON'
from pathlib import Path
import re
Path('Cargo.toml').write_text('''[workspace]
resolver = "2"
members = ["crates/samsung-sit", "crates/samsung-aims", "crates/samsung-sit-ffi"]
exclude = ["binrw-0.15.1", "binrw_derive-0.15.1"]
[patch.crates-io]
binrw = { path = "binrw-0.15.1" }
binrw_derive = { path = "binrw_derive-0.15.1" }
''')
for name in ('binrw-0.15.1', 'binrw_derive-0.15.1'):
    file = Path(name) / 'Cargo.toml'
    text = re.sub(r'(?ms)^\[dev-dependencies\.[^\]]+\]\n.*?(?=^\[|\Z)', '', file.read_text())
    file.write_text(text)
PYTHON
%cargo_prep

%build
%cargo_build -p samsung-sit-ffi

%install
install -D -m 0755 target/rpm/libsamsung_sit_ffi.so \
    %{buildroot}%{_libdir}/libsamsung_sit_ffi.so.0
ln -s libsamsung_sit_ffi.so.0 %{buildroot}%{_libdir}/libsamsung_sit_ffi.so
install -D -m 0644 crates/samsung-sit-ffi/include/samsung_sit_ffi.h \
    %{buildroot}%{_includedir}/samsung_sit_ffi.h
install -d %{buildroot}%{_libdir}/pkgconfig
sed -e 's|@prefix@|%{_prefix}|g' -e 's|@version@|%{version}|g' \
    -e 's|libdir=${exec_prefix}/lib|libdir=%{_libdir}|' \
    crates/samsung-sit-ffi/samsung-sit-ffi.pc.in \
    > %{buildroot}%{_libdir}/pkgconfig/samsung-sit-ffi.pc

%check
%cargo_test -p samsung-sit -p samsung-aims -p samsung-sit-ffi

%files
%license COPYING binrw-0.15.1/LICENSE binrw_derive-0.15.1/LICENSE
%{_libdir}/libsamsung_sit_ffi.so.0

%files devel
%{_libdir}/libsamsung_sit_ffi.so
%{_includedir}/samsung_sit_ffi.h
%{_libdir}/pkgconfig/samsung-sit-ffi.pc

%changelog
* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 0.1.0-1
- Build the public SIT and AIMS C interface for modem tests.
