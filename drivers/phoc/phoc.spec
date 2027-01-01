%global gvdb_commit 4758f6fb7f889e074e13df3f914328f3eecb1fd3

Name:     phoc
Version:  0.57.0
Release:  3%{?dist}
Summary:  Display compositor designed for phones

License:  GPL-3.0-or-later
URL:      https://gitlab.gnome.org/World/Phosh/phoc
Source0:  https://gitlab.gnome.org/World/Phosh/phoc/-/archive/v%{version_no_tilde _}/%{name}-v%{version_no_tilde _}.tar.gz
Source1:  https://gitlab.gnome.org/GNOME/gvdb/-/archive/%{gvdb_commit}/gvdb-%{gvdb_commit}.tar.gz

# Keep the Fedora test corrections.
Patch0:   805.diff
Patch1:   0001-stop-shield-animation-before-render-object-release.patch
Patch2:   0002-test-output-removal-with-active-shield.patch
Source2:  README.md

BuildRequires:  gcc
BuildRequires:  meson
BuildRequires:  cmake
BuildRequires:  gettext
BuildRequires:  /usr/bin/rst2man

BuildRequires:  pkgconfig(gio-2.0) >= 2.80
BuildRequires:  pkgconfig(glib-2.0) >= 2.80
BuildRequires:  pkgconfig(gobject-2.0) >= 2.80
BuildRequires:  pkgconfig(glesv2)
BuildRequires:  pkgconfig(gnome-desktop-3.0) >= 3.26
BuildRequires:  pkgconfig(libinput) >= 1.27.0
BuildRequires:  pkgconfig(libudev)
BuildRequires:  pkgconfig(libdrm)
BuildRequires:  pkgconfig(pixman-1) >= 0.43.4
BuildRequires:  pkgconfig(wayland-client) >= 1.23.1
BuildRequires:  pkgconfig(wayland-server) >= 1.23.1
BuildRequires:  pkgconfig(wayland-protocols) >= 1.15
BuildRequires:  pkgconfig(wayland-server)
BuildRequires:  pkgconfig(xkbcommon) >= 1.8.0
BuildRequires:  pkgconfig(gmobile) >= 0.6.0
BuildRequires:  pkgconfig(wlroots-0.20) >= 0.20.2
BuildRequires:  pkgconfig(gsettings-desktop-schemas)
BuildRequires:  pkgconfig(json-glib-1.0)
BuildRequires:  /usr/bin/xvfb-run
# tests need dbus-daemon, mutter gschemas and Xwayland
BuildRequires:  dbus-daemon
BuildRequires:  mutter-common
BuildRequires:  xorg-x11-server-Xwayland

Requires:       gmobile >= 0.6.0

ExcludeArch:  %{ix86}
# This package has no demonstrable use-cases for server/mainframe hardware.
ExcludeArch:  s390x
ExcludeArch:  ppc64le

%description
Phoc provides the phone display compositor for Phosh. This package keeps
the Fedora build configuration. It fixes output shield cleanup when
wlroots removes an output. An active animation stops before its render
objects are released.

%prep
%autosetup -a1 -p1 -n %{name}-v%{version_no_tilde _}
mv gvdb-%{gvdb_commit} subprojects/gvdb
cp %{SOURCE2} README.pixel6a.md

%conf
%meson -Dembed-wlroots=disabled -Dman=true

%build
%meson_build

%install
%meson_install
%find_lang %{name}

%check
%{shrink:xvfb-run -s -noreset %meson_test}

%files -f %{name}.lang
%doc README.md README.pixel6a.md
%license LICENSES
%{_bindir}/phoc
%{_bindir}/phoc-outputs-states
%{_datadir}/phoc
%{_datadir}/glib-2.0/schemas/mobi.phosh.phoc.gschema.xml
%{_datadir}/applications/mobi.phosh.Phoc.desktop
%{_datadir}/icons/hicolor/symbolic/apps/mobi.phosh.Phoc.svg
%{_mandir}/man1/phoc.1.gz
%{_mandir}/man1/phoc-outputs-states.1.gz
%{_mandir}/man5/phoc.gsettings.5.gz
%{_mandir}/man5/phoc.ini.5.gz

%changelog
* Fri Jan 01 2027 Anatolii Vorona <vorona.tolik@gmail.com> - 0.57.0-3
- Stop the output shield animation before releasing its render objects.
- Test output removal while the shield animation is active.
