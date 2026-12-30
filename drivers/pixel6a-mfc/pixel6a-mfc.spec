# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global upstream_version 7.3
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}
%global mfcdir drivers/media/platform/exynos
Name:           pixel6a-mfc
Version:        7.3.0
Release:        3%{?dist}
Summary:        GS101 hardware video decoder for Pixel 6a
License:        GPL-2.0-only AND GPL-2.0-or-later AND MIT
URL:            https://github.com/BOPOHA/pixel6a-copr
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{upstream_version}.tar.xz
Source1:        pixel6a-mfc.service
Source2:        pixel6a-mfc-start
Source3:        test-formats.py
Source4:        README.md
Patch1:         0001-import-stock-gs101-mfc.patch
Patch2:         0002-adapt-gs101-mfc-to-linux.patch
Patch3:         0003-mfc-use-bluejay-dma-domain.patch
Patch4:         0004-mfc-stateful-decoder.patch
Patch5:         0005-mfc-add-bluejay-power-and-sysmmu.patch
Patch6:         0006-mfc-limit-qualification-to-h264.patch
Patch7:         0007-mfc-enable-native-codecs.patch
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  dtc
BuildRequires:  python3
BuildRequires:  kmod
BuildRequires:  systemd-rpm-macros
Requires:       kernel-pixel6a-uname-r = %{kver}
Provides:       pixel6a-mfc-kernel51 = %{version}-%{release}
Obsoletes:      pixel6a-mfc-kernel51 < %{version}-%{release}
Requires:       kmod
Requires:       systemd-udev
%{?systemd_requires}

%description
The V4L2 stateful H.264, HEVC, VP8, and VP9 decoder, DMA helpers, and power domain for
Bluejay stable kernel. The service loads the modules when local firmware
is present. The package contains no firmware.

%prep
%autosetup -p1 -n linux-%{upstream_version}
cp %{SOURCE4} README.md

%build
support="$PWD/%{mfcdir}/mfc-support"
codec="$PWD/%{mfcdir}/mfc"
cp drivers/media/common/videobuf2/videobuf2-dma-sg.c "$support/"
dtc -q -@ -I dts -O dtb -o "$support/mfc-codec.dtbo" "$support/mfc-codec.dts"
python3 - "$support" <<'PY'
from pathlib import Path
import sys

support = Path(sys.argv[1])
overlay = (support / "mfc-codec.dtbo").read_bytes()
with (support / "mfc-dma-fdt.h").open("w") as header:
    header.write("static const unsigned char mfc_dma_fdt[] __aligned(8) = {\n")
    for index in range(0, len(overlay), 12):
        row = ", ".join(f"0x{byte:02x}" for byte in overlay[index:index + 12])
        header.write(f"\t{row},\n")
    header.write("};\n")
PY
make -j4 -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$support" \
    KCFLAGS="-I$PWD/include" modules
make -j4 -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$codec" \
    CONFIG_VIDEO_EXYNOS_MFC=m KBUILD_EXTRA_SYMBOLS="$support/Module.symvers" \
    KCFLAGS="-I$PWD/include -I$support/include -DCONFIG_SAMSUNG_IOMMU_MODULE=1" modules

%install
for source in mfc-support mfc; do
    make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
        M="$PWD/%{mfcdir}/$source" INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
        INSTALL_MOD_DIR=updates/pixel6a-mfc INSTALL_MOD_STRIP=1 \
        DEPMOD=/usr/bin/true modules_install
done
find %{buildroot} -name modules.order -o -name modules.builtin | xargs -r rm -f
install -Dpm 0644 %{SOURCE1} %{buildroot}%{_unitdir}/pixel6a-mfc.service
install -Dpm 0755 %{SOURCE2} %{buildroot}%{_libexecdir}/pixel6a-mfc-start

%check
python3 %{SOURCE3} %{mfcdir}/mfc/mfc_dec_v4l2.c
for name in mfc-ram-domain mfc-ram-sysmmu videobuf2-dma-sg; do
    test "$(modinfo -F vermagic %{mfcdir}/mfc-support/$name.ko | cut -d ' ' -f1)" = '%{kver}'
done
module=%{mfcdir}/mfc/exynos_mfc.ko
test "$(modinfo -F vermagic "$module" | cut -d ' ' -f1)" = '%{kver}'
modinfo -F depends "$module" | grep -Eq '(^|,)mfc[_-]ram[_-]sysmmu(,|$)'
test "$(modinfo -F firmware "$module")" = pixel6a-mfc/mfc_fw.bin
bash -n %{SOURCE2}

%post
/usr/sbin/depmod -a %{kver} || :

%preun
%systemd_preun pixel6a-mfc.service

%postun
/usr/sbin/depmod -a %{kver} || :
%systemd_postun pixel6a-mfc.service

%files
%doc README.md
%license COPYING LICENSES/preferred/GPL-2.0 LICENSES/preferred/MIT
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-mfc/
%{_unitdir}/pixel6a-mfc.service
%{_libexecdir}/pixel6a-mfc-start

%changelog
* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-3
- Enable native HEVC, VP8, and VP9 decoder formats.
- Apply the same codec limits to lookup and enumeration.
- Report dynamic resolution support for these stateful codecs.
- Keep separate read-only options for codec recovery.
- Test format limits and capture compatibility.

* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-2
- Use the stable kernel ABI in the decoder startup check.

* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
