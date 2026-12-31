# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global upstream_version 7.3
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}
%global driver_dir drivers/net/wireless/broadcom/bcmdhd4389
%global pcie_dir drivers/pci/controller/dwc/pixel6a-vendor

Name:           pixel6a-wifi-vendor
Version:        7.3.0
Release:        12%{?dist}
Summary:        Google BCM4389 vendor driver test for Pixel 6a
License:        GPL-2.0-only
URL:            https://android.googlesource.com/kernel/google-modules/wlan/bcmdhd/bcm4389/
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{upstream_version}.tar.xz
Source1:        pcie-pm-test.py
Source2:        wifi-s2idle-test.py
Source3:        wifi-offline-sleep-test.py
Source4:        wifi-scan-sleep-test.py
Source5:        wifi-l1ss-policy-test.py
Patch55:        0055-wifi-import-google-bcm4389-vendor-source.patch
Patch56:        0056-wifi-import-gs101-vendor-port.patch
Patch57:        0057-pci-import-gs101-vendor-control.patch
Patch58:        0058-wifi-adapt-vendor-modules-to-fedora31.patch
Patch62:        0062-wifi-register-vendor-pci-interrupt-before-start.patch
Patch63:        0063-pci-use-bluejay-intx-for-vendor-wifi.patch
Patch67:        0067-wifi-use-one-station-for-fedora-phosh.patch
Patch87:        0087-wifi-omit-android-static-secondary-station.patch
Patch108:       0108-pcie-keep-phy-state-in-suspend-to-idle.patch
Patch109:       0109-pcie-enable-manual-modem-msi.patch
Patch110:       0110-wifi-keep-pcie-link-in-suspend-to-idle.patch
Patch111:       0111-wifi-use-linux-firmware-sleep-transitions.patch
Patch112:       0112-pcie-read-modem-root-port-in-s2idle.patch
Patch113:       0113-pcie-read-offline-modem-root-in-runtime.patch
Patch120:       0120-wifi-test-d0-endpoint-in-suspend-to-idle.patch
Patch121:       0121-wifi-keep-offline-link-during-s2idle.patch
Patch122:       0122-wifi-complete-scans-before-system-sleep.patch
Patch123:       0123-pcie-limit-experimental-l1-to-wlan.patch
ExclusiveArch:  aarch64

BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
BuildRequires:  glibc-devel
BuildRequires:  python3
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kmod

# Replace the previous package name during an RPM upgrade.
Provides:       pixel6a-wifi-vendor-kernel51 = %{version}-%{release}
Obsoletes:      pixel6a-wifi-vendor-kernel51 < %{version}-%{release}

%description
The primary-station source for the stable kernel.
The complete Google BCM4389 vendor Wi-Fi protocol with a separate GS101
PCIe module. Both modules use exact stable kernel ABI development files. Google
source, community changes, and Fedora changes are separate Patch sources.
Firmware and calibration remain private device inputs. This first test
disables out-of-band wake and automatic PCIe runtime idle. Test active
traffic with USB SSH and timed recovery before testing suspend. The
package does not change the kernel, Device Tree, or phone partitions.
The optional s2idle_keep_d0 parameter tests endpoint D0 retention. It is
disabled by default. Firmware sleep and host-ready remain active.
A link that was already off before suspend-to-idle stays off at resume.
This prevents endpoint access while the GS101 PCIe link is off.
System-sleep preparation completes scans and blocks new GS101 scans.
A bounded wait lets timed wake locks expire before task freeze.
The source keeps Broadcom's additional linking exception text.
The experimental L1 switch remains off. A read-only l1ss_wlan_only
parameter restricts enabled L1 control to WLAN by default. Modem L1
requires a separate explicit module-load setting.

%package devel
Summary:        GS101 vendor PCIe module build interface
Requires:       %{name} = %{version}-%{release}
Requires:       kernel-pixel6a-devel-uname-r = %{kver}

%description devel
Headers and exported symbol records for the GS101 vendor PCIe module.
Use these files to build the modem CP interface for the exact kernel ABI.

%prep
%autosetup -n linux-%{upstream_version} -p1

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD/%{pcie_dir}" modules
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/%{driver_dir}" BCMDHD_ROOT="$PWD/%{driver_dir}" \
    KCFLAGS="-I$PWD/%{pcie_dir}/include" \
    KBUILD_EXTRA_SYMBOLS="$PWD/%{pcie_dir}/Module.symvers" modules

%install
for module_dir in %{pcie_dir} %{driver_dir}; do
    make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
        M="$PWD/$module_dir" BCMDHD_ROOT="$PWD/%{driver_dir}" \
        KCFLAGS="-I$PWD/%{pcie_dir}/include" \
        KBUILD_EXTRA_SYMBOLS="$PWD/%{pcie_dir}/Module.symvers" \
        INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
        INSTALL_MOD_DIR=updates/pixel6a-wifi-vendor \
        INSTALL_MOD_STRIP=1 DEPMOD=/usr/bin/true modules_install
done

install -d %{buildroot}%{_usrsrc}/pixel6a-vendor-pcie/%{kver}
cp -a %{pcie_dir}/include %{buildroot}%{_usrsrc}/pixel6a-vendor-pcie/%{kver}/
install -m 0644 %{pcie_dir}/Module.symvers %{buildroot}%{_usrsrc}/pixel6a-vendor-pcie/%{kver}/Module.symvers

%check
python3 %{SOURCE1}
python3 %{SOURCE2}
python3 %{SOURCE3}
python3 %{SOURCE4}
python3 %{SOURCE5}
for module in %{pcie_dir}/pixel6a_vendor_pcie.ko %{driver_dir}/bcmdhd4389.ko; do
    test -s "$module"
    test "$(modinfo -F vermagic "$module" | cut -d ' ' -f 1)" = "%{kver}"
done
modinfo -F depends %{driver_dir}/bcmdhd4389.ko | grep -q pixel6a_vendor_pcie

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license COPYING
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-wifi-vendor/

%files devel
%license COPYING
%{_usrsrc}/pixel6a-vendor-pcie/%{kver}/

%changelog
* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-12
- Restrict experimental L1 control to WLAN by default.
- Keep the shared L1 switch off and retain separate modem test support.
- Test per-channel admission, all policy callers, and missing I/A resources.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-11
- Complete GS101 scans before system sleep.
- Wait at most two seconds for normal wake-lock expiry before task freeze.
- Test scan admission, PM callbacks, and the wait limit.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-10
- Keep an offline GS101 Wi-Fi link off during suspend-to-idle.
- Skip endpoint resume when the link was off before system sleep.
- Test online, offline, reset, and per-cycle callback state.

* Mon Dec 28 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-9
- Add an optional endpoint D0 test during suspend-to-idle.
- Keep firmware sleep and normal PCI power control unchanged by default.
- Test per-device resume tracking and failed state saves.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-8
- Read offline modem root-port configuration during normal runtime.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-7
- Read real modem root-port configuration during suspend-to-idle.
- Prepare modem clocks once and enable them for each offline access.
- Test clock balance, access failures, and transition guards.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-6
- Apply and restore firmware sleep settings through Linux system sleep.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-5
- Keep the saved PCI D0 state for Linux suspend-to-idle callbacks.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-4
- Keep Wi-Fi PCI configuration access valid during suspend-to-idle.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-3
- Provide exact PCIe headers and module symbol records for the CP interface.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-2
- Restore manual modem controller binding.
- Use the native channel 0 IRQ and Linux 7.3 MSI dispatch.
- Keep modem tests disabled by default.

* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
