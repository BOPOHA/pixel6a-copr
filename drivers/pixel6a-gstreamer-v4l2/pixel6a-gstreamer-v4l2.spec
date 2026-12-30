# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global plugin_dir %{_libdir}/pixel6a-gstreamer-v4l2
%global __provides_exclude_from ^%{plugin_dir}/.*$
Name:           pixel6a-gstreamer-v4l2
Version:        1.28.10
Release:        4%{?dist}
Summary:        GStreamer V4L2 plugin with a seek fix for Pixel 6a
License:        LGPL-2.0-or-later AND BSD-3-Clause AND MIT
URL:            https://gstreamer.freedesktop.org/
Source0:        https://gstreamer.freedesktop.org/src/gst-plugins-good/gst-plugins-good-%{version}.tar.xz
Source1:        showtime-launch.sh.in
Source2:        MIT-LICENSE
Source3:        test-launcher.py
Patch1:         0001-v4l2-block-buffer-callback-during-streamoff.patch
Patch2:         0002-v4l2-map-samsung-p010.patch
ExclusiveArch:  aarch64
BuildRequires:  clang
BuildRequires:  meson
BuildRequires:  ninja-build
BuildRequires:  python3
BuildRequires:  python3-packaging
BuildRequires:  gstreamer1-devel = %{version}
BuildRequires:  gstreamer1-plugins-base-devel = %{version}
BuildRequires:  libgudev-devel
BuildRequires:  libv4l-devel
Requires:       gstreamer1-plugins-good%{?_isa} = %{version}
Requires:       bash
Requires:       coreutils
Requires:       rpm
Requires:       showtime

%description
The GStreamer video4linux2 plugin with a correction for a capture buffer
deadlock during seek. The plugin uses a separate directory. An
application can select it with GST_PLUGIN_PATH_1_0. The included Video
Player launcher requires the matching Fedora GStreamer version.

%prep
%autosetup -p1 -n gst-plugins-good-%{version}

%build
%set_build_flags
CC=clang CXX=clang++ meson setup build -Dauto_features=disabled \
    -Dv4l2=enabled -Dv4l2-libv4l2=enabled -Dv4l2-gudev=enabled
ninja -C build -j4 sys/v4l2/libgstvideo4linux2.so

%install
install -Dpm 0755 build/sys/v4l2/libgstvideo4linux2.so \
    %{buildroot}%{plugin_dir}/libgstvideo4linux2.so

sed -e 's|@PLUGIN_DIR@|%{plugin_dir}|g' \
    -e 's|@GSTREAMER_VERSION@|%{version}|g' \
    -e 's|@SHOWTIME_BIN@|%{_bindir}/showtime|g' \
    %{SOURCE1} > showtime-launch.sh
install -Dpm 0755 showtime-launch.sh %{buildroot}%{_libexecdir}/pixel6a/showtime-launch.sh
cp -p %{SOURCE2} MIT-LICENSE

%check
bash -n %{buildroot}%{_libexecdir}/pixel6a/showtime-launch.sh
python3 %{SOURCE3} %{SOURCE1} %{version}

%files
%license COPYING MIT-LICENSE
%{_libexecdir}/pixel6a/showtime-launch.sh
%dir %{plugin_dir}
%{plugin_dir}/libgstvideo4linux2.so

%changelog
* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.28.10-4
- Map Samsung two-plane P010 capture to P010_10LE.
- Keep the standard format and existing seek correction.

* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.28.10-3
- Own the Video Player launcher and require the matching GStreamer version.
* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.28.10-2
- Use stable package names and the exact kernel ABI.
