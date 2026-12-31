# SPDX-License-Identifier: MIT
%global debug_package %{nil}
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}
Name:           pixel6a-modem
Version:        7.3.0
Release:        18%{?dist}
Summary:        Manual Pixel 6a modem boot and CP interface tests
License:        GPL-2.0-only AND MIT
URL:            https://github.com/BOPOHA/pixel6a-copr
Source0:        pixel6a_modem.c
Source1:        sit-frame.h
Source2:        sit-frame-test.c
Source3:        Kbuild
Source4:        README.md
Source5:        GPL-2.0-only.txt
Source6:        MIT-LICENSE
Source7:        https://android.googlesource.com/kernel/google-modules/radio/samsung/s5300/+archive/a8976934fe7f396627f9900958eb1457a74ebcca.tar.gz
Source8:        0110-modem-port-cpif-to-linux73.patch
Source9:        pixel6a_modem_node.h
Source10:       pixel6a_modem_bus.c
Source11:       pixel6a_modem_cpif.c
Source12:       cpif.dts.in
Source13:       prepare-modem-nodes.py
Source14:       radio-source.sha256
Source15:       pixel6a_modem_spi.c
Source16:       prepare-modem-inputs.py
Source17:       boot-modem.py
Source18:       modem-test.py
Source19:       0111-modem-match-native-pci-endpoint.patch
Source20:       cpif-channel-test.py
Source21:       0112-modem-enable-packet-queues.patch
Source22:       0113-modem-complete-sleep-handshake-before-noirq.patch
Source23:       cpif-pm-test.py
Source24:       0114-modem-hold-phy-rails-while-cp-runs.patch
Source25:       0115-modem-wait-for-pcie-power-work.patch
Source26:       0116-modem-check-both-wake-requests.patch
Source27:       0117-modem-keep-cp-pci-power-ownership.patch
Source28:       s51xx-pm-test.py
Source29:       0118-modem-wait-for-stable-sleep-handshake.patch
Source30:       0119-modem-record-sleep-wait-timing.patch
Source31:       0120-modem-trace-bounded-wake-receive-headers.patch
Source32:       cpif-wake-rx-test.c
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  pixel6a-wifi-vendor-devel >= 7.3.0-3
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
BuildRequires:  python3
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kmod
Requires:       pixel6a-wifi-vendor >= 7.3.0-8
Requires:       python3
Requires:       dtc

%description
Read-only SPI9 clock, PCIe channel 0, HSI1, and reserved-memory checks.
Includes the pinned Google S5100 CP interface port for Linux 7.3.
Manual overlays enable the modem PCIe bus and CP interface in separate tests.
The package includes no firmware and no startup service. Use signed RPMs,
RAM boot, and timed recovery for the first hardware tests.

%prep
%setup -q -c -T
cp %{SOURCE0} %{SOURCE1} %{SOURCE2} %{SOURCE3} %{SOURCE4} %{SOURCE5} %{SOURCE6} .
cp %{SOURCE9} %{SOURCE10} %{SOURCE11} %{SOURCE15} .
mkdir cpif
tar -xf %{SOURCE7} -C cpif
(cd cpif && sha256sum --check %{SOURCE14})
patch --batch -d cpif -p1 -i %{SOURCE8}
patch --batch -d cpif -p1 -i %{SOURCE19}
patch --batch -d cpif -p1 -i %{SOURCE21}
patch --batch -d cpif -p1 -i %{SOURCE22}
patch --batch -d cpif -p1 -i %{SOURCE24}
patch --batch -d cpif -p1 -i %{SOURCE25}
patch --batch -d cpif -p1 -i %{SOURCE26}
patch --batch -d cpif -p1 -i %{SOURCE27}
patch --batch -d cpif -p1 -i %{SOURCE29}
patch --batch -d cpif -p1 -i %{SOURCE30}
patch --batch -d cpif -p1 -i %{SOURCE31}

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 W=1 M="$PWD" modules
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 W=1 M="$PWD/cpif" \
    VENDOR_PCIE_DIR=%{_usrsrc}/pixel6a-vendor-pcie/%{kver} \
    KBUILD_EXTRA_SYMBOLS=%{_usrsrc}/pixel6a-vendor-pcie/%{kver}/Module.symvers modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-modem INSTALL_MOD_STRIP=1 \
    DEPMOD=/usr/bin/true modules_install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD/cpif" \
    VENDOR_PCIE_DIR=%{_usrsrc}/pixel6a-vendor-pcie/%{kver} \
    KBUILD_EXTRA_SYMBOLS=%{_usrsrc}/pixel6a-vendor-pcie/%{kver}/Module.symvers \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-modem INSTALL_MOD_STRIP=1 \
    DEPMOD=/usr/bin/true modules_install
install -D -m 0644 %{SOURCE12} %{buildroot}%{_datadir}/pixel6a/modem/cpif.dts.in
install -D -m 0755 %{SOURCE13} %{buildroot}%{_libexecdir}/pixel6a/prepare-modem-nodes.py
install -D -m 0755 %{SOURCE16} %{buildroot}%{_libexecdir}/pixel6a/prepare-modem-inputs.py
install -D -m 0755 %{SOURCE17} %{buildroot}%{_libexecdir}/pixel6a/boot-modem.py
find %{buildroot} \( -name modules.order -o -name modules.builtin \) -delete
install -d %{buildroot}%{_prefix}/lib/modprobe.d
printf 'blacklist pixel6a_modem\nblacklist pixel6a_modem_spi\nblacklist pixel6a_modem_bus\nblacklist pixel6a_modem_cpif\nblacklist pixel6a_cpif\nblacklist shm_ipc\nblacklist boot_device_spi\n' > %{buildroot}%{_prefix}/lib/modprobe.d/pixel6a-modem.conf

%check
for module in pixel6a_modem pixel6a_modem_spi pixel6a_modem_bus pixel6a_modem_cpif; do
    test "$(modinfo -F vermagic "$module.ko" | cut -d ' ' -f1)" = '%{kver}'
    test -z "$(modinfo -F alias "$module.ko")"
done
for module in pixel6a_cpif shm_ipc boot_device_spi; do
    test "$(modinfo -F vermagic "cpif/$module.ko" | cut -d ' ' -f1)" = '%{kver}'
done
python3 -m py_compile %{SOURCE13} %{SOURCE16} %{SOURCE17}
python3 %{SOURCE18}
python3 %{SOURCE20}
python3 %{SOURCE28}
python3 %{SOURCE23}
clang -std=c11 -O2 -UNDEBUG -Wall -Wextra -Werror sit-frame-test.c -o sit-frame-test
./sit-frame-test
clang -std=c11 -O2 -UNDEBUG -Wall -Wextra -Werror -Icpif %{SOURCE32} -o cpif-wake-rx-test
./cpif-wake-rx-test

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license GPL-2.0-only.txt MIT-LICENSE
%doc README.md
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-modem/
%{_prefix}/lib/modprobe.d/pixel6a-modem.conf
%{_libexecdir}/pixel6a/prepare-modem-nodes.py
%{_libexecdir}/pixel6a/prepare-modem-inputs.py
%{_libexecdir}/pixel6a/boot-modem.py
%{_datadir}/pixel6a/modem/

%changelog
* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-18
- Add a default-off trace of bounded receive headers after CP wake.
- Keep the current packet owner and exclude packet payloads.

* Mon Dec 28 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-17
- Record jiffies and boottime for the modem sleep wait.
- Keep the tested sleep handshake and wake behavior.

* Mon Dec 28 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-16
- Require stable modem idle after the AP sleep signal.
- Keep late requests and the one-second sleep limit.

* Mon Dec 28 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-15
- Keep CP ownership of endpoint power and saved configuration in s2idle.
- Avoid generic PCI save and restore while the CP link is off.

* Mon Dec 28 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-14
- Check both wake GPIOs and pending messages before system sleep.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-13
- Wait for PCI power work before completing system sleep.
- Keep the one-second timeout and late wake checks.
- Test incomplete workers and a busy power transition.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-11
- Complete the modem sleep handshake in normal device suspend.
- Keep the final noirq wake check and restore active state on timeout.
- Test sleep completion, busy restoration, and a late wake request.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-10
- Build the native modem upload and download packet queues.
- Use the Linux 7.3 dummy network device API.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-9
- Enable the native extended packet channel range.
- Test channel classification with the build profile.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-8
- Signal service readiness after CP boot and SIT port release.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-7
- Use the native SIM 0 IPC port.
- Match only the modem endpoint and keep the native PCI BAR.
- Use the explicit per-CPU receive workqueue flag.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-6
- Release the SIT port after boot checks for the modem control tool.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-5
- Use the root-bus modem PCIe node.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-4
- Add a separate manual SPI boot client test.
- Read boot inputs from stock partitions without writes.
- Add a bounded S5123 firmware download and SIT response test.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-3
- Port the public S5100 CP interface to Linux 7.3.
- Use the PCIe development RPM for headers and module symbols.
- Use native GPIO descriptors and preserve stock physical levels.
- Add separate manual bus and CP interface overlays.
- Keep firmware and automatic startup out of the package.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-2
- Check native SPI9 clocks and the modem PCIe address.
- Check HSI1 and the four stock reserved-memory regions.
- Keep hardware state and automatic startup unchanged.

* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
