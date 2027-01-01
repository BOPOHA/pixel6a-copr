# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}

Name:           pixel6a-runtime-modules
Version:        1.0
Release:        5%{?dist}
Summary:        Checked Bluejay hardware nodes for Pixel 6a
License:        GPL-2.0-only AND MIT
URL:            https://github.com/BOPOHA/pixel6a-copr
ExclusiveArch:  aarch64
Source0:        pixel6a_thermal_node.c
Source1:        pixel6a_gsa_node.c
Source2:        pixel6a_speaker_dsp.c
Source3:        pixel6a-bt-baud-probe.c
Source4:        display-dsi-node.c
Source5:        display-dsi-read.c
Source6:        gpu-node.c
Source7:        gpu-render-check.c
Source8:        thermal.dts
Source9:        gsa.dts
Source10:       bluetooth.dtso
Source11:       display.dts
Source12:       gpu.dts
Source13:       build-overlays.py
Source14:       Kbuild
Source15:       GPL-2.0-only.txt
Source16:       MIT-LICENSE
Source17:       parent-sequence.h
Source18:       parent-table.h
Source19:       parent-bridge.h
Source20:       embedded-sequence.h
Source21:       test-parent-diagnostic.c
Source22:       test-gpu-overlay.py
Source23:       prepare-gpu-overlay.py
Source24:       gpu-resume-check.h
Source25:       test-gpu-resume.c
Source26:       test-embedded.c
Source27:       public-embedded-events.h
Source28:       gpu-event-log.h
Source29:       gpu-event-trace.h
Source30:       test-gpu-events.c
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
BuildRequires:  dtc
BuildRequires:  binutils
BuildRequires:  python3
BuildRequires:  gcc
BuildRequires:  mesa-libEGL-devel
BuildRequires:  mesa-libGLES-devel
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kmod
Requires:       python3
Conflicts:      pixel6a-runtime < 1.0-57
Conflicts:      pixel6a-gpu < 7.3.0-2

%description
Build the checked Bluejay thermal, audio, Bluetooth, display, and GPU nodes
from source for the exact Fedora Pixel 6a kernel. Build an offscreen GPU
shader check. Hardware startup requires the protected runtime services.
This package contains no prebuilt modules, firmware, or device records.

%prep
%setup -q -c -T
cp -p %{sources} .
python3 build-overlays.py

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD" modules
%{__cc} %{optflags} gpu-render-check.c -o gpu-render-check %{build_ldflags} -lEGL -lGLESv2

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-runtime INSTALL_MOD_STRIP=1 DEPMOD=/usr/bin/true modules_install
find %{buildroot} -name modules.order -o -name modules.builtin | xargs -r rm -f
install -D -m 0755 prepare-gpu-overlay.py "%{buildroot}%{_libexecdir}/pixel6a/prepare-gpu-overlay.py"
install -D -m 0755 gpu-render-check "%{buildroot}%{_libexecdir}/pixel6a/gpu-render-check"
install -D -m 0644 display.dts "%{buildroot}%{_datadir}/pixel6a/runtime/display.dts"
install -D -m 0644 gpu.dts "%{buildroot}%{_datadir}/pixel6a/runtime/gpu.dts"
install -D -m 0644 /usr/src/kernels/%{kver}/include/dt-bindings/clock/google,gs101.h \
    "%{buildroot}%{_datadir}/pixel6a/runtime/google,gs101.h"
install -d "%{buildroot}%{_prefix}/lib/modprobe.d"
printf 'blacklist pixel6a_thermal_node\nblacklist pixel6a_gsa_node\nblacklist pixel6a_bt_baud_probe\nblacklist display_dsi_node\nblacklist gpu_node\n' \
    > "%{buildroot}%{_prefix}/lib/modprobe.d/pixel6a-runtime.conf"

%check
%{__cc} -std=gnu11 -Wall -Wextra -Werror -O2 test-parent-diagnostic.c -o test-parent-diagnostic
./test-parent-diagnostic
for test in test-embedded test-gpu-resume test-gpu-events; do
    %{__cc} -std=gnu11 -Wall -Wextra -Werror -O2 "$test.c" -o "$test"
    ./"$test"
done
python3 test-gpu-overlay.py
for module in *.ko; do
    test "$(modinfo -F vermagic "$module" | cut -d ' ' -f1)" = '%{kver}'
done
test "$(find . -maxdepth 1 -name '*.ko' | wc -l)" = 7
python3 - <<'PYTHON'
from pathlib import Path
import subprocess
for module in Path('.').glob('*.ko'):
    symbols = subprocess.check_output(['readelf', '-sW', str(module)], text=True)
    for line in symbols.splitlines():
        fields = line.split()
        if fields and fields[-1] in {'thermal_fdt', 'gsa_fdt', 'bluejay_bt_speed', 'display_dsi_fdt', 'gpu_fdt'}:
            assert int(fields[1], 16) & 7 == 0, (module, line)
PYTHON

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license GPL-2.0-only.txt MIT-LICENSE
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-runtime/
%{_prefix}/lib/modprobe.d/pixel6a-runtime.conf
%{_libexecdir}/pixel6a/gpu-render-check
%{_libexecdir}/pixel6a/prepare-gpu-overlay.py
%{_datadir}/pixel6a/runtime/

%changelog
* Fri Jan 01 2027 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-5
- Add optional GPU transition times and provider suspend markers.
- Keep automatic power-off disabled by default.

* Fri Jan 01 2027 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-4
- Stop unmatched secure restore and block failed child transitions.
- Check physical GPU power before consumer register access.

* Fri Jan 01 2027 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-3
- Add linked GPU power domains with bounded restore checks.
- Own the GPU overlay validator and exclude incompatible runtime versions.
- Keep GPU power-off disabled until normal startup tests pass.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-2
- Resolve display and GPU references through Device Tree symbols.

* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-1
- Use stable package names and the exact kernel ABI.
