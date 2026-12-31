# SPDX-License-Identifier: MIT
%global debug_package %{nil}
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}
Name:           pixel6a-power
Version:        7.3.0
Release:        6%{?dist}
Summary:        Checked GS101 local power domains for Pixel 6a
License:        GPL-2.0-only AND MIT
URL:            https://github.com/BOPOHA/pixel6a-copr
Source0:        pixel6a_gdc_power.c
Source1:        Kbuild
Source2:        README.md
Source3:        GPL-2.0-only.txt
Source4:        MIT-LICENSE
Source5:        test-power.py
Source6:        gdc-save.h
Source7:        gdc.dtso
Source8:        embed-power-dtb.py
Source9:        test-power.c
Source10:       source-audit.json
Source11:       power-domain.h
Source12:       pixel6a_mcsc_power.c
Source13:       mcsc-save.h
Source14:       mcsc.dtso
Source15:       mcsc-source-audit.json
Source16:       pixel6a_bo_power.c
Source17:       bo-save.h
Source18:       bo.dtso
Source19:       bo-source-audit.json
Source20:       pixel6a_g3aa_power.c
Source21:       g3aa-save.h
Source22:       g3aa.dtso
Source23:       g3aa-source-audit.json
Source24:       pixel6a_tnr_power.c
Source25:       tnr-save.h
Source26:       tnr.dtso
Source27:       tnr-source-audit.json
Source28:       test-tnr-condition.py
Source29:       pixel6a_tpu_power.c
Source30:       tpu-save.h
Source31:       tpu.dtso
Source32:       tpu-source-audit.json
Source33:       test-tpu-restore.py
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  kernel-pixel6a-devel >= 7.3.0-21
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
BuildRequires:  python3
BuildRequires:  dtc
BuildRequires:  compiler-rt
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kernel-pixel6a >= 7.3.0-21
Requires:       kmod

%description
Checked GS101 GDC, MCSC, BO, G3AA, TNR, and TPU genpd providers. Each module starts with an
active consumer reference and rejects automatic power-off before a runtime
request. Shared callbacks save the complete public context, use the stock
secure sequence, check status, and verify restoration. Probes require
enable=1 and Bluejay. No firmware or automatic startup is included.

%prep
%setup -q -c -T
cp %{SOURCE0} %{SOURCE1} %{SOURCE2} %{SOURCE3} %{SOURCE4} %{SOURCE5} %{SOURCE6} %{SOURCE7} %{SOURCE8} %{SOURCE9} %{SOURCE10} %{SOURCE11} %{SOURCE12} %{SOURCE13} %{SOURCE14} %{SOURCE15} %{SOURCE16} %{SOURCE17} %{SOURCE18} %{SOURCE19} %{SOURCE20} %{SOURCE21} %{SOURCE22} %{SOURCE23} %{SOURCE24} %{SOURCE25} %{SOURCE26} %{SOURCE27} %{SOURCE28} %{SOURCE29} %{SOURCE30} %{SOURCE31} %{SOURCE32} %{SOURCE33} .

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 W=1 M="$PWD" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-power INSTALL_MOD_STRIP=1 \
    DEPMOD=/usr/bin/true modules_install
find %{buildroot} \( -name modules.order -o -name modules.builtin \) -delete
install -d %{buildroot}%{_prefix}/lib/modprobe.d
printf 'blacklist pixel6a_gdc_power\nblacklist pixel6a_mcsc_power\nblacklist pixel6a_bo_power\nblacklist pixel6a_g3aa_power\nblacklist pixel6a_tnr_power\nblacklist pixel6a_tpu_power\n' > %{buildroot}%{_prefix}/lib/modprobe.d/pixel6a-power.conf

%check
python3 test-power.py
python3 test-tnr-condition.py
python3 test-tpu-restore.py
for module in pixel6a_gdc_power pixel6a_mcsc_power pixel6a_bo_power pixel6a_g3aa_power pixel6a_tnr_power pixel6a_tpu_power; do
    test "$(modinfo -F vermagic "$module.ko" | cut -d ' ' -f1)" = '%{kver}'
    test -z "$(modinfo -F alias "$module.ko")"
done

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license GPL-2.0-only.txt MIT-LICENSE
%doc README.md source-audit.json mcsc-source-audit.json bo-source-audit.json g3aa-source-audit.json tnr-source-audit.json tpu-source-audit.json
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-power/
%{_prefix}/lib/modprobe.d/pixel6a-power.conf

%changelog
* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-6
- Add the complete public TPU context and ordered PLL lock check.
- Test failed restoration and keep startup policy in runtime.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-5
- Add complete TNR context and both public conditional QCH writes.
- Read the condition through the existing OTP driver.
- Restore context after a failed pre-off step.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-4
- Add the complete public G3AA power sequence and context checks.
- Use the shared callbacks and keep startup policy separate.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-3
- Add the complete public BO power sequence and context checks.
- Use the shared checked callbacks and keep startup policy separate.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-2
- Add the complete public MCSC power sequence and context checks.
- Share the checked callbacks between GDC and MCSC.
- Keep startup policy in the runtime package.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Add the complete public GDC power sequence and context checks.
- Reject early power-off and restore failed manual requests.
- Keep automatic startup disabled during qualification.
