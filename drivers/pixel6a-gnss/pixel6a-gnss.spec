# SPDX-License-Identifier: MIT
%global debug_package %{nil}
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}
Name:           pixel6a-gnss
Version:        7.3.0
Release:        8%{?dist}
Summary:        Manual Pixel 6a gnss preparation tests
License:        GPL-2.0-only AND MIT
URL:            https://github.com/BOPOHA/pixel6a-copr
Source0:        pixel6a_gnss.c
Source1:        pixel6a_gnss_node.c
Source2:        gnss.dtso
Source3:        build-overlay.py
Source4:        Kbuild
Source5:        README.md
Source6:        GPL-2.0-only.txt
Source7:        MIT-LICENSE
Source8:        test-ssi.py
Source9:        test-sync.py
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
Requires:       kernel-pixel6a >= 7.3.0-19

%description
Manual Bluejay SPI5 test node, GPIO reads, bounded MCU handshake, and
one SSI receive test. Optional startup and chip version checks use the
public BBD protocol. Firmware and automatic receiver startup stay disabled.

%prep
%setup -q -c -T
cp %{SOURCE0} %{SOURCE1} %{SOURCE2} %{SOURCE3} %{SOURCE4} %{SOURCE5} %{SOURCE6} %{SOURCE7} %{SOURCE8} %{SOURCE9} .

%build
python3 build-overlay.py
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 W=1 M="$PWD" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-gnss INSTALL_MOD_STRIP=1 \
    DEPMOD=/usr/bin/true modules_install
find %{buildroot} \( -name modules.order -o -name modules.builtin \) -delete
install -d %{buildroot}%{_prefix}/lib/modprobe.d
printf 'blacklist pixel6a_gnss\nblacklist pixel6a_gnss_node\n' > %{buildroot}%{_prefix}/lib/modprobe.d/pixel6a-gnss.conf

%check
python3 test-ssi.py
python3 test-sync.py
for module in pixel6a_gnss pixel6a_gnss_node; do
    test "$(modinfo -F vermagic "$module.ko" | cut -d ' ' -f1)" = '%{kver}'
    test -z "$(modinfo -F alias "$module.ko")"
done

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license GPL-2.0-only.txt MIT-LICENSE
%doc README.md
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-gnss/
%{_prefix}/lib/modprobe.d/pixel6a-gnss.conf

%changelog
* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-8
- Preserve BBD frames across SPI reads and multiple replies.
- Send one 32-byte autobaud sequence and allow three startup attempts.
- Add the optional public chip version request.
- Test framing, fragmentation, checksums, bounds, and timeouts.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-7
- Add a manual bounded BBD synchronization request and reply check.
- Test CRC, framing, write errors, and timeout handling.
- Require the kernel 19 SPI polling correction.
- Keep startup defaults and the firmware policy unchanged.

* Tue Dec 29 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-6
- Reject oversized payload-phase SSI lengths before accepting data.
- Test the receive function with invalid headers and transfer failures.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-5
- Enable the three checked GNSS supplies only for manual wake tests.
- Check supply voltages and restore supply state after each test.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-4
- Wait 250 ms after standby release, as stock GPS settings require.
- Check the driven GPIO values before the MCU handshake.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-3
- Use stock standby assertion and MCU request retries.
- Limit wake to 100 polls and 500 ms.
- Set the stock SPI feedback delay to one.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-2
- Require GPA6 GPIO direction reads from kernel release 4.
- Report each GPIO direction and logical value before the handshake.

* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
