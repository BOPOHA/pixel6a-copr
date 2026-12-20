%global debug_package %{nil}
%global kver 7.3.0-pixel6a.31.fc45.aarch64
%global driver_dir drivers/net/wireless/broadcom/brcm80211

Name:           pixel6a-wifi
Version:        7.3
Release:        22%{?dist}
Summary:        BCM4389 Wi-Fi driver test for Pixel 6a kernel 31
License:        ISC AND GPL-2.0-only
URL:            https://www.kernel.org/
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{version}.tar.xz
Source1:        test-wifi-windows.py
Source2:        test-wifi-msgbuf.py
Source3:        test-wifi-join.py
Source4:        test-wifi-dma.py
Patch26:        0026-wifi-add-bcm4389-c1-test-entry.patch
Patch28:        0028-wifi-use-bcm4389-sysmem-bank-fields.patch
Patch31:        0031-wifi-check-mapped-memory-dump-limit.patch
Patch32:        0032-wifi-use-bounded-bcm4389-memory-windows.patch
Patch33:        0033-wifi-request-bcm4389-backplane-power.patch
Patch34:        0034-wifi-skip-uninitialized-reset-work.patch
Patch35:        0035-wifi-set-bcm4389-h2d-message-epoch.patch
Patch36:        0036-wifi-reserve-bcm4389-control-buffer-ids.patch
Patch37:        0037-wifi-copy-detected-pcie-chip-identity.patch
Patch38:        0038-wifi-reserve-inflight-control-buffer-ids.patch
Patch39:        0039-wifi-use-bcm4389-extended-join-v1.patch
Patch40:        0040-wifi-set-bcm4389-ring-phase.patch
Patch41:        0041-wifi-report-bcm4389-ring-state.patch
Patch44:        0044-wifi-initialize-bcm4389-flow-create.patch
Patch46:        0046-wifi-use-bcm4389-transmit-flow-header.patch
Patch47:        0047-wifi-use-bcm4389-host-ready-value.patch
Patch51:        0051-wifi-preserve-bcm4389-scb-fields.patch
Patch53:        0053-wifi-exclude-bcm4389-receive-packet-id-zero.patch
Patch54:        0054-wifi-order-bcm4389-dma-index-access.patch
ExclusiveArch:  aarch64

BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  lld
BuildRequires:  llvm
BuildRequires:  make
BuildRequires:  kmod
BuildRequires:  python3
BuildRequires:  glibc-devel
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kmod

%description
The brcmfmac and brcmutil module test for BCM4389 on Pixel 6a.
The package uses the exact kernel 31 development files. It rebuilds
only the Wi-Fi modules. It does not change the kernel or Device Tree.
Test with USB SSH and timed recovery. Firmware remains a private input.
Scan, association, DHCP, direct IP HTTP, and ping passed in release 13.
A large transfer still filled the transmit ring. Releases 10 and 12
trapped in version 7 host setup. The firmware checks host-ready bit 0x400.
Release 21 passed initial IP and Google requests, but repeated traffic
failed. This candidate orders DMA index access for BCM4389. It adds
current firmware index reports without changing cached ring pointers.
Stable data transfer remains pending.

%prep
%autosetup -n linux-%{version} -p1

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 CONFIG_BRCMDBG=y M="$PWD/%{driver_dir}" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 CONFIG_BRCMDBG=y M="$PWD/%{driver_dir}" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} INSTALL_MOD_DIR=updates/pixel6a-wifi \
    INSTALL_MOD_STRIP=1 DEPMOD=/usr/bin/true modules_install

%check
python3 %{SOURCE4} %{driver_dir}/brcmfmac/pcie.c --cc clang
python3 %{SOURCE1} %{driver_dir}/brcmfmac/pcie.c --cc clang
python3 %{SOURCE2} %{driver_dir}/brcmfmac/msgbuf.c \
    --pcie-source %{driver_dir}/brcmfmac/pcie.c --cc clang
python3 %{SOURCE3} %{driver_dir}/brcmfmac/cfg80211.c \
    %{driver_dir}/brcmfmac/fwil_types.h --cc clang
test -s %{driver_dir}/brcmfmac/brcmfmac.ko
test -s %{driver_dir}/brcmutil/brcmutil.ko
for module in %{driver_dir}/brcmfmac/brcmfmac.ko %{driver_dir}/brcmutil/brcmutil.ko; do
    test "$(modinfo -F vermagic "$module" | cut -d ' ' -f 1)" = "%{kver}"
done

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license COPYING
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-wifi/

%changelog
* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-22
- Order BCM4389 DMA index access and report current firmware indices.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-21
- Exclude BCM4389 receive packet ID zero and reserve one extra ID.
- Use the release 19 start path for the traffic test.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-20
- Test host ready before receive buffer posts with IRQs masked.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-19
- Preserve BCM4389 version 7 SCB fields without host version changes.
- Keep the working firmware start path and existing doorbells.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-18
- Match BCM4389 host IPC version 6 with completion ring sizes.
- Keep the trap buffer and correct shared fields without host-ready gating.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-17
- Isolate legacy doorbells against the working firmware start path.
- Exclude the failed version 7 host capability and trap buffer test.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-16
- Use legacy BCM4389 submission and host-ready doorbell registers.
- Keep the interrupt register setup and other chips unchanged.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-15
- Supply the required BCM4389 version 7 host-ready capability.
- Keep the trap buffer and correct shared fields with supported wake mode.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-14
- Use the Google BCM4389 host-ready value with the existing support guard.
- Keep other chips and host capability fields unchanged.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-13
- Exclude the failed version 7 shared buffer test.
- Request the BCM4389 flow phase mode and use its transmit header.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-12
- Provide the BCM4389 version 7 host trap buffer and shared fields.
- Preserve the legacy buffer path for other chips and versions.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-11
- Remove the failed TCM index and host capability tests.
- Initialize BCM4389 flow creation fields in reused control slots.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-10
- Test the active protocol version and phase capability on BCM4389.
- Advertise no out-of-band device wake and restore DMA index selection.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-9
- Test the existing TCM ring index path for BCM4389.
- Check both DMA index sizes and other chip behavior.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-8
- Enable the existing driver debugfs reports for the transfer test.
- Report BCM4389 receive buffer counts and per-ring message state.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-7
- Set the BCM4389 submission phase bit on each ring wrap.
- Test phase wrap, separate rings, and other header flags.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-6
- Convert BCM4389 requests to the extended join v1 layout.
- Test join message offsets, lengths, and error paths.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-5
- Reserve IDs for both posted and in-flight control buffers.
- Log firmware command rejection without command payloads.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-4
- Copy the detected PCIe chip ID and revision into the bus fields.
- Test chip identity initialization with the message helpers.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-3
- Set the BCM4389 host message epoch for each submission ring.
- Reserve receive packet IDs for control buffers.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-2
- Request BCM4389 backplane power and set coherent BAR access.
- Check reset work initialization before cancellation.

* Sun Dec 20 2026 Fedora Pixel 6a contributors - 7.3-1
- Build BCM4389 Wi-Fi modules against the matching kernel 31 files.
- Use bounded PCI memory windows for firmware and runtime access.
