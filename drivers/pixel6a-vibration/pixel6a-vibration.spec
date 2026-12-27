# SPDX-License-Identifier: MIT
%global debug_package %{nil}
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}
Name:           pixel6a-vibration
Version:        7.3.0
Release:        8%{?dist}
Summary:        Manual Pixel 6a CS40L26 vibration tests
License:        GPL-2.0-only AND MIT
URL:            https://github.com/BOPOHA/pixel6a-copr
Source0:        pixel6a_vibration.c
Source1:        Kbuild
Source2:        README.md
Source3:        GPL-2.0-only.txt
Source4:        MIT-LICENSE
Source5:        cs40l26.c
Source6:        cs40l26.h
Source7:        cs40l26-i2c.c
Source8:        cs40l26-sysfs.c
Source9:        cs40l26-tables.c
Source10:        cs40l26-debugfs.c
Source11:        cl_dsp.c
Source12:        cl_dsp.h
Source13:        cl_dsp-debugfs.c
Source14:        pixel6a_vibration_node.c
Source15:        vibration.dtso
Source16:        build-overlay.py
Source17:        extract-vibration-firmware.py
Source18:        sources.sha256
Patch0:         0001-input-port-manual-bluejay-cs40l26.patch
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
BuildRequires:  python3
BuildRequires:  dtc
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kmod
Requires:       kernel-pixel6a >= 7.3.0-3
Requires:       pixel6a-runtime >= 1.0-3
Requires:       python3
Requires:       e2fsprogs

%description
Manual CS40L26A identification and native force-feedback tests.
The native driver requires explicit loading. Test output is limited to
ten percent gain and 100 ms. A manual tool reads stock firmware from
retained vendor. No firmware or automatic startup is included.

%prep
%setup -q -c -T
cp %{SOURCE0} %{SOURCE1} %{SOURCE2} %{SOURCE3} %{SOURCE4} %{SOURCE5} %{SOURCE6} %{SOURCE7} %{SOURCE8} %{SOURCE9} %{SOURCE10} %{SOURCE11} %{SOURCE12} %{SOURCE13} %{SOURCE14} %{SOURCE15} %{SOURCE16} %{SOURCE17} %{SOURCE18} .
sha256sum --check sources.sha256
%patch -P 0 -p1

%build
python3 build-overlay.py
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 W=1 M="$PWD" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-vibration INSTALL_MOD_STRIP=1 \
    DEPMOD=/usr/bin/true modules_install
find %{buildroot} \( -name modules.order -o -name modules.builtin \) -delete
install -d %{buildroot}%{_prefix}/lib/modprobe.d
printf 'blacklist pixel6a_vibration\nblacklist pixel6a_vibration_node\nblacklist pixel6a_cs40l26\n' > %{buildroot}%{_prefix}/lib/modprobe.d/pixel6a-vibration.conf

install -D -m 0755 extract-vibration-firmware.py \
    %{buildroot}%{_libexecdir}/pixel6a/extract-vibration-firmware.py

%check
for module in pixel6a_vibration pixel6a_vibration_node pixel6a_cs40l26; do
    test "$(modinfo -F vermagic "$module.ko" | cut -d ' ' -f1)" = '%{kver}'
    test -z "$(modinfo -F alias "$module.ko")"
done

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license GPL-2.0-only.txt MIT-LICENSE
%doc README.md sources.sha256
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-vibration/
%{_prefix}/lib/modprobe.d/pixel6a-vibration.conf
%{_libexecdir}/pixel6a/extract-vibration-firmware.py

%changelog
* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-8
- Remove managed IRQ handlers before power management teardown.
- Track successful IRQ requests for partial probe cleanup.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-7
- Set the firmware writer chunk size directly to 128 bytes.
- Remove regmap configuration limits that the I2C bus overrides.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-6
- Limit raw I2C transfers to 128 bytes for firmware startup.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-5
- Assert reset before manual identification from either saved reset level.
- Keep the trigger low and restore the saved GPIO state.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-4
- Require the corrected PERIC GPIO direction handler.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-3
- Add manual stock CS40L26 driver and retained firmware extraction.
- Limit initial force-feedback output to ten percent and 100 ms.

* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-2
- Get the I2C adapter after the device scan releases its lock.

* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
