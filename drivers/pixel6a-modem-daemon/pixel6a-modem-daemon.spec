# SPDX-License-Identifier: MIT
%global debug_package %{nil}
%global commit 7a9e22bac7500766e0b74aa0e18bba03fd4413e8
Name:           pixel6a-modem-daemon
Version:        0.1.0
Release:        3%{?dist}
Summary:        Manual Exynos modem RFS and GEMS channel service
License:        GPL-2.0-or-later
URL:            https://github.com/akita-hwe/exynos-modem
Source0:        https://github.com/akita-hwe/exynos-modem/archive/%{commit}.tar.gz
Source1:        COPYING
Patch0:         0001-rfs-reject-parent-paths.patch
Patch1:         0002-gems-receive-metadata.patch
Patch2:         0003-gems-ack-temperature-requests.patch
BuildRequires:  cargo-rpm-macros
BuildRequires:  rust
BuildRequires:  cargo
BuildRequires:  gcc
BuildRequires:  python3
BuildRequires:  (crate(prost/default) >= 0.14 with crate(prost/default) < 0.15)
BuildRequires:  (crate(prost-build/default) >= 0.14 with crate(prost-build/default) < 0.15)
BuildRequires:  (crate(protox/default) >= 0.9 with crate(protox/default) < 0.10)
BuildRequires:  (crate(lexopt/default) >= 0.3 with crate(lexopt/default) < 0.4)
BuildRequires:  (crate(libc/default) >= 0.2 with crate(libc/default) < 0.3)

%description
Serve the public Exynos RFS, GEMS, radio extension, and GIPC protocols.
Use the S5123 boot client from pixel6a-modem for Bluejay.
Run this daemon with --boot-dev none during manual tests.
Factory inputs remain read-only. CP writes use a separate state directory.
The package has no firmware, calibration, or automatic startup service.

%prep
%autosetup -n exynos-modem-%{commit} -p1
cp %{SOURCE1} COPYING
python3 - <<'PYTHON'
from pathlib import Path
Path('Cargo.toml').write_text('[workspace]\nresolver = "2"\nmembers = ["crates/exynos-modem"]\n')
PYTHON
%cargo_prep

%build
%cargo_build

%install
install -D -m 0755 target/rpm/exynos-modem %{buildroot}%{_libexecdir}/pixel6a/exynos-modem

%check
%cargo_test

%files
%license COPYING
%{_libexecdir}/pixel6a/exynos-modem

%changelog
* Mon Dec 28 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 0.1.0-3
- Reply to GEMS temperature requests with the defined empty response.
- Keep the request token and reject response loops and invalid requests.
- Use the current Rust atomic update method in the trace helper.

* Mon Dec 28 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 0.1.0-2
- Add an optional GEMS receive header trace with a fixed record limit.
- Check trace limits, payload exclusion, and the boot clock.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 0.1.0-1
- Build the public modem file and GEMS protocols for manual tests.
