# SPDX-License-Identifier: MIT
%global debug_package %{nil}
%global commit 140f3e62f3cd01af373175ec2052de57b8257494
%global test_prefix %{_libexecdir}/pixel6a/modem-tools
Name:           pixel6a-modem-tools
Version:        1.25.95
Release:        3%{?dist}
Summary:        Manual Samsung SIT modem control tools
License:        GPL-2.0-or-later AND LGPL-2.1-or-later
URL:            https://github.com/akita-hwe/ModemManager
Source0:        https://github.com/akita-hwe/ModemManager/archive/%{commit}.tar.gz
Source1:        test-sit-metadata.py
Source2:        test-auth-resume.py
Patch0:         0001-sit-trace-receive-metadata.patch
Patch1:         0002-manager-renew-authorization-after-sleep.patch
BuildRequires:  gcc
BuildRequires:  meson
BuildRequires:  ninja-build
BuildRequires:  gettext
BuildRequires:  libxslt
BuildRequires:  dbus-daemon
BuildRequires:  python3
BuildRequires:  pkgconfig(glib-2.0)
BuildRequires:  pkgconfig(gio-unix-2.0)
BuildRequires:  pkgconfig(gmodule-2.0)
BuildRequires:  pkgconfig(dbus-1)
BuildRequires:  pkgconfig(gudev-1.0)
BuildRequires:  pkgconfig(systemd)
BuildRequires:  pkgconfig(libsystemd)
BuildRequires:  pkgconfig(sqlite3)
BuildRequires:  pkgconfig(samsung-sit-ffi)
Requires:       libsamsung-sit >= 0.1.0-1

%description
Build the public Samsung SIT ModemManager port and mm-sit-tool for
manual modem tests. Keep all files in a separate test directory.
This package does not replace Fedora ModemManager or enable a service.
It contains no modem firmware or subscriber data.

%prep
%autosetup -p1 -n ModemManager-%{commit}

%build
%meson --auto-features=disabled --prefix=%{test_prefix} --libdir=lib64 --libexecdir=libexec \
    --bindir=bin --sbindir=sbin --includedir=include --datadir=share \
    --mandir=share/man --infodir=share/info --localedir=share/locale \
    --sysconfdir=%{test_prefix}/etc --localstatedir=%{_localstatedir}/lib/pixel6a-modem-tools \
    -Dplugin_samsung_sit=enabled -Dmbim=false -Dqmi=false -Dqrtr=false \
    -Dintrospection=false -Dvapi=false -Dman=false -Dgtk_doc=false \
    -Dpolkit=no -Dbash_completion=false -Dexamples=false \
    -Dudevdir=%{test_prefix}/lib/udev \
    -Ddbus_policy_dir=%{test_prefix}/share/dbus-1/system.d \
    -Dsystemdsystemunitdir=%{test_prefix}/lib/systemd/system \
    -Dc_link_args=-Wl,-rpath,%{test_prefix}/lib64
%meson_build

%install
%meson_install

%check
python3 %{SOURCE1}
python3 %{SOURCE2}
%meson_test

%files
%license COPYING COPYING.LIB
%{test_prefix}/

%changelog
* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.25.95-3
- Renew manager authorization after normal and quick sleep resume.
- Keep pending requests cancelled and test 600 resume cycles.

* Mon Dec 28 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.25.95-2
- Add an optional SIT receive metadata trace for sleep tests.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.25.95-1
- Build the public Samsung SIT tools for manual modem tests.
