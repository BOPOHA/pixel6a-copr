# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}

Name:           pixel6a-runtime
Version:        1
Release:        9%{?dist}
Summary:        Protected hardware startup for Pixel 6a
License:        MIT
URL:            https://github.com/BOPOHA/pixel6a-copr
BuildArch:      noarch
Source0:        80-pixel6a-runtime.preset
Source1:        MIT-LICENSE
Source2:        apply-speaker-calibration.py
Source3:        audio-setup.sh
Source4:        audio-state.py
Source5:        battery-setup.sh
Source6:        bluetooth-setup.sh
Source7:        camera-gpio-setup.sh
Source8:        charge-policy
Source9:        cpu-guard.py
Source10:        cpu-limit.sh
Source11:        cpu-setup.sh
Source12:        desktop-environment.sh
Source13:        desktop-session.sh
Source14:        display-setup.sh
Source15:        display-wake.py
Source16:        display-wake.sh
Source17:        gpio-chip-check.py
Source18:        gpu-monitor.sh
Source19:        gpu-setup.sh
Source20:        media-keys.py
Source21:        media-keys.sh
Source22:        nfc-setup.sh
Source23:        pixel6a-audio-ready.service
Source24:        pixel6a-audio-setup.service
Source25:        pixel6a-audio-state.service
Source26:        pixel6a-battery-setup.service
Source27:        pixel6a-bluetooth-setup.service
Source28:        pixel6a-camera-gpio-setup.service
Source29:        pixel6a-charge-policy.service
Source30:        pixel6a-charge-policy.timer
Source31:        pixel6a-cpu-guard.service
Source32:        pixel6a-cpu-setup.service
Source33:        pixel6a-display-setup.service
Source34:        pixel6a-display-wake.service
Source35:        pixel6a-gpu-monitor.service
Source36:        pixel6a-gpu-setup.service
Source37:        pixel6a-media-keys.service
Source38:        pixel6a-nfc-setup.service
Source39:        pixel6a-wifi-setup.service
Source40:        prepare-dsi-overlay.py
Source41:        prepare-gpu-overlay.py
Source42:        wifi-setup.sh
Source43:        read-stock-vendor.py
Source44:        extract-firmware.py
Source45:        pixel6a-firmware.service
Source46:        70-pixel6a-firmware.conf
Source47:        10-pixel6a-firmware.conf
Source48:        test-firmware.py
Source49:        mark-boot-success.py
Source50:        pixel6a-boot-success.service
Source51:        test-boot-success.py
BuildRequires:  python3
BuildRequires:  bash
BuildRequires:  systemd-rpm-macros
BuildRequires:  e2fsprogs
Requires:       bash
Requires:       coreutils
Requires:       diffutils
Requires:       e2fsprogs
Requires:       kmod
Requires:       NetworkManager
Requires:       openssh-server
Requires:       phosh
Requires:       procps-ng
Requires:       python3
Requires:       systemd
Requires:       util-linux
Requires:       alsa-utils
Requires:       bluez
Requires:       dbus-tools
Requires:       pipewire-utils
Requires:       python3-gobject
Requires:       pixel6a-runtime-modules >= 1-2
Requires:       pixel6a-amplifiers-kernel51 >= 7.3-2
Requires:       pixel6a-bluetooth-input-kernel51
Requires:       pixel6a-camera-gpio-kernel51
Requires:       pixel6a-display-native-kernel51 >= 7.3-6
Requires:       pixel6a-gpu-kernel51 >= 7.3-2
Requires:       pixel6a-mesa-g78 >= 26.3.2-5
Requires:       pixel6a-nfc-kernel51
Requires:       pixel6a-battery-kernel51 >= 7.3-2
Requires:       pixel6a-wifi-vendor-kernel51 >= 7.3-7.2

%description
Initialize the stock battery gauge with all model and calibration checks.
Keep charging inhibited when battery data are missing or invalid.
Stop charging at 80 percent. Resume below 78 percent when temperature permits.
Start protected CPU, audio, Bluetooth, native display, GPU, NFC, and camera
hardware through the existing signed driver RPMs.
Start the packaged Wi-Fi driver with one station interface.
Extract retained stock firmware on the phone before hardware startup.
Confirm the healthy installed boot slot through checked Pixel metadata.
The image build needs no local firmware files. The owner selects a network.
The RPM contains no firmware, credentials, or device calibration records.

%prep
%setup -q -c -T
cp -p %{sources} .

%install
install -D -m 0644 80-pixel6a-runtime.preset "%{buildroot}%{_presetdir}/80-pixel6a-runtime.preset"
install -D -m 0755 apply-speaker-calibration.py "%{buildroot}%{_libexecdir}/pixel6a/apply-speaker-calibration.py"
install -D -m 0755 audio-setup.sh "%{buildroot}%{_libexecdir}/pixel6a/audio-setup.sh"
install -D -m 0755 audio-state.py "%{buildroot}%{_libexecdir}/pixel6a/audio-state.py"
install -D -m 0755 battery-setup.sh "%{buildroot}%{_libexecdir}/pixel6a/battery-setup.sh"
install -D -m 0755 bluetooth-setup.sh "%{buildroot}%{_libexecdir}/pixel6a/bluetooth-setup.sh"
install -D -m 0755 camera-gpio-setup.sh "%{buildroot}%{_libexecdir}/pixel6a/camera-gpio-setup.sh"
install -D -m 0755 charge-policy "%{buildroot}%{_libexecdir}/pixel6a/charge-policy"
install -D -m 0755 cpu-guard.py "%{buildroot}%{_libexecdir}/pixel6a/cpu-guard.py"
install -D -m 0755 cpu-limit.sh "%{buildroot}%{_libexecdir}/pixel6a/cpu-limit.sh"
install -D -m 0755 cpu-setup.sh "%{buildroot}%{_libexecdir}/pixel6a/cpu-setup.sh"
install -D -m 0755 desktop-environment.sh "%{buildroot}%{_libexecdir}/pixel6a/desktop-environment.sh"
install -D -m 0755 desktop-session.sh "%{buildroot}%{_libexecdir}/pixel6a/desktop-session.sh"
install -D -m 0755 display-setup.sh "%{buildroot}%{_libexecdir}/pixel6a/display-setup.sh"
install -D -m 0755 display-wake.py "%{buildroot}%{_libexecdir}/pixel6a/display-wake.py"
install -D -m 0755 display-wake.sh "%{buildroot}%{_libexecdir}/pixel6a/display-wake.sh"
install -D -m 0755 gpio-chip-check.py "%{buildroot}%{_libexecdir}/pixel6a/gpio-chip-check.py"
install -D -m 0755 gpu-monitor.sh "%{buildroot}%{_libexecdir}/pixel6a/gpu-monitor.sh"
install -D -m 0755 gpu-setup.sh "%{buildroot}%{_libexecdir}/pixel6a/gpu-setup.sh"
install -D -m 0755 media-keys.py "%{buildroot}%{_libexecdir}/pixel6a/media-keys.py"
install -D -m 0755 media-keys.sh "%{buildroot}%{_libexecdir}/pixel6a/media-keys.sh"
install -D -m 0755 nfc-setup.sh "%{buildroot}%{_libexecdir}/pixel6a/nfc-setup.sh"
install -D -m 0644 pixel6a-audio-ready.service "%{buildroot}%{_unitdir}/pixel6a-audio-ready.service"
install -D -m 0644 pixel6a-audio-setup.service "%{buildroot}%{_unitdir}/pixel6a-audio-setup.service"
install -D -m 0644 pixel6a-audio-state.service "%{buildroot}%{_unitdir}/pixel6a-audio-state.service"
install -D -m 0644 pixel6a-battery-setup.service "%{buildroot}%{_unitdir}/pixel6a-battery-setup.service"
install -D -m 0644 pixel6a-bluetooth-setup.service "%{buildroot}%{_unitdir}/pixel6a-bluetooth-setup.service"
install -D -m 0644 pixel6a-camera-gpio-setup.service "%{buildroot}%{_unitdir}/pixel6a-camera-gpio-setup.service"
install -D -m 0644 pixel6a-charge-policy.service "%{buildroot}%{_unitdir}/pixel6a-charge-policy.service"
install -D -m 0644 pixel6a-charge-policy.timer "%{buildroot}%{_unitdir}/pixel6a-charge-policy.timer"
install -D -m 0644 pixel6a-cpu-guard.service "%{buildroot}%{_unitdir}/pixel6a-cpu-guard.service"
install -D -m 0644 pixel6a-cpu-setup.service "%{buildroot}%{_unitdir}/pixel6a-cpu-setup.service"
install -D -m 0644 pixel6a-display-setup.service "%{buildroot}%{_unitdir}/pixel6a-display-setup.service"
install -D -m 0644 pixel6a-display-wake.service "%{buildroot}%{_unitdir}/pixel6a-display-wake.service"
install -D -m 0644 pixel6a-gpu-monitor.service "%{buildroot}%{_unitdir}/pixel6a-gpu-monitor.service"
install -D -m 0644 pixel6a-gpu-setup.service "%{buildroot}%{_unitdir}/pixel6a-gpu-setup.service"
install -D -m 0644 pixel6a-media-keys.service "%{buildroot}%{_unitdir}/pixel6a-media-keys.service"
install -D -m 0644 pixel6a-nfc-setup.service "%{buildroot}%{_unitdir}/pixel6a-nfc-setup.service"
install -D -m 0644 pixel6a-wifi-setup.service "%{buildroot}%{_unitdir}/pixel6a-wifi-setup.service"
install -D -m 0755 prepare-dsi-overlay.py "%{buildroot}%{_libexecdir}/pixel6a/prepare-dsi-overlay.py"
install -D -m 0755 prepare-gpu-overlay.py "%{buildroot}%{_libexecdir}/pixel6a/prepare-gpu-overlay.py"
install -D -m 0755 wifi-setup.sh "%{buildroot}%{_libexecdir}/pixel6a/wifi-setup.sh"

install -D -m 0755 read-stock-vendor.py "%{buildroot}%{_libexecdir}/pixel6a/read-stock-vendor.py"
install -D -m 0755 extract-firmware.py "%{buildroot}%{_libexecdir}/pixel6a/extract-firmware.py"
install -D -m 0644 pixel6a-firmware.service "%{buildroot}%{_unitdir}/pixel6a-firmware.service"
install -D -m 0644 70-pixel6a-firmware.conf "%{buildroot}%{_prefix}/lib/modprobe.d/70-pixel6a-firmware.conf"
install -D -m 0755 mark-boot-success.py "%{buildroot}%{_libexecdir}/pixel6a/mark-boot-success.py"
install -D -m 0644 pixel6a-boot-success.service "%{buildroot}%{_unitdir}/pixel6a-boot-success.service"
for service in pixel6a-audio-setup pixel6a-wifi-setup pixel6a-bluetooth-setup pixel6a-mfc; do
    install -D -m 0644 10-pixel6a-firmware.conf "%{buildroot}%{_unitdir}/$service.service.d/10-pixel6a-firmware.conf"
done

%check
for script in *.sh charge-policy; do bash -n "$script"; done
python3 - <<'PYTHON'
import ast
from pathlib import Path
for script in Path('.').glob('*.py'):
    ast.parse(script.read_text(), filename=str(script))
PYTHON
python3 test-firmware.py
python3 test-boot-success.py

%post
%systemd_post pixel6a-boot-success.service pixel6a-firmware.service pixel6a-audio-ready.service pixel6a-audio-setup.service pixel6a-audio-state.service pixel6a-battery-setup.service pixel6a-bluetooth-setup.service pixel6a-camera-gpio-setup.service pixel6a-charge-policy.service pixel6a-charge-policy.timer pixel6a-cpu-guard.service pixel6a-cpu-setup.service pixel6a-display-setup.service pixel6a-display-wake.service pixel6a-gpu-monitor.service pixel6a-gpu-setup.service pixel6a-media-keys.service pixel6a-nfc-setup.service pixel6a-wifi-setup.service

%preun
%systemd_preun pixel6a-boot-success.service pixel6a-firmware.service pixel6a-audio-ready.service pixel6a-audio-setup.service pixel6a-audio-state.service pixel6a-battery-setup.service pixel6a-bluetooth-setup.service pixel6a-camera-gpio-setup.service pixel6a-charge-policy.service pixel6a-charge-policy.timer pixel6a-cpu-guard.service pixel6a-cpu-setup.service pixel6a-display-setup.service pixel6a-display-wake.service pixel6a-gpu-monitor.service pixel6a-gpu-setup.service pixel6a-media-keys.service pixel6a-nfc-setup.service pixel6a-wifi-setup.service

%postun
%systemd_postun pixel6a-boot-success.service pixel6a-firmware.service pixel6a-audio-ready.service pixel6a-audio-setup.service pixel6a-audio-state.service pixel6a-battery-setup.service pixel6a-bluetooth-setup.service pixel6a-camera-gpio-setup.service pixel6a-charge-policy.service pixel6a-charge-policy.timer pixel6a-cpu-guard.service pixel6a-cpu-setup.service pixel6a-display-setup.service pixel6a-display-wake.service pixel6a-gpu-monitor.service pixel6a-gpu-setup.service pixel6a-media-keys.service pixel6a-nfc-setup.service pixel6a-wifi-setup.service

%files
%license MIT-LICENSE
%{_libexecdir}/pixel6a/*.sh
%{_libexecdir}/pixel6a/*.py
%{_libexecdir}/pixel6a/charge-policy
%{_unitdir}/pixel6a-firmware.service
%{_unitdir}/pixel6a-boot-success.service
%{_prefix}/lib/modprobe.d/70-pixel6a-firmware.conf
%dir %{_unitdir}/pixel6a-audio-setup.service.d
%{_unitdir}/pixel6a-audio-setup.service.d/10-pixel6a-firmware.conf
%dir %{_unitdir}/pixel6a-wifi-setup.service.d
%{_unitdir}/pixel6a-wifi-setup.service.d/10-pixel6a-firmware.conf
%dir %{_unitdir}/pixel6a-bluetooth-setup.service.d
%{_unitdir}/pixel6a-bluetooth-setup.service.d/10-pixel6a-firmware.conf
%dir %{_unitdir}/pixel6a-mfc.service.d
%{_unitdir}/pixel6a-mfc.service.d/10-pixel6a-firmware.conf
%{_unitdir}/pixel6a-audio-ready.service
%{_unitdir}/pixel6a-audio-setup.service
%{_unitdir}/pixel6a-audio-state.service
%{_unitdir}/pixel6a-battery-setup.service
%{_unitdir}/pixel6a-bluetooth-setup.service
%{_unitdir}/pixel6a-camera-gpio-setup.service
%{_unitdir}/pixel6a-charge-policy.service
%{_unitdir}/pixel6a-charge-policy.timer
%{_unitdir}/pixel6a-cpu-guard.service
%{_unitdir}/pixel6a-cpu-setup.service
%{_unitdir}/pixel6a-display-setup.service
%{_unitdir}/pixel6a-display-wake.service
%{_unitdir}/pixel6a-gpu-monitor.service
%{_unitdir}/pixel6a-gpu-setup.service
%{_unitdir}/pixel6a-media-keys.service
%{_unitdir}/pixel6a-nfc-setup.service
%{_unitdir}/pixel6a-wifi-setup.service
%{_presetdir}/80-pixel6a-runtime.preset

%changelog
* Fri Dec 25 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1-8
- Confirm the healthy installed Pixel boot slot with one checked success bit.
- Check root storage, desktop startup, and the installed boot kernel.
- Test both slots, unknown metadata, repeated calls, writes, and readback.

* Fri Dec 25 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1-7
- Read checked retained vendor data when Android bootconfig is absent.
- Test absent bootconfig, explicit slots, invalid values, and fallback metadata.

* Fri Dec 25 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1-6
- Extract stock firmware from read-only super storage before udev coldplug.
- Gate hardware startup and use symlinks for the three duplicate names.
- Check metadata bounds, extraction failures, and repeated startup locally.

* Fri Dec 25 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1-5
- Use the stock Bluejay amplifier gain with the protected DSP path.

* Fri Dec 25 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1-4
- Use one output volume for the desktop slider and physical volume keys.

* Thu Dec 24 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1-3
- Ignore blank lines when comparing checked display and GPU Device Tree sources.
- Set the tested amplifier volume after protection and calibration checks.

* Thu Dec 24 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1-2
- Port the protected CPU, audio, Bluetooth, native display, GPU, NFC, and camera startup.
- Use source-built kernel modules and keep firmware local.

* Thu Dec 24 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1-1
- Package protected battery startup and the 80 percent charge policy.
- Start Wi-Fi without a private network profile.
