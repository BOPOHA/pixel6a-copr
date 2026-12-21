# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global kver 7.3.0-pixel6a.32.fc45.aarch64
%global driver_dir drivers/net/wireless/broadcom/bcmdhd4389
%global pcie_dir drivers/pci/controller/dwc/pixel6a-vendor

Name:           pixel6a-wifi-vendor
Version:        7.3
Release:        7%{?dist}
Summary:        Google BCM4389 vendor driver test for Pixel 6a
License:        GPL-2.0-only
URL:            https://android.googlesource.com/kernel/google-modules/wlan/bcmdhd/bcm4389/
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{version}.tar.xz
Patch55:        0055-wifi-import-google-bcm4389-vendor-source.patch
Patch56:        0056-wifi-import-gs101-vendor-port.patch
Patch57:        0057-pci-import-gs101-vendor-control.patch
Patch58:        0058-wifi-adapt-vendor-modules-to-fedora31.patch
Patch62:        0062-wifi-register-vendor-pci-interrupt-before-start.patch
Patch63:        0063-pci-use-bluejay-intx-for-vendor-wifi.patch
Patch67:        0067-wifi-use-one-station-for-fedora-phosh.patch
ExclusiveArch:  aarch64

BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
BuildRequires:  glibc-devel
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kmod

%description
The complete Google BCM4389 vendor Wi-Fi protocol with a separate GS101
PCIe module. Both modules use exact kernel 32 development files. Google
source, community changes, and Fedora changes are separate Patch sources.
Firmware and calibration remain private device inputs. This first test
disables out-of-band wake and automatic PCIe runtime idle. Test active
traffic with USB SSH and timed recovery before testing suspend. The
package does not change the kernel, Device Tree, or phone partitions.
The source keeps Broadcom's additional linking exception text.

%prep
%autosetup -n linux-%{version} -p1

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

%check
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

%changelog
* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-7
- Keep one station interface for Phosh scan selection.
- Omit the Android NMI dummy interface and secondary station.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-6
- Build for kernel 32 with preserved bootloader radio addresses.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-5
- Use the verified Bluejay INTx line instead of the MSI line.
- Keep the current kernel and boot partitions for the external test.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-4
- Register and check the real PCI interrupt before firmware commands.
- Preserve explicit polling mode and report the interrupt state.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-3
- Disable automatic PCI loading for the initial firmware test.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-2
- Remove the invalid HSI2 syscon clock access.

* Mon Dec 21 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3-1
- Build the pinned Google vendor driver and matching PCIe support.
- Adapt the kernel APIs and keep the complete firmware protocol.
