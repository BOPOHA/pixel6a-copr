# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global module_dir %{_prefix}/lib/dracut/modules.d/95pixel6a

Name:           pixel6a-boot-support
Version:        1.0
Release:        2%{?dist}
Summary:        USB networking and root checks for Pixel 6a
License:        MIT
URL:            https://github.com/BOPOHA/pixel6a-copr
BuildArch:      noarch
Source0:        module-setup.sh
Source1:        verify-root.sh
Source2:        pixel6a-verify-root.service
Source3:        pixel6a-usb-initrd.service
Source4:        verify-root.conf
Source5:        99-pixel6a-storage-initrd.rules
Source6:        pixel6a-usb
Source7:        pixel6a-usb.service
Source8:        pixel6a-usb.nmconnection
Source9:        99-pixel6a-storage.rules
Source10:       95-pixel6a.conf
Source11:       80-pixel6a-boot.preset
Source12:       MIT-LICENSE
Source13:       pixel6a-sshd.service
Source14:       sshd_config
Source15:       firmware-modules.conf
Source16:       70-pixel6a-firmware.conf
BuildRequires:  bash
BuildRequires:  NetworkManager
BuildRequires:  systemd-rpm-macros
Requires:       bash
Requires:       coreutils
Requires:       dracut
Requires:       iproute
Requires:       kernel-pixel6a >= 7.3.0-1
Requires:       kmod
Requires:       NetworkManager
Requires:       openssh-server
Requires:       systemd
Requires:       systemd-udev
Requires:       util-linux

%description
Start USB networking in the initramfs and the installed Fedora system.
Check the userdata partition before filesystem checks or writes.
The image builder creates the initramfs for its installed kernel.
An authorized public key enables SSH in the initramfs.

%prep
%setup -q -c -T
cp -p "%{SOURCE12}" MIT-LICENSE

%install
install -D -m 0755 "%{SOURCE0}" "%{buildroot}%{module_dir}/module-setup.sh"
install -D -m 0755 "%{SOURCE1}" "%{buildroot}%{module_dir}/verify-root.sh"
install -D -m 0644 "%{SOURCE2}" "%{buildroot}%{module_dir}/pixel6a-verify-root.service"
install -D -m 0644 "%{SOURCE3}" "%{buildroot}%{module_dir}/pixel6a-usb.service"
install -D -m 0644 "%{SOURCE4}" "%{buildroot}%{module_dir}/verify-root.conf"
install -D -m 0644 "%{SOURCE5}" "%{buildroot}%{module_dir}/99-pixel6a-storage.rules"
install -D -m 0755 "%{SOURCE6}" "%{buildroot}%{_libexecdir}/pixel6a-usb"
install -D -m 0644 "%{SOURCE7}" "%{buildroot}%{_unitdir}/pixel6a-usb.service"
install -D -m 0600 "%{SOURCE8}" "%{buildroot}%{_sysconfdir}/NetworkManager/system-connections/pixel6a-usb.nmconnection"
install -D -m 0644 "%{SOURCE9}" "%{buildroot}%{_udevrulesdir}/99-pixel6a-storage.rules"
install -D -m 0644 "%{SOURCE10}" "%{buildroot}%{_prefix}/lib/dracut/dracut.conf.d/95-pixel6a.conf"
install -D -m 0644 "%{SOURCE11}" "%{buildroot}%{_presetdir}/80-pixel6a-boot.preset"
install -D -m 0644 "%{SOURCE13}" "%{buildroot}%{module_dir}/pixel6a-sshd.service"
install -D -m 0644 "%{SOURCE14}" "%{buildroot}%{module_dir}/sshd_config"

. "%{SOURCE15}"
printf 'omit_drivers+=" %s "\n' "$firmware_modules" >> "%{buildroot}%{_prefix}/lib/dracut/dracut.conf.d/95-pixel6a.conf"
install -D -m 0644 "%{SOURCE16}" "%{buildroot}%{_prefix}/lib/modprobe.d/70-pixel6a-firmware.conf"
for module in $firmware_modules; do
    printf 'blacklist %s\n' "$module" >> "%{buildroot}%{_prefix}/lib/modprobe.d/70-pixel6a-firmware.conf"
done

%check
bash -n "%{SOURCE15}"
bash -n "%{buildroot}%{module_dir}/module-setup.sh"
bash -n "%{buildroot}%{module_dir}/verify-root.sh"
bash -n "%{buildroot}%{_libexecdir}/pixel6a-usb"
nmcli --offline connection modify connection.id 'Pixel 6a USB' \
    < "%{buildroot}%{_sysconfdir}/NetworkManager/system-connections/pixel6a-usb.nmconnection" > /dev/null

%post
%systemd_post pixel6a-usb.service

%preun
%systemd_preun pixel6a-usb.service

%postun
%systemd_postun pixel6a-usb.service

%files
%license MIT-LICENSE
%{module_dir}/
%{_libexecdir}/pixel6a-usb
%{_unitdir}/pixel6a-usb.service
%config(noreplace) %attr(0600,root,root) %{_sysconfdir}/NetworkManager/system-connections/pixel6a-usb.nmconnection
%{_udevrulesdir}/99-pixel6a-storage.rules
%{_prefix}/lib/dracut/dracut.conf.d/95-pixel6a.conf
%{_prefix}/lib/modprobe.d/70-pixel6a-firmware.conf
%{_presetdir}/80-pixel6a-boot.preset

%changelog
* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-2
- Generate initramfs and root firmware loading rules from one module list.
- Own the UFS driver selection in the boot support package.
* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-1
- Use stable package names and the exact kernel ABI.
