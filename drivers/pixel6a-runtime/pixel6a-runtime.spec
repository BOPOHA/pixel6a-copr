# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
%global debug_package %{nil}
%global runtime_units pixel6a-power-setup.service pixel6a-camera-setup.service pixel6a-vibration-setup.service pixel6a-modem-setup.service pixel6a-cp-files.service pixel6a-cp-boot.service pixel6a-boot-success.service pixel6a-firmware.service pixel6a-audio-ready.service pixel6a-audio-setup.service pixel6a-audio-state.service pixel6a-battery-setup.service pixel6a-bluetooth-setup.service pixel6a-camera-gpio-setup.service pixel6a-charge-policy.service pixel6a-charge-policy.timer pixel6a-cpu-guard.service pixel6a-cpu-sleep.service pixel6a-cpu-setup.service pixel6a-display-setup.service pixel6a-display-wake.service pixel6a-gpu-monitor.service pixel6a-gpu-setup.service pixel6a-gnss-check.service pixel6a-rtc-setup.service pixel6a-rtc-sync.service pixel6a-rtc-sync.timer pixel6a-media-keys.service pixel6a-nfc-setup.service pixel6a-wifi-setup.service

Name:           pixel6a-runtime
Version:        1.0
Release:        56%{?dist}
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
Source47:        10-pixel6a-firmware.conf
Source48:        test-firmware.py
Source49:        mark-boot-success.py
Source50:        pixel6a-boot-success.service
Source51:        test-boot-success.py
Source52:       audio-defaults.json
Source53:       Pixel6a-AOC.conf
Source54:       HiFi.conf.in
Source55:       40-pixel6a-alsa.conf
Source56:       10-pixel6a-wifi-primary.link
Source57:       10-pixel6a-wifi-auxiliary.link
Source58:       pixel6a-display-options.conf
Source59:       pixel6a-display-modules.conf
Source60:       pixel6a-touch-modules.conf
Source61:       50-pixel6a-runtime.conf
Source62:       test-audio-state.py
Source63:       session.conf
Source64:       session.py
Source65:       test-session.py
Source66:       audio_config.py
Source67:       test-audio-config.py
Source68:       gnss-check.sh
Source69:       pixel6a-gnss-check.service
Source70:       running-kernel.py
Source71:       test-running-kernel.py
Source72:       rtc-setup.sh
Source73:       pixel6a-rtc-setup.service
Source74:       rtc-check.py
Source75:       test-rtc-check.py
Source76:       60-pixel6a-sit.conf
Source77:       79-pixel6a-modem.rules
Source78:       80-pixel6a-modem.preset
Source79:       modem-files-ready.py
Source80:       modem-setup.sh
Source81:       pixel6a-cp-boot.service
Source82:       pixel6a-cp-files.service
Source83:       pixel6a-modem-setup.service
Source84:       prepare-modem-files.py
Source85:       test-modem-files.py
Source86:       VoiceCall.conf.in
Source87:       call-audio.py
Source88:       pixel6a-call-audio.service
Source89:       test-call-audio.py
Source90:       extract-vibration-firmware.py
Source91:       vibration-setup.sh
Source92:       pixel6a-vibration-setup.service
Source93:       71-pixel6a-vibration.rules
Source94:       google,gs101-bluejay.json
Source95:       phoc.ini
Source96:       50-pixel6a-hardware
Source97:       pixel6a-cpu-sleep.service
Source98:       pixel6a-rtc-sync.service
Source99:       pixel6a-rtc-sync.timer
Source100:      test-charge-policy.py
Source101:      camera-setup.py
Source102:      pixel6a-camera-setup.service
Source103:      test-camera-setup.py
Source104:      power-setup.py
Source105:      pixel6a-power-setup.service
Source106:      test-power-setup.py
Source107:      wifi-l1.py
Source108:      test-wifi-l1.py
Source109:      50-pixel6a-power-key.conf
BuildRequires:  python3
BuildRequires:  bash
BuildRequires:  systemd-rpm-macros
BuildRequires:  e2fsprogs
Requires:       kernel-pixel6a-uname-r = 7.3.0-pixel6a.fc45.aarch64
Requires:       bash
Requires:       coreutils
Requires:       diffutils
Requires:       findutils
Requires:       grep
Requires:       iproute
Requires:       rpm
Requires:       e2fsprogs
Requires:       pixel6a-camera >= 7.3.0-25
Requires:       kmod
Requires:       NetworkManager
Requires:       openssh-server
Requires:       phosh
Requires:       phoc
Requires:       dconf
Requires(posttrans): dconf
Requires(posttrans): coreutils
Requires(postun): dconf
Requires:       procps-ng
Requires:       python3
Requires:       systemd >= 262
Requires:       util-linux
Requires:       alsa-utils
Requires:       alsa-lib
Requires:       callaudiod
Requires:       feedbackd
Requires:       libcanberra-backend-pulse
Requires:       sound-theme-freedesktop
Requires:       alsa-ucm
Requires:       greetd
Requires:       pipewire
Requires:       wireplumber
Requires:       xdg-user-dirs
Requires:       bluez
Requires:       dbus-tools
Requires:       pipewire-utils
Requires:       python3-gobject
Requires:       pixel6a-boot-support >= 1.0-2
Requires:       pixel6a-mfc >= 7.3.0-3
Requires:       pixel6a-gstreamer-v4l2 >= 1.28.10-4
Requires:       pixel6a-phosh-gdk >= 3.24.52-5
Requires:       pixel6a-runtime-modules >= 1.0-2
Requires:       pixel6a-aoc >= 7.3.0-3
Requires:       pixel6a-amplifiers >= 7.3.0-2
Requires:       pixel6a-bluetooth-input >= 7.3.0-1
Requires:       pixel6a-camera-gpio >= 7.3.0-1
Requires:       pixel6a-display-native >= 7.3.0-1
Requires:       pixel6a-gpu >= 7.3.0-1
Requires:       pixel6a-mesa-g78 >= 26.3.2-6
Requires:       pixel6a-nfc >= 7.3.0-1
Requires:       pixel6a-gnss >= 7.3.0-8
Requires:       kernel-pixel6a >= 7.3.0-22
Requires:       pixel6a-power >= 7.3.0-6
Requires:       pixel6a-modem >= 7.3.0-17
Requires:       pixel6a-modem-daemon >= 0.1.0-3
Requires:       pixel6a-modem-tools >= 1.25.95-1
Requires:       libsamsung-sit >= 0.1.0-3
Requires:       ModemManager
Requires:       phoc >= 0.57.0-3
Requires:       pixel6a-vibration >= 7.3.0-9
Requires:       pixel6a-rtc >= 7.3.0-4
Requires:       pixel6a-battery >= 7.3.0-1
Requires:       pixel6a-wifi-vendor >= 7.3.0-12

%description
Start the tested S5123 modem after private stock file preparation.
Keep the file service ready before CP firmware boot.
Use the separate SIT ModemManager through the standard service.
Create no mobile data connection profile.
Start the checked RTC interface and advance system time at boot.
Synchronize hardware UTC after NTP. Keep RTC alarms disabled.
Check GNSS wake and one SSI header at boot, then restore power and GPIOs.
Initialize the stock battery gauge with all model and calibration checks.
Keep charging inhibited when battery data are missing or invalid.
Stop charging at 80 percent. Resume at 78 percent when all checked battery readings permit charging.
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
install -D -m 0644 50-pixel6a-power-key.conf "%{buildroot}%{_sysconfdir}/systemd/logind.conf.d/50-pixel6a-power-key.conf"
install -D -m 0755 wifi-l1.py "%{buildroot}%{_libexecdir}/pixel6a/wifi-l1.py"
install -D -m 0755 power-setup.py "%{buildroot}%{_libexecdir}/pixel6a/power-setup.py"
install -D -m 0644 pixel6a-power-setup.service "%{buildroot}%{_unitdir}/pixel6a-power-setup.service"
install -D -m 0755 camera-setup.py "%{buildroot}%{_libexecdir}/pixel6a/camera-setup.py"
install -D -m 0644 pixel6a-camera-setup.service "%{buildroot}%{_unitdir}/pixel6a-camera-setup.service"
install -D -m 0644 phoc.ini "%{buildroot}%{_sysconfdir}/phoc/phoc.ini"
install -D -m 0644 50-pixel6a-hardware "%{buildroot}%{_sysconfdir}/dconf/db/local.d/50-pixel6a-hardware"
install -D -m 0755 extract-vibration-firmware.py "%{buildroot}%{_libexecdir}/pixel6a/extract-vibration-firmware.py"
install -D -m 0755 vibration-setup.sh "%{buildroot}%{_libexecdir}/pixel6a/vibration-setup.sh"
install -D -m 0644 pixel6a-vibration-setup.service "%{buildroot}%{_unitdir}/pixel6a-vibration-setup.service"
install -D -m 0644 71-pixel6a-vibration.rules "%{buildroot}%{_udevrulesdir}/71-pixel6a-vibration.rules"
install -D -m 0644 google,gs101-bluejay.json "%{buildroot}%{_datadir}/feedbackd/themes/google,gs101-bluejay.json"
install -D -m 0644 session.conf "%{buildroot}%{_sysconfdir}/pixel6a/session.conf"
install -D -m 0755 session.py "%{buildroot}%{_libexecdir}/pixel6a/session.py"
install -D -m 0644 audio_config.py "%{buildroot}%{_libexecdir}/pixel6a/audio_config.py"
python3 audio_config.py HiFi.conf.in audio-defaults.json HiFi.conf
python3 audio_config.py VoiceCall.conf.in audio-defaults.json VoiceCall.conf
install -D -m 0755 call-audio.py "%{buildroot}%{_libexecdir}/pixel6a/call-audio.py"
install -D -m 0644 pixel6a-call-audio.service "%{buildroot}%{_userunitdir}/pixel6a-call-audio.service"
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
install -D -m 0644 pixel6a-cpu-sleep.service "%{buildroot}%{_unitdir}/pixel6a-cpu-sleep.service"
install -d "%{buildroot}%{_unitdir}/sleep.target.requires"
ln -s ../pixel6a-cpu-sleep.service "%{buildroot}%{_unitdir}/sleep.target.requires/pixel6a-cpu-sleep.service"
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
install -D -m 0755 gnss-check.sh "%{buildroot}%{_libexecdir}/pixel6a/gnss-check.sh"
install -D -m 0755 running-kernel.py "%{buildroot}%{_libexecdir}/pixel6a/running-kernel.py"
install -D -m 0644 pixel6a-gnss-check.service "%{buildroot}%{_unitdir}/pixel6a-gnss-check.service"
install -D -m 0755 rtc-setup.sh "%{buildroot}%{_libexecdir}/pixel6a/rtc-setup.sh"
install -D -m 0755 rtc-check.py "%{buildroot}%{_libexecdir}/pixel6a/rtc-check.py"
install -D -m 0644 pixel6a-rtc-setup.service "%{buildroot}%{_unitdir}/pixel6a-rtc-setup.service"
install -D -m 0644 pixel6a-rtc-sync.service "%{buildroot}%{_unitdir}/pixel6a-rtc-sync.service"
install -D -m 0644 pixel6a-rtc-sync.timer "%{buildroot}%{_unitdir}/pixel6a-rtc-sync.timer"
install -d "%{buildroot}%{_unitdir}/sysinit.target.wants" "%{buildroot}%{_unitdir}/timers.target.wants"
ln -s ../pixel6a-rtc-setup.service "%{buildroot}%{_unitdir}/sysinit.target.wants/pixel6a-rtc-setup.service"
ln -s ../pixel6a-rtc-sync.timer "%{buildroot}%{_unitdir}/timers.target.wants/pixel6a-rtc-sync.timer"


install -D -m 0755 read-stock-vendor.py "%{buildroot}%{_libexecdir}/pixel6a/read-stock-vendor.py"
install -D -m 0755 extract-firmware.py "%{buildroot}%{_libexecdir}/pixel6a/extract-firmware.py"
install -D -m 0644 pixel6a-firmware.service "%{buildroot}%{_unitdir}/pixel6a-firmware.service"
install -D -m 0755 mark-boot-success.py "%{buildroot}%{_libexecdir}/pixel6a/mark-boot-success.py"
install -D -m 0644 pixel6a-boot-success.service "%{buildroot}%{_unitdir}/pixel6a-boot-success.service"
for service in pixel6a-audio-setup pixel6a-wifi-setup pixel6a-bluetooth-setup pixel6a-mfc; do
    install -D -m 0644 10-pixel6a-firmware.conf "%{buildroot}%{_unitdir}/$service.service.d/10-pixel6a-firmware.conf"
done

install -D -m 0644 audio-defaults.json "%{buildroot}/usr/share/pixel6a/audio-defaults.json"
install -D -m 0644 Pixel6a-AOC.conf "%{buildroot}/usr/share/alsa/ucm2/Pixel6a-AOC/Pixel6a-AOC.conf"
install -D -m 0644 HiFi.conf "%{buildroot}/usr/share/alsa/ucm2/Pixel6a-AOC/HiFi.conf"
install -D -m 0644 VoiceCall.conf "%{buildroot}/usr/share/alsa/ucm2/Pixel6a-AOC/VoiceCall.conf"
install -D -m 0644 40-pixel6a-alsa.conf "%{buildroot}/usr/share/wireplumber/wireplumber.conf.d/40-pixel6a-alsa.conf"
install -D -m 0644 10-pixel6a-wifi-primary.link "%{buildroot}/usr/lib/systemd/network/10-pixel6a-wifi-primary.link"
install -D -m 0644 10-pixel6a-wifi-auxiliary.link "%{buildroot}/usr/lib/systemd/network/10-pixel6a-wifi-auxiliary.link"
install -D -m 0644 pixel6a-display-options.conf "%{buildroot}/usr/lib/modprobe.d/pixel6a-display.conf"
install -D -m 0644 pixel6a-display-modules.conf "%{buildroot}/usr/lib/modules-load.d/pixel6a-display.conf"
install -D -m 0644 pixel6a-touch-modules.conf "%{buildroot}/usr/lib/modules-load.d/pixel6a-touch.conf"
install -D -m 0644 50-pixel6a-runtime.conf "%{buildroot}/usr/lib/systemd/system/greetd.service.d/50-pixel6a-runtime.conf"
install -d "%{buildroot}%{_datadir}/alsa/ucm2/conf.d/aoc-snd-card"
ln -s ../../Pixel6a-AOC/Pixel6a-AOC.conf "%{buildroot}%{_datadir}/alsa/ucm2/conf.d/aoc-snd-card/Pixel6a-AOC.conf"
install -d "%{buildroot}%{_sysconfdir}/systemd/system" "%{buildroot}%{_sysconfdir}/udev/rules.d"
for unit in alsa-state.service alsa-restore.service alsa-card-wait@.service; do
    ln -s /dev/null "%{buildroot}%{_sysconfdir}/systemd/system/$unit"
done
ln -s /dev/null "%{buildroot}%{_sysconfdir}/udev/rules.d/90-alsa-restore.rules"


for script in modem-setup.sh modem-files-ready.py prepare-modem-files.py; do
    install -D -m 0755 "$script" "%{buildroot}%{_libexecdir}/pixel6a/$script"
done
for unit in pixel6a-modem-setup.service pixel6a-cp-files.service pixel6a-cp-boot.service; do
    install -D -m 0644 "$unit" "%{buildroot}%{_unitdir}/$unit"
done
install -D -m 0644 60-pixel6a-sit.conf "%{buildroot}%{_unitdir}/ModemManager.service.d/60-pixel6a-sit.conf"
install -D -m 0644 79-pixel6a-modem.rules "%{buildroot}%{_udevrulesdir}/79-pixel6a-modem.rules"
install -D -m 0644 80-pixel6a-modem.preset "%{buildroot}%{_presetdir}/80-pixel6a-modem.preset"

%check
python3 test-wifi-l1.py
python3 test-power-setup.py
python3 test-camera-setup.py
for script in *.sh charge-policy; do bash -n "$script"; done
python3 - <<'PYTHON'
import ast
from pathlib import Path
for script in Path('.').glob('*.py'):
    ast.parse(script.read_text(), filename=str(script))
PYTHON
python3 test-firmware.py
python3 test-boot-success.py
python3 test-audio-state.py
python3 test-session.py
python3 test-audio-config.py
python3 test-running-kernel.py
python3 test-rtc-check.py
python3 test-charge-policy.py
python3 test-modem-files.py
python3 test-call-audio.py

%post
%systemd_post %{runtime_units} pixel6a-mfc.service ModemManager.service

%preun
%systemd_preun %{runtime_units}

%postun
%systemd_postun %{runtime_units}
/usr/bin/dconf update

%posttrans
/usr/bin/dconf update
# Keep the current clock floor after a verified runtime upgrade.
/usr/bin/touch -c /usr/lib/clock-epoch

%files
%config(noreplace) %{_sysconfdir}/systemd/logind.conf.d/50-pixel6a-power-key.conf
%{_libexecdir}/pixel6a/wifi-l1.py
%{_unitdir}/pixel6a-power-setup.service
%{_unitdir}/pixel6a-camera-setup.service
%dir %{_sysconfdir}/phoc
%config(noreplace) %{_sysconfdir}/phoc/phoc.ini
%config(noreplace) %{_sysconfdir}/dconf/db/local.d/50-pixel6a-hardware
%{_unitdir}/pixel6a-vibration-setup.service
%{_udevrulesdir}/71-pixel6a-vibration.rules
%{_datadir}/feedbackd/themes/google,gs101-bluejay.json
%{_userunitdir}/pixel6a-call-audio.service
%{_unitdir}/pixel6a-modem-setup.service
%{_unitdir}/pixel6a-cp-files.service
%{_unitdir}/pixel6a-cp-boot.service
%dir %{_unitdir}/ModemManager.service.d
%{_unitdir}/ModemManager.service.d/60-pixel6a-sit.conf
%{_udevrulesdir}/79-pixel6a-modem.rules
%{_presetdir}/80-pixel6a-modem.preset
%dir %{_sysconfdir}/pixel6a
%config(noreplace) %{_sysconfdir}/pixel6a/session.conf
%license MIT-LICENSE
%{_libexecdir}/pixel6a/*.sh
%{_libexecdir}/pixel6a/*.py
%{_libexecdir}/pixel6a/charge-policy
%{_unitdir}/pixel6a-firmware.service
%{_unitdir}/pixel6a-boot-success.service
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
%{_unitdir}/pixel6a-cpu-sleep.service
%dir %{_unitdir}/sleep.target.requires
%{_unitdir}/sleep.target.requires/pixel6a-cpu-sleep.service
%{_unitdir}/pixel6a-cpu-setup.service
%{_unitdir}/pixel6a-display-setup.service
%{_unitdir}/pixel6a-display-wake.service
%{_unitdir}/pixel6a-gpu-monitor.service
%{_unitdir}/pixel6a-gpu-setup.service
%{_unitdir}/pixel6a-media-keys.service
%{_unitdir}/pixel6a-nfc-setup.service
%{_unitdir}/pixel6a-wifi-setup.service
%{_unitdir}/pixel6a-gnss-check.service
%{_unitdir}/pixel6a-rtc-setup.service
%{_unitdir}/pixel6a-rtc-sync.service
%{_unitdir}/pixel6a-rtc-sync.timer
%dir %{_unitdir}/sysinit.target.wants
%{_unitdir}/sysinit.target.wants/pixel6a-rtc-setup.service
%dir %{_unitdir}/timers.target.wants
%{_unitdir}/timers.target.wants/pixel6a-rtc-sync.timer
%{_presetdir}/80-pixel6a-runtime.preset

%{_datadir}/pixel6a/audio-defaults.json
%{_datadir}/alsa/ucm2/Pixel6a-AOC/
%dir %{_datadir}/alsa/ucm2/conf.d/aoc-snd-card
%{_datadir}/alsa/ucm2/conf.d/aoc-snd-card/Pixel6a-AOC.conf
%{_datadir}/wireplumber/wireplumber.conf.d/40-pixel6a-alsa.conf
%{_prefix}/lib/systemd/network/10-pixel6a-wifi-primary.link
%{_prefix}/lib/systemd/network/10-pixel6a-wifi-auxiliary.link
%{_prefix}/lib/modprobe.d/pixel6a-display.conf
%{_prefix}/lib/modules-load.d/pixel6a-display.conf
%{_prefix}/lib/modules-load.d/pixel6a-touch.conf
%dir %{_unitdir}/greetd.service.d
%{_unitdir}/greetd.service.d/50-pixel6a-runtime.conf
%config(noreplace) %{_sysconfdir}/systemd/system/alsa-state.service
%config(noreplace) %{_sysconfdir}/systemd/system/alsa-restore.service
%config(noreplace) %{_sysconfdir}/systemd/system/alsa-card-wait@.service
%config(noreplace) %{_sysconfdir}/udev/rules.d/90-alsa-restore.rules

%changelog
* Fri Jan 01 2027 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-56
- Limit audio retries when the desktop session is absent.
- Keep camera and power setup active when the desktop stops.
- Leave short Power presses to Phosh and the display wake service.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-55
- Keep the unused TPU domain off after protected startup.
- Check all six modules before releasing any reference.
- Restore earlier domain changes after a sixth-domain failure.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-54
- Select tested WLAN-only L1 before Wi-Fi firmware startup.
- Check I/A resources, clocks, kernel, and ASPM ownership.
- Keep L1 off when the required boot setting is absent.
- Keep the modem L1 policy disabled.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-53
- Keep the unused TNR domain off with the other four domains.
- Check all five modules before releasing any reference.
- Restore all earlier changes after a fifth-domain failure.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-52
- Keep unused GDC, MCSC, BO, and G3AA domains off after startup.
- Check all four modules before power changes.
- Test all restoration attempts after a later failure.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-51
- Keep unused GDC, MCSC, and BO domains off after protected startup.
- Attempt every prior domain restoration after a later failure.
- Report restoration errors together.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-50
- Keep unused GDC and MCSC domains off after protected startup.
- Verify both modules before power changes.
- Restore changed domains if a later request fails.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-49
- Select the checked GDC power-domain driver.
- Keep the unused GDC domain off after protected startup.
- Check the loaded module and restore failed power-off requests.

* Thu Dec 31 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-48
- Require the CPU preparation and Wi-Fi sleep fixes.
- Keep protected hardware startup and the existing service settings.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-47
- Require main-camera rotation metadata.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-46
- Register front and main cameras with native idle power control.
- Use automatic CSI link selection and check both saved sensor states.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-45
- Require the confirmed front camera rotation.

* Wed Dec 30 2026 Pixel 6a COPR <pixel6a@localhost> - 1.0-43
- Require the front camera rotation metadata.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-42
- Require complete camera worker cleanup before stream restart.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-41
- Wait for battery setup before native camera startup.
- Keep the camera start job when gauge setup stops the charge timer.
- Check the active charge timer before loading camera modules.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-40
- Require the camera request shutdown correction for automatic startup.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-39
- Register the front camera after protected hardware startup.
- Keep native sensor supplies off while the camera is idle.
- Restore graph, supplies, pins, and CSI state on service stop.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-37
- Add the optional GNSS startup and chip version test.
- Keep the normal boot check as one SSI header read.
- Require the checked BBD stream parser.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-36
- Require the native decoder P010 capture mapping.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-35
- Require the native H.264, HEVC, VP8, and VP9 decoder package.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-34
- Start the checked native RTC alarm interface.
- Require RTC release 4 and verify wake capability.
- Keep alarm times unset at startup.

* Tue Dec 29 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-33
- Check battery presence, health, voltage, capacity, and temperature.
- Request charge inhibit after sensor or control failures.
- Serialize charge controls and restart charging at 78 percent.
- Test charge thresholds and failure handling.

* Tue Dec 29 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-32
- Require both GNSS receive header length checks at startup.

* Tue Dec 29 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-31
- Read RTC before system initialization and never move system time backward.
- Synchronize hardware UTC only after NTP synchronization.

* Tue Dec 29 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-30
- Enable Wi-Fi D0 retention in the protected startup service.
- Require the Wi-Fi module that provides this sleep setting.

* Mon Dec 28 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-29
- Freeze the CPU guard cgroup during sleep and thaw it after wake.
- Keep its watchdog and dependent modem services active while awake.
- Require the GEMS temperature response fix.

* Mon Dec 28 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-28
- Require the tested UFS and modem sleep packages.

* Mon Dec 28 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-27
- Keep the SIT modem object and control port during sleep.
- Select the existing quick suspend mode and notification filter.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-26
- Require the GS101 reference-clock control.
- Require complete modem power work before sleep.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-25
- Require the UFS PHY clock-order and table bounds fixes.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-23
- Require the UFS device state and modem sleep handshake fixes.
- Require real modem root-port configuration access in suspend-to-idle.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-22
- Wait for the user session to thaw before a display wake request.
- Retry screen requests after a temporary D-Bus failure.
- Require native Linux Wi-Fi firmware sleep transitions.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-21
- Require the Wi-Fi suspend-to-idle correction.
- Update the existing clock floor after a verified runtime upgrade.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-20
- Own the Pixel display size and scale settings.
- Supply the tested Phosh Suspend button setting.
- Update dconf after package installation and removal.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-19
- Save the selected call volume and restore it on later calls.
- Use 35 percent only when no call volume has been saved.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-18
- Start the tested vibration driver after protected audio startup.
- Supply input permissions and a bounded incoming call vibration theme.
- Own retained vibration firmware extraction in the runtime package.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-17
- Install the PulseAudio sound backend for incoming call feedback.
- Start protected speaker and ringtone output unmuted on first use.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-16
- Select protected earpiece and speaker routes from the Calls speaker state.
- Keep native call handles open during route changes and stop them cleanly.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-15
- Start call output unmuted without changing the saved media mute state.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-14
- Require the corrected native telephony receive gain control.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-13
- Prepare native call handles and keep desktop PCM routes available.
- Use the standard Voice Call profile and start calls at 35 percent volume.
- Restore media settings after calls and check the calibration status.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-12
- Add a protected VoiceCall profile and native modem audio handles.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-11
- Require the native modem packet queues.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-10
- Require the modem packet channel correction.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-9
- Prepare each modem overlay after its required bus is ready.
- Reuse already attached modem ports.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-8
- Keep compact RFS state separate from stock boot inputs.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-7
- Start the tested modem with private retained stock inputs.
- Order file services before CP boot and SIT ModemManager.
- Keep mobile data profile creation manual.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-6
- Resolve display and GPU references through Device Tree symbols.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-5
- Start the tested read-only RTC interface at boot.
- Require kernel release 5 and RTC release 2.
- Check each GNSS protection service separately.
* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-4
- Check GNSS wake and SSI transport at boot with state restoration.
- Require the tested GNSS RPM and kernel release.
- Check the running kernel build ID before GNSS GPIO access.
* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-3
- Use one session account configuration and one source for speaker values.
- Require the checked Phosh library launcher.
* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-2
- Own hardware settings and service presets in the runtime package.
- Require the boot support, audio stack, decoder, and Phosh GDK packages.
* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 1.0-1
- Use stable package names and the exact kernel ABI.
