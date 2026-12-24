# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global plugin_dir %{_libdir}/pixel6a-gstreamer-v4l2
%global __provides_exclude_from ^%{plugin_dir}/.*$
Name:           pixel6a-gstreamer-v4l2
Version:        1.28.10
Release:        1%{?dist}
Summary:        GStreamer V4L2 plugin with a seek fix for Pixel 6a
License:        LGPL-2.0-or-later AND BSD-3-Clause
URL:            https://gstreamer.freedesktop.org/
Source0:        https://gstreamer.freedesktop.org/src/gst-plugins-good/gst-plugins-good-%{version}.tar.xz
Patch1:         0001-v4l2-block-buffer-callback-during-streamoff.patch
ExclusiveArch:  aarch64
BuildRequires:  clang
BuildRequires:  meson
BuildRequires:  ninja-build
BuildRequires:  python3-packaging
BuildRequires:  gstreamer1-devel >= %{version}
BuildRequires:  gstreamer1-plugins-base-devel >= %{version}
BuildRequires:  libgudev-devel
BuildRequires:  libv4l-devel
Requires:       gstreamer1-plugins-good%{?_isa} >= %{version}

%description
The GStreamer video4linux2 plugin with a correction for a capture buffer
deadlock during seek. The plugin uses a separate directory. An
application can select it with GST_PLUGIN_PATH_1_0.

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

%files
%license COPYING
%dir %{plugin_dir}
%{plugin_dir}/libgstvideo4linux2.so

%changelog
* Wed Dec 23 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.28.10-1
- Prevent the capture buffer callback from running during streamoff.
