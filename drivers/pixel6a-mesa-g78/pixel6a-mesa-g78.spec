# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global toolchain clang
%global private_prefix %{_libdir}/pixel6a-mesa-g78
%global __provides_exclude_from ^%{private_prefix}/.*$
%global __requires_exclude ^(libEGL|libGLESv1_CM|libGLESv2|libGL\\.so|libglapi|libgallium).*\\.so.*$
Name:           pixel6a-mesa-g78
Version:        26.3.2
Release:        5%{?dist}
Summary:        Private Mesa G78 rendering libraries for Pixel 6a
License:        MIT AND BSD-3-Clause AND SGI-B-2.0
URL:            https://www.mesa3d.org/
Source0:        https://archive.mesa3d.org/mesa-%{version}.tar.xz
Patch0:         0001-mesa-add-measured-g78-model.patch
ExclusiveArch:  aarch64
BuildRequires:  meson
BuildRequires:  ninja-build
BuildRequires:  clang
BuildRequires:  lld
BuildRequires:  clang-devel
BuildRequires:  llvm-devel
BuildRequires:  spirv-llvm-translator-devel
BuildRequires:  spirv-tools-devel
BuildRequires:  glslang-devel
BuildRequires:  python3-packaging
BuildRequires:  python3-mako
BuildRequires:  python3-pyyaml
BuildRequires:  libdrm-devel
BuildRequires:  wayland-devel
BuildRequires:  pkgconfig(glproto)
BuildRequires:  pkgconfig(x11)
BuildRequires:  pkgconfig(x11-xcb)
BuildRequires:  pkgconfig(xcb)
BuildRequires:  pkgconfig(xcb-dri2)
BuildRequires:  pkgconfig(xcb-dri3)
BuildRequires:  pkgconfig(xcb-glx)
BuildRequires:  pkgconfig(xcb-present)
BuildRequires:  pkgconfig(xcb-randr)
BuildRequires:  pkgconfig(xcb-shm)
BuildRequires:  pkgconfig(xcb-sync)
BuildRequires:  pkgconfig(xcb-xfixes)
BuildRequires:  pkgconfig(xext)
BuildRequires:  pkgconfig(xfixes)
BuildRequires:  pkgconfig(xrandr)
BuildRequires:  pkgconfig(xshmfence)
BuildRequires:  pkgconfig(xxf86vm)
BuildRequires:  wayland-protocols-devel
BuildRequires:  expat-devel
BuildRequires:  zlib-ng-compat-devel
BuildRequires:  libzstd-devel
BuildRequires:  elfutils-libelf-devel
BuildRequires:  bison
BuildRequires:  flex
Requires:       (pixel6a-gpu-kernel40 or pixel6a-gpu-kernel50 or pixel6a-gpu-kernel51)

%description
Mesa 26.3.2 with the measured GS101 Mali-G78 product entry. Keep these
libraries in a private directory. System Fedora graphics libraries stay
in place. The package does not enable a GPU node or change the desktop.
Use an explicit library path for timed rendering tests. The first native
kernel 40 test passes three real shader pixel checks at fixed 151 MHz.
Full application rendering and power management remain untested.

%prep
printf 'a517285df253e605b5f5cb3ed600c2b2d44540e32ce46aa118d244bec89b103d  %%s\n' '%{SOURCE0}' | sha256sum -c -
%autosetup -p1 -n mesa-%{version}

%build
CC=clang CXX=clang++ meson setup build --prefix=%{private_prefix} --libdir=lib \
    --buildtype=release -Dgallium-drivers=panfrost -Dvulkan-drivers=[] \
    -Dplatforms=wayland,x11 -Dglx=dri -Dllvm=enabled -Dglvnd=disabled \
    -Dvideo-codecs=[] -Dgallium-va=disabled -Dbuild-tests=false
ninja -C build -j4

%install
DESTDIR=%{buildroot} meson install -C build --no-rebuild

%check
test -s %{buildroot}%{private_prefix}/lib/libEGL.so.1.0.0
test -s %{buildroot}%{private_prefix}/lib/libGLESv2.so.2.0.0

test -s %{buildroot}%{private_prefix}/lib/libGL.so.1

%files
%license docs/license.rst
%{private_prefix}/

%changelog
* Wed Dec 23 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 26.3.2-5
- Add direct GLX support to the private Mali-G78 libraries.

* Tue Dec 22 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 26.3.2-4
- Add the Wayland EGL platform for GTK and browser rendering.
- Permit the exact kernel 51 GPU package on a fresh root.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 26.3.2-3
- Use the Fedora Clang build flags for C and C++ checks.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 26.3.2-2
- Add the Python version parser required by Mesa configuration.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 26.3.2-1
- Add the measured G78 product model for private rendering tests.
- Keep system Mesa libraries and desktop startup unchanged.
