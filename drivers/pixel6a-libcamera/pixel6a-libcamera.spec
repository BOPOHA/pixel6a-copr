# SPDX-License-Identifier: MIT
%global debug_package %{nil}
%global private_libdir %{_libdir}/pixel6a-libcamera
%global private_execdir %{_libexecdir}/pixel6a-libcamera
%global __provides_exclude_from ^%{private_libdir}/.*$
Name:           pixel6a-libcamera
Version:        0.7.2
Release:        5%{?dist}
Summary:        Private GS101 camera pipeline and software image processing
License:        LGPL-2.1-or-later AND GPL-2.0-or-later AND BSD-2-Clause
URL:            https://libcamera.org/
Source0:        https://github.com/libcamera-org/libcamera/archive/refs/tags/v%{version}.tar.gz#/libcamera-%{version}.tar.gz
Source1:        README.md
Source2:        80-pixel6a-camera-heap.rules
Source3:        pixel6a-libcamera.conf
Source4:        test-simple-stop.py
Source5:        test-software-isp-stop.py
Patch1:         0001-simple-add-tested-gs101-full-sensor-modes.patch
Patch2:         0002-simple-handle-gs101-camera-removal.patch
Patch3:         0003-simple-cancel-metadata-pending-requests-on-stop.patch
Patch4:         0004-software-isp-remove-pending-work-on-stop.patch
ExclusiveArch:  aarch64
BuildRequires:  gcc-c++
BuildRequires:  meson
BuildRequires:  ninja-build
BuildRequires:  python3-jinja2
BuildRequires:  python3-ply
BuildRequires:  python3-pyyaml
BuildRequires:  libyaml-devel
BuildRequires:  systemd-devel
BuildRequires:  gnutls-devel
BuildRequires:  libevent-devel
BuildRequires:  systemd-rpm-macros
Requires:       libcamera%{?_isa} = %{version}
Requires:       pipewire-plugin-libcamera
Requires:       wireplumber

%description
This package adds the GS101 camera controller to the simple libcamera
pipeline. Software image processing uses the tested full sensor modes.
Libraries, IPA modules, data, and workers use private directories.
The PipeWire service selects these libraries. Native front-camera power
is provided by camera 20 and runtime 42 or later.
No proprietary firmware or private calibration data is included.

%prep
%autosetup -p1 -n libcamera-%{version}
cp %{SOURCE1} README.pixel6a.md

%build
%set_build_flags
meson setup build --buildtype=release --prefix=%{_prefix} \
    --libdir=lib64/pixel6a-libcamera --libexecdir=libexec/pixel6a-libcamera \
    --bindir=libexec/pixel6a-libcamera --datadir=share/pixel6a-libcamera \
    -Dpipelines=simple -Dipas=simple -Dcam=enabled -Dqcam=disabled \
    -Dgstreamer=disabled -Dpycamera=disabled -Ddocumentation=disabled \
    -Dtest=false -Dv4l2=disabled -Dlc-compliance=disabled \
    -Dcam-output-kms=disabled -Dcam-output-sdl2=disabled \
    -Dapps-output-dng=disabled -Dcam-jpeg=disabled -Dandroid=disabled \
    -Dlibdw=disabled -Dlibunwind=disabled -Dsoftisp-gpu=disabled
ninja -C build -j4

%install
DESTDIR=%{buildroot} meson install -C build --no-rebuild
rm -rf %{buildroot}%{_includedir} %{buildroot}%{private_libdir}/pkgconfig
install -Dpm 0644 %{SOURCE2} %{buildroot}%{_udevrulesdir}/80-pixel6a-camera-heap.rules
install -Dpm 0644 %{SOURCE3} %{buildroot}%{_userunitdir}/pipewire.service.d/pixel6a-libcamera.conf
install -Dpm 0644 %{SOURCE3} %{buildroot}%{_userunitdir}/wireplumber.service.d/pixel6a-libcamera.conf

%check
python3 %{SOURCE4} .
python3 %{SOURCE5} .
 test -f %{buildroot}%{private_libdir}/libcamera.so.%{version}
 test -f %{buildroot}%{private_libdir}/libcamera/ipa/ipa_soft_simple.so
 test -x %{buildroot}%{private_execdir}/cam
 test -x %{buildroot}%{private_execdir}/libcamera/soft_ipa_proxy

%files
%license COPYING.rst LICENSES
%doc README.pixel6a.md
%{private_libdir}/
%{private_execdir}/
%{_datadir}/pixel6a-libcamera/
%{_udevrulesdir}/80-pixel6a-camera-heap.rules
%{_userunitdir}/pipewire.service.d/pixel6a-libcamera.conf
%{_userunitdir}/wireplumber.service.d/pixel6a-libcamera.conf

%changelog
* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 0.7.2-5
- Remove pending software image processor work after stream stop.
- Prevent old frame buffer access when the worker starts again.
- Check buffer cancellation, late work, and repeated stop.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 0.7.2-4
- Cancel all tracked requests before clearing frame state on stop.
- Complete requests that still wait for metadata after buffer return.
- Check mixed queues, metadata wait, frame wrap, and repeated stop.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 0.7.2-3
- Notify the camera manager when a GS101 sensor graph is removed.
- Release camera references after each manual power session.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 0.7.2-2
- Select private camera libraries in the WirePlumber camera monitor.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 0.7.2-1
- Add GS101 full sensor capture and software image processing.
- Keep all camera libraries and workers in private directories.
- Select the matching camera libraries in the PipeWire service.
