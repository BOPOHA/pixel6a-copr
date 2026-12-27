# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global upstream_version 7.3
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}

Name:           pixel6a-amplifiers
Version:        7.3.0
Release:        2%{?dist}
Summary:        Protected CS35L41 speaker drivers for Pixel 6a
License:        GPL-2.0-only
URL:            https://android.googlesource.com/kernel/google-modules/amplifiers/
Source0:        https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-%{upstream_version}.tar.xz
Source1:        bluejay-speakers.dts
Source2:        pixel6a_speaker_node.c
Source3:        prepare-speaker-node.sh
Patch76:        0076-amplifiers-import-google-cs35l41.patch
Patch77:        0077-amplifiers-adapt-linux73-build.patch
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
BuildRequires:  dtc
BuildRequires:  python3
BuildRequires:  glibc-devel
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       pixel6a-aoc-uname-r = %{kver}
Requires:       kmod
Provides:       pixel6a-amplifiers-uname-r = %{kver}

# Replace the previous package name during an RPM upgrade.
Provides:       pixel6a-amplifiers-kernel51 = %{version}-%{release}
Obsoletes:      pixel6a-amplifiers-kernel51 < %{version}-%{release}

%description
Pinned Google CS35L41 SPI amplifiers and DSP firmware controls.
Keep protection firmware and verified factory calibration before speaker
output. The Bluejay overlay uses AOC EP2 for speaker playback and EP1
for microphone capture. Add EP5 playback and EP4 capture for direct modem
audio. The package contains no firmware or calibration data.

%prep
%autosetup -n linux-%{upstream_version} -p1

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/drivers/soc/google/amplifiers"  modules

bash %{SOURCE3} %{SOURCE1} %{SOURCE2} "$PWD/pixel6a-speaker"
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/pixel6a-speaker" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/drivers/soc/google/amplifiers"  \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} INSTALL_MOD_DIR=updates/pixel6a-amplifiers \
    INSTALL_MOD_STRIP=1 DEPMOD=/usr/bin/true modules_install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 \
    M="$PWD/pixel6a-speaker" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} INSTALL_MOD_DIR=updates/pixel6a-amplifiers \
    INSTALL_MOD_STRIP=1 DEPMOD=/usr/bin/true modules_install
find %{buildroot} -name modules.order -o -name modules.builtin | xargs -r rm -f

%check
for module in drivers/soc/google/amplifiers/*.ko pixel6a-speaker/pixel6a_speaker_node.ko; do
    test "$(modinfo -F vermagic "$module" | cut -d ' ' -f 1)" = '%{kver}'
done

overlay=pixel6a-speaker/bluejay-speakers.dtbo
links=/fragment@0/__overlay__/pixel6a-aoc-card/dai_link
test "$(fdtget "$overlay" "$links/fe_ep2_rx" dai-name)" = audio_playback1
test "$(fdtget -t u "$overlay" "$links/fe_ep2_rx" id)" = 1
test "$(fdtget "$overlay" "$links/fe_ep1_tx" dai-name)" = audio_capture0

test "$(fdtget "$overlay" "$links/fe_ep5_rx" id)" = 4
test "$(fdtget -t x "$overlay" "$links/fe_ep4_tx" id)" = 40000003
test "$(fdtget "$overlay" /fragment@0/__overlay__/pixel6a-aoc-voice compatible)" = google-aoc-snd-voice

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license COPYING
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-amplifiers/

%changelog
* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-2
- Add the native modem call endpoints to the AOC card.

* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
