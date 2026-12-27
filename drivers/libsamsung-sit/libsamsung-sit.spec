# SPDX-License-Identifier: MIT
%global debug_package %{nil}
%global commit 7a9e22bac7500766e0b74aa0e18bba03fd4413e8
Name:           libsamsung-sit
Version:        0.1.0
Release:        3%{?dist}
Summary:        Samsung SIT and AIMS protocol library
License:        GPL-2.0-or-later AND MIT
URL:            https://github.com/akita-hwe/exynos-modem
Source0:        https://github.com/akita-hwe/exynos-modem/archive/%{commit}.tar.gz
Source1:        https://crates.io/api/v1/crates/binrw/0.15.1/download#/binrw-0.15.1.crate
Source2:        https://crates.io/api/v1/crates/binrw_derive/0.15.1/download#/binrw_derive-0.15.1.crate
Source3:        COPYING
Source5:        BINRW-LICENSE
Patch0:         0001-sit-accept-s5123-card-block.patch
Patch1:         0002-uicc-accept-flat-sim-file-metadata.patch
Source4:        https://crates.io/api/v1/crates/array-init/2.1.0/download#/array-init-2.1.0.crate
BuildRequires:  cargo-rpm-macros
BuildRequires:  rust
BuildRequires:  cargo
BuildRequires:  gcc
BuildRequires:  python3
BuildRequires:  (crate(cbindgen/default) >= 0.29 with crate(cbindgen/default) < 0.30)
BuildRequires:  (crate(bytemuck/default) >= 1 with crate(bytemuck/default) < 2)
BuildRequires:  (crate(either/default) >= 1 with crate(either/default) < 2)
BuildRequires:  (crate(owo-colors/default) >= 4 with crate(owo-colors/default) < 5)
BuildRequires:  (crate(proc-macro2/span-locations) >= 1.0.53 with crate(proc-macro2/span-locations) < 2)
BuildRequires:  (crate(quote/default) >= 1 with crate(quote/default) < 2)
BuildRequires:  (crate(syn/default) >= 2 with crate(syn/default) < 3)
BuildRequires:  (crate(syn/extra-traits) >= 2 with crate(syn/extra-traits) < 3)
BuildRequires:  (crate(syn/fold) >= 2 with crate(syn/fold) < 3)
BuildRequires:  (crate(syn/full) >= 2 with crate(syn/full) < 3)
BuildRequires:  (crate(syn/visit) >= 2 with crate(syn/visit) < 3)
Provides:       bundled(crate(array-init)) = 2.1.0
Provides:       bundled(crate(binrw)) = 0.15.1
Provides:       bundled(crate(binrw_derive)) = 0.15.1

%description
A C interface for the public Samsung SIT and AIMS protocol codecs.
The package has no hardware startup service and no private modem inputs.
Three missing Rust source crates are included from crates.io.
All other Rust dependencies come from Fedora source packages.

%package devel
Summary:        Samsung SIT C headers and package metadata
Requires:       %{name}%{?_isa} = %{version}-%{release}

%description devel
C headers and pkg-config metadata for Samsung SIT consumers.

%prep
%autosetup -p1 -n exynos-modem-%{commit}
tar -xf %{SOURCE1}
tar -xf %{SOURCE2}
tar -xf %{SOURCE4}
cp %{SOURCE3} COPYING
cp %{SOURCE5} BINRW-LICENSE
python3 - <<'PYTHON'
from pathlib import Path
import re
Path('Cargo.toml').write_text('''[workspace]
resolver = "2"
members = ["crates/samsung-sit", "crates/samsung-aims", "crates/samsung-sit-ffi"]
exclude = ["binrw-0.15.1", "binrw_derive-0.15.1", "array-init-2.1.0"]
[patch.crates-io]
array-init = { path = "array-init-2.1.0" }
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
%cargo_build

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
%cargo_test

%files
%license COPYING BINRW-LICENSE array-init-2.1.0/LICENSE-MIT
%{_libdir}/libsamsung_sit_ffi.so.0

%files devel
%{_libdir}/libsamsung_sit_ffi.so
%{_includedir}/samsung_sit_ffi.h
%{_libdir}/pkgconfig/samsung-sit-ffi.pc

%changelog
* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 0.1.0-3
- Read standard flat SIM file metadata from S5123.
- Check transparent files, record files, and invalid sizes.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 0.1.0-2
- Accept the S5123 SIM card block without final padding.
- Test both padding formats and incomplete card fields.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 0.1.0-1
- Build the public SIT and AIMS C interface for modem tests.
