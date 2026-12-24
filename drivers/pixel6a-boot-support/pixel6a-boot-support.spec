# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global module_dir %{_prefix}/lib/dracut/modules.d/95pixel6a

Name:           pixel6a-boot-support
Version:        1
Release:        6%{?dist}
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
BuildRequires:  bash
BuildRequires:  NetworkManager
BuildRequires:  systemd-rpm-macros
Requires:       bash
Requires:       coreutils
Requires:       dracut
Requires:       iproute
Requires:       kernel-pixel6a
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

%check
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
%{_presetdir}/80-pixel6a-boot.preset

%changelog
* Thu Dec 24 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1-6
- Check the final root parameter after the bootloader adds its parameters.
- Verify userdata before the initramfs root filesystem check.

* Thu Dec 24 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1-5
- Use the required USB interface name pattern before gadget binding.

* Thu Dec 24 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1-4
- Create the SSH privilege separation directory in the initramfs.

* Thu Dec 24 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1-3
- Add public key SSH to the initramfs for boot diagnostics.

* Thu Dec 24 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1-2
- Use PARTLABEL=userdata for root verification.

* Thu Dec 24 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1-1
- Package USB networking and root verification for Fedora images.
