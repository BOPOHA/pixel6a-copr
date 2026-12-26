# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global toolchain clang
%global pixel6a_kernel 7.3.0-pixel6a%{?dist}.%{_arch}
%global fedora_gtk_release 7.fc45
%global gdk_libdir %{_libdir}/pixel6a-phosh-gdk
%global __provides_exclude_from ^%{gdk_libdir}/.*$

Name:           pixel6a-phosh-gdk
Version:        3.24.52
Release:        5%{?dist}
Summary:        GDK suspend fix for Phosh on the Pixel 6a
License:        LGPL-2.0-or-later AND MIT
URL:            https://gitlab.gnome.org/GNOME/gtk
Source0:        https://download.gnome.org/sources/gtk/3.24/gtk-%{version}.tar.xz
Source1:        pixel6a-phosh-gdk.in
Source2:        80-pixel6a-phosh-gdk.conf
Source3:        LICENSE-MIT
Source4:        pixel6a-suspend-mode.service.in
Source5:        60-pixel6a-suspend.conf
Source6:        test-launcher.py
Patch0:         9852_export_xdg_toplevel.patch
Patch1:         9956_pointer_focus.patch
Patch2:         0001-wayland-apply-scale-with-cairo-buffer.patch

ExclusiveArch:  aarch64
Requires:       kernel-pixel6a-uname-r = %{pixel6a_kernel}
Requires:       gtk3%{?_isa} = %{version}-%{fedora_gtk_release}
Requires:       phosh%{?_isa}
Requires:       rpm
Requires:       bash
Requires:       systemd
BuildRequires:  python3
BuildRequires:  gtk3%{?_isa} = %{version}-%{fedora_gtk_release}
BuildRequires:  clang, lld, llvm, ccache, meson, ninja-build, gettext, desktop-file-utils
BuildRequires:  pkgconfig(atk), pkgconfig(atk-bridge-2.0)
BuildRequires:  pkgconfig(cairo), pkgconfig(cairo-gobject)
BuildRequires:  pkgconfig(epoxy), pkgconfig(fontconfig), pkgconfig(fribidi)
BuildRequires:  pkgconfig(gdk-pixbuf-2.0), pkgconfig(glib-2.0)
BuildRequires:  pkgconfig(pango), pkgconfig(xkbcommon)
BuildRequires:  pkgconfig(wayland-client), pkgconfig(wayland-cursor)
BuildRequires:  pkgconfig(wayland-egl), pkgconfig(wayland-protocols)
BuildRequires:  pkgconfig(x11), pkgconfig(xcomposite), pkgconfig(xcursor)
BuildRequires:  pkgconfig(xdamage), pkgconfig(xext), pkgconfig(xfixes)
BuildRequires:  pkgconfig(xi), pkgconfig(xinerama), pkgconfig(xrandr)
BuildRequires:  pkgconfig(xrender)

%description
Use a patched GDK library for Phosh with the tested Pixel 6a kernel and
Fedora GTK release. Reject an incompatible release or a missing library.

%prep
printf '80931fa472a77b9a164f6740e3c0b444fac6770054632d35a7ff9d679e5e7b9f  %%s\n' '%{SOURCE0}' | sha256sum -c -
%autosetup -n gtk-%{version} -p1

%build
export CC='ccache clang' CXX='ccache clang++' CCACHE_DIR="$PWD/.ccache"
ccache --max-size 256M
meson setup _build . --buildtype=release --prefix=%{_prefix} --libdir=%{_lib} \
    -Dbroadway_backend=true -Dxinerama=yes -Dintrospection=false \
    -Dprint_backends=file -Dcolord=no -Ddemos=false -Dexamples=false -Dtests=false
meson compile -C _build -j4 gdk-3

%install
install -Dpm 0755 "$(readlink -f _build/gdk/libgdk-3.so.0)" \
    %{buildroot}%{gdk_libdir}/libgdk-3.so.0
sed -e 's|@GDK_LIBDIR@|%{gdk_libdir}|g' \
    -e 's|@KERNEL_RELEASE@|%{pixel6a_kernel}|g' \
    -e 's|@GTK_RELEASE@|%{version}-%{fedora_gtk_release}|g' \
    -e 's|@PHOSH_BIN@|%{_libexecdir}/phosh|g' \
    %{SOURCE1} > pixel6a-phosh-gdk
install -Dpm 0755 pixel6a-phosh-gdk %{buildroot}%{_libexecdir}/pixel6a-phosh-gdk
install -Dpm 0644 %{SOURCE2} \
    %{buildroot}%{_prefix}/lib/systemd/user/mobi.phosh.Shell.service.d/80-pixel6a-phosh-gdk.conf
sed 's|@KERNEL_RELEASE@|%{pixel6a_kernel}|g' %{SOURCE4} > pixel6a-suspend-mode.service
install -Dpm 0644 pixel6a-suspend-mode.service \
    %{buildroot}%{_prefix}/lib/systemd/system/pixel6a-suspend-mode.service
install -d %{buildroot}%{_prefix}/lib/systemd/system/systemd-logind.service.wants
ln -s ../pixel6a-suspend-mode.service \
    %{buildroot}%{_prefix}/lib/systemd/system/systemd-logind.service.wants/pixel6a-suspend-mode.service
install -Dpm 0644 %{SOURCE5} %{buildroot}%{_datadir}/%{name}/60-pixel6a-suspend.conf
cp -p %{SOURCE3} LICENSE-MIT

%check
python3 %{SOURCE6} %{SOURCE1} %{pixel6a_kernel} %{version}-%{fedora_gtk_release}
test -s %{buildroot}%{gdk_libdir}/libgdk-3.so.0
bash -n %{buildroot}%{_libexecdir}/pixel6a-phosh-gdk
test -f %{buildroot}%{_prefix}/lib/systemd/system/systemd-logind.service.wants/pixel6a-suspend-mode.service

%files
%license COPYING LICENSE-MIT
%dir %{gdk_libdir}
%{gdk_libdir}/libgdk-3.so.0
%{_libexecdir}/pixel6a-phosh-gdk
%{_prefix}/lib/systemd/user/mobi.phosh.Shell.service.d/80-pixel6a-phosh-gdk.conf
%{_prefix}/lib/systemd/system/pixel6a-suspend-mode.service
%{_prefix}/lib/systemd/system/systemd-logind.service.wants/pixel6a-suspend-mode.service
%{_datadir}/%{name}/

%changelog
* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 3.24.52-5
- Require the tested GTK release and stop on incompatible libraries.
* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 3.24.52-4
- Use stable package names and the exact kernel ABI.
