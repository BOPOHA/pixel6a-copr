# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}

Name:           pixel6a-runtime
Version:        1
Release:        1%{?dist}
Summary:        Protected battery and Wi-Fi startup for Pixel 6a
License:        MIT
URL:            https://github.com/BOPOHA/pixel6a-copr
BuildArch:      noarch
Source0:        battery-setup.sh
Source1:        wifi-setup.sh
Source2:        charge-policy
Source3:        pixel6a-battery-setup.service
Source4:        pixel6a-wifi-setup.service
Source5:        pixel6a-charge-policy.service
Source6:        pixel6a-charge-policy.timer
Source7:        80-pixel6a-runtime.preset
Source8:        MIT-LICENSE
BuildRequires:  bash
BuildRequires:  systemd-rpm-macros
Requires:       bash
Requires:       coreutils
Requires:       kmod
Requires:       NetworkManager
Requires:       openssh-server
Requires:       phosh
Requires:       procps-ng
Requires:       python3
Requires:       systemd
Requires:       util-linux
Requires:       pixel6a-battery-kernel51 >= 7.3-2
Requires:       pixel6a-wifi-vendor-kernel51 >= 7.3-7.2

%description
Initialize the stock battery gauge with all model and calibration checks.
Keep charging inhibited when battery data are missing or invalid.
Stop charging at 80 percent. Resume below 78 percent when temperature permits.
Start the packaged Wi-Fi driver with one station interface.
The owner supplies stock radio firmware locally and selects a network.
The RPM contains no firmware, credentials, or device calibration records.

%prep
%setup -q -c -T
cp -p "%{SOURCE8}" MIT-LICENSE

%install
install -D -m 0755 "%{SOURCE0}" "%{buildroot}%{_libexecdir}/pixel6a/battery-setup.sh"
install -D -m 0755 "%{SOURCE1}" "%{buildroot}%{_libexecdir}/pixel6a/wifi-setup.sh"
install -D -m 0755 "%{SOURCE2}" "%{buildroot}%{_libexecdir}/pixel6a/charge-policy"
install -D -m 0644 "%{SOURCE3}" "%{buildroot}%{_unitdir}/pixel6a-battery-setup.service"
install -D -m 0644 "%{SOURCE4}" "%{buildroot}%{_unitdir}/pixel6a-wifi-setup.service"
install -D -m 0644 "%{SOURCE5}" "%{buildroot}%{_unitdir}/pixel6a-charge-policy.service"
install -D -m 0644 "%{SOURCE6}" "%{buildroot}%{_unitdir}/pixel6a-charge-policy.timer"
install -D -m 0644 "%{SOURCE7}" "%{buildroot}%{_presetdir}/80-pixel6a-runtime.preset"

%check
bash -n "%{buildroot}%{_libexecdir}/pixel6a/battery-setup.sh"
bash -n "%{buildroot}%{_libexecdir}/pixel6a/wifi-setup.sh"
bash -n "%{buildroot}%{_libexecdir}/pixel6a/charge-policy"

%post
%systemd_post pixel6a-battery-setup.service pixel6a-wifi-setup.service pixel6a-charge-policy.timer

%preun
%systemd_preun pixel6a-battery-setup.service pixel6a-wifi-setup.service pixel6a-charge-policy.timer

%postun
%systemd_postun pixel6a-battery-setup.service pixel6a-wifi-setup.service pixel6a-charge-policy.timer

%files
%license MIT-LICENSE
%{_libexecdir}/pixel6a/battery-setup.sh
%{_libexecdir}/pixel6a/wifi-setup.sh
%{_libexecdir}/pixel6a/charge-policy
%{_unitdir}/pixel6a-battery-setup.service
%{_unitdir}/pixel6a-wifi-setup.service
%{_unitdir}/pixel6a-charge-policy.service
%{_unitdir}/pixel6a-charge-policy.timer
%{_presetdir}/80-pixel6a-runtime.preset

%changelog
* Thu Dec 24 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1-1
- Package protected battery startup and the 80 percent charge policy.
- Start Wi-Fi without a private network profile.
