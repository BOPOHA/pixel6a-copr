# SPDX-License-Identifier: MIT
%global debug_package %{nil}
%global kver 7.3.0-pixel6a%{?dist}.%{_arch}
Name:           pixel6a-camera
Version:        7.3.0
Release:        25%{?dist}
Summary:        Camera sensor and CSI drivers for Pixel 6a
License:        GPL-2.0-only AND MIT
URL:            https://github.com/BOPOHA/pixel6a-copr
Source0:        pixel6a_camera_clock.c
Source1:        pixel6a_camera_pmic.c
Source2:        Kbuild
Source3:        README.md
Source4:        GPL-2.0-only.txt
Source5:        MIT-LICENSE
Source6:        test-camera-clocks.py
Source7:        front-test.dtso
Source8:        embed-camera-dtb.py
Source9:        camera-test.py
Source10:       test-front-state.py
Source11:       rear386-test.dtso
Source12:       rear363-test.dtso
Source13:       test-camera-power.py
Source14:       pixel6a_csis_node.c
Source15:       csis-save.h
Source16:       csis-test.dtso
Source17:       csis-test.py
Source18:       test-csis-restore.py
Source19:       front-stream-test.dtso
Source20:       rear386-stream-test.dtso
Source21:       test-csis-preflight.py
Source22:       rear363-stream-test.dtso
Source23:       test-imx363-timing.py
Source24:       camera-stream-test.py
Source25:       video-buffer-test.py
Source26:       test-camera-publication.py
Source27:       test-camera-lifetime.py
Source28:       native-supply.h
Source29:       front-auto-stream-test.dtso
Source30:       test-native-supply.py
Source31:       test-camera-startup.py
Source32:       rear363-auto-stream-test.dtso
Source33:       test-imx363-native-power.py
Source34:       native-graph.h
Source35:       native-stream-test.dtso
Source36:       test-native-graph.py
Patch1:         0001-import-gs101-csi.patch
Patch2:         0002-import-imx386.patch
Patch3:         0003-import-imx363.patch
Patch4:         0004-gate-bluejay-camera-probes.patch
Patch5:         0005-csis-check-identity-and-remove-raw-writes.patch
Patch6:         0006-csis-test-front-pattern-and-dma-bypass.patch
Patch7:         0007-csis-share-sensor-pattern-test.patch
Patch8:         0008-imx363-check-full-mode-at-24-576mhz.patch
Patch9:         0009-csis-capture-main-sensor-without-pattern.patch
Patch10:        0010-csis-check-continuous-video-session.patch
Patch11:        0011-csis-publish-complete-graph-and-remove-before-power-off.patch
Patch12:        0012-retain-rear-sensor-state-until-final-subdev-close.patch
Patch13:        0013-csis-check-idle-camera-shutdown.patch
Patch14:        0014-imx363-check-native-power-errors.patch
Patch15:        0015-csis-finish-sensor-power-off-before-switch.patch
ExclusiveArch:  aarch64
BuildRequires:  kernel-pixel6a-devel-uname-r = %{kver}
BuildRequires:  kernel-pixel6a-devel >= 7.3.0-20
BuildRequires:  clang
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  kmod
BuildRequires:  python3
BuildRequires:  dtc
Requires:       kernel-pixel6a-uname-r = %{kver}
Requires:       kernel-pixel6a >= 7.3.0-20
Requires:       pixel6a-camera-gpio = 7.3.0-1%{?dist}
Requires:       kmod
Requires:       python3
Requires:       v4l-utils
Requires:       gstreamer1
Requires:       libcamera-gstreamer = 0.7.2
Requires:       pixel6a-libcamera >= 0.7.2-5

%description
Bluejay camera clock and PMIC checks, rear IMX363 and IMX386 sensor drivers,
and the GS101 CSI receiver. Device probes require explicit allow_probe=1
and the Bluejay board. Manual tests check sensor IDs, RAW10 frame capture,
processed preview, and saved hardware restoration.
Native startup registers front IMX355 and main IMX363 in one media graph.
Each sensor controls its reset, clock, and supplies. Shared PMIC control
rejects concurrent sensor power. Supplies turn off between captures.
Checked removal keeps ownership if cleanup fails. Runtime provides the
startup service. No firmware or calibration data is included.

%prep
%setup -q -c -T
cp %{SOURCE0} %{SOURCE1} %{SOURCE2} %{SOURCE3} %{SOURCE4} %{SOURCE5} %{SOURCE6} %{SOURCE7} %{SOURCE8} %{SOURCE9} %{SOURCE10} %{SOURCE11} %{SOURCE12} %{SOURCE13} %{SOURCE14} %{SOURCE15} %{SOURCE16} %{SOURCE17} %{SOURCE18} %{SOURCE19} %{SOURCE20} %{SOURCE21} %{SOURCE22} %{SOURCE23} %{SOURCE24} %{SOURCE25} %{SOURCE26} %{SOURCE27} %{SOURCE28} %{SOURCE29} %{SOURCE30} %{SOURCE31} %{SOURCE32} %{SOURCE33} %{SOURCE34} %{SOURCE35} %{SOURCE36} .
%autopatch -p1

%build
%make_build -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 W=1 M="$PWD" modules

%install
make -C /usr/src/kernels/%{kver} ARCH=arm64 LLVM=1 M="$PWD" \
    INSTALL_MOD_PATH=%{buildroot}%{_prefix} \
    INSTALL_MOD_DIR=updates/pixel6a-camera INSTALL_MOD_STRIP=1 \
    DEPMOD=/usr/bin/true modules_install
find %{buildroot} \( -name modules.order -o -name modules.builtin \) -delete
install -d %{buildroot}%{_prefix}/lib/modprobe.d
printf 'blacklist pixel6a_camera_clock\nblacklist pixel6a_camera_pmic\nblacklist imx363\nblacklist imx386\nblacklist gs101_csis\nblacklist pixel6a_csis_node\n' \
    > %{buildroot}%{_prefix}/lib/modprobe.d/pixel6a-camera.conf

install -D -m 0755 camera-test.py \
    %{buildroot}%{_libexecdir}/pixel6a/camera-test.py
install -D -m 0755 csis-test.py \
    %{buildroot}%{_libexecdir}/pixel6a/csis-test.py

install -D -m 0755 camera-stream-test.py %{buildroot}%{_libexecdir}/pixel6a/camera-stream-test.py
install -D -m 0755 video-buffer-test.py %{buildroot}%{_libexecdir}/pixel6a/video-buffer-test.py

%check
python3 test-camera-lifetime.py
python3 test-camera-publication.py
python3 test-csis-preflight.py
python3 test-imx363-timing.py
python3 test-csis-restore.py
python3 test-camera-clocks.py .
python3 test-front-state.py .
python3 test-camera-power.py .
python3 test-native-supply.py .
python3 test-imx363-native-power.py
python3 test-native-graph.py
python3 test-camera-startup.py
python3 -m py_compile camera-test.py csis-test.py camera-stream-test.py video-buffer-test.py embed-camera-dtb.py
for module in pixel6a_camera_clock pixel6a_camera_pmic pixel6a_csis_node; do
    test "$(modinfo -F vermagic "$module.ko" | cut -d ' ' -f1)" = '%{kver}'
    test -z "$(modinfo -F alias "$module.ko")"
done

for module in imx363 imx386 gs101-csis; do
    test "$(modinfo -F vermagic "$module.ko" | cut -d ' ' -f1)" = '%{kver}'
    modinfo -F parm "$module.ko" | grep -q '^allow_probe:'
done

%post
/usr/sbin/depmod -a %{kver} || :

%postun
/usr/sbin/depmod -a %{kver} || :

%files
%license GPL-2.0-only.txt MIT-LICENSE
%doc README.md
%{_prefix}/lib/modules/%{kver}/updates/pixel6a-camera/
%{_prefix}/lib/modprobe.d/pixel6a-camera.conf
%{_libexecdir}/pixel6a/camera-test.py
%{_libexecdir}/pixel6a/csis-test.py
%{_libexecdir}/pixel6a/camera-stream-test.py
%{_libexecdir}/pixel6a/video-buffer-test.py

%changelog
* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-25
- Set main-camera rotation metadata for a 90-degree clockwise image turn.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-24
- Add native main-camera supply control and ordered rollback.
- Register front and main cameras in one media graph.
- Check reset, clock, supply, graph, and cleanup errors.
- Finish delayed sensor power-off before a camera switch.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-23
- Set the front camera rotation to the confirmed upright setting.

* Wed Dec 30 2026 Pixel 6a COPR <pixel6a@localhost> - 7.3.0-21
- Set the front camera location and rotation metadata.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-20
- Require software image processor work cleanup before stream restart.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-19
- Require complete request cancellation in the private camera library.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-18
- Add native front-camera supply control for bounded tests.
- Keep I/O power on during I2C controller and sensor registration.
- Check supply shutdown after each stream and on failure.
- Keep the front graph registered with native idle power control.
- Check idle shutdown without bypassing memory fault checks.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-17
- Keep rear sensor state until the last subdevice file closes.
- Defer control and state cleanup after driver removal.
- Require kernel 20 for IMX355 and V4L2 release fixes.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-16
- Publish the media device after sensor graph completion.
- Remove the graph and RAW node before sensor power-off.
- Require GS101 camera removal handling in the private library.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-14
- Allow compatible fixes to the private camera package.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-13
- Select private libraries for each camera tool process.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-12
- Add a bounded native video session and complete power restoration.
- Check 20 RAW buffers and three processed preview buffers per sensor.
- Keep automatic sensor startup disabled.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-9
- Use one native pattern test for IMX355 and IMX386.
- Keep the checked Bluejay supply mapping for each sensor.
- Check 96 Bayer samples and complete hardware restoration.
- Keep main rear capture and automatic startup disabled.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-8
- Add a bounded front sensor stream and RAW10 pattern capture test.
- Check frame size, Bayer samples, DMA completion, and memory faults.
- Restore sensor rails, reset, pins, controller, and CSI context.
- Keep rear capture and automatic startup disabled.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-7
- Add the manual CSI board node and checked runtime power domain.
- Test receiver identity and restore the initial 56-register context.
- Remove the arbitrary debugfs register write interface.
- Keep sensor streaming and automatic startup disabled.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-6
- Use one manual ID test for all three Bluejay sensors.
- Check each selected supply before sensor access.
- Restore partial power sequences without enabling another output.
- Align embedded Device Tree arrays to eight bytes.
- Keep streaming and automatic startup disabled.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-5
- Add a manual front IMX355 sensor ID test.
- Use the native I2C mode and controller clock request.
- Check voltage status and restore recorded pin and supply state.
- Keep sensor capture and startup disabled.

* Wed Dec 30 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-4
- Import the public IMX363, IMX386, and GS101 CSI drivers.
- Keep new camera device probes manual and limited to Bluejay.
- Check actual sensor clocks without a shared PLL change.
- Test accepted rates and clock acquisition failures.
- Read all seven PMIC factory voltage and limit settings.

* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-3
- Include CIS_CLK3 and the rear IMX363 26 MHz requirement.
- Keep the audit read-only and sensor power off.
* Sun Dec 27 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-2
- Report exact camera clock choices from the existing parent rates.
- Keep shared PLLs, clock parents, and rates unchanged.
- Build against the tested kernel release 5.
* Sat Dec 26 2026 Anatolii Vorona <vorona.tolik@gmail.com> - 7.3.0-1
- Use stable package names and the exact kernel ABI.
