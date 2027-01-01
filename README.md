# Fedora kernel and drivers for Pixel 6a

Build Fedora 45 aarch64 RPMs for Google Pixel 6a, Bluejay, GS101.
Public COPR SCM builds create the source RPM and signed binary RPMs.
Do not build an SRPM on the development host.
The image builder installs signed RPMs. It needs no local firmware.

## Stable packages

The kernel and external drivers use version `7.3.0`.
Their RPM release starts at `1` and increases for each package update.
The kernel ABI is `7.3.0-pixel6a.fc45.aarch64`.
Boot support uses `1.0-2.fc45`. Runtime uses `1.0-55.fc45`.
Runtime modules use `1.0-2.fc45`.
Mesa, GTK, and GStreamer keep their upstream versions.
Package names identify the device and function. They have no kernel
generation suffix. Compatibility metadata replaces the old RPM names.

The kernel ABI and tested protection limits remain unchanged.
Earlier device tests passed boot, Phosh, touch, brightness, battery,
Wi-Fi, Bluetooth mouse input, protected audio, and video decoding.
On 26 December 2026, the phone was restored to stock Android. Then all
three Fedora images were built and flashed to slot `a`. The current
signed RPMs passed remote desktop and protection checks. Repeat physical
checks on this clean image. A final normal reboot passed. No system or
user services failed. Slot `a` stayed confirmed. All manual test modules
stayed unloaded, and no test recovery timer remained.

## Configuration ownership

`pixel6a-runtime` owns hardware settings and startup. Its dependencies
select boot support, driver modules, the audio stack, the native video decoder,
and Phosh GDK. The builder selects image and desktop preferences and applies
the RPM service presets. It does not copy hardware settings over the RPMs.
See [runtime contents](drivers/pixel6a-runtime/README.md#package-contents).

Runtime `1.0-20` owns `/etc/phoc/phoc.ini` and the manual Suspend button
setting in `/etc/dconf/db/local.d/50-pixel6a-hardware`. The builder keeps
login, screen lock, idle suspend, and application preferences. RPM
installation and removal update dconf. Fedora retains ownership of
`/etc/dconf/profile/user`. Publish this runtime version before using
the updated builder.

COPR build [11602438](https://copr.fedorainfracloud.org/coprs/build/11602438)
published runtime `1.0-20` from commit `baebac4`. The signed RPM passed
signature and payload checks. The local RPM build passed all 58 runtime
tests. Upgrade checks preserved unchanged and changed display settings.
All seven dconf defaults kept their previous values. The 27 December
image build and flash passed for this configuration move.

Boot support generates the root firmware blacklist and initramfs driver
exclusions from one module list. It also selects the UFS drivers.
See [boot driver policy](drivers/pixel6a-boot-support/README.md#driver-policy).

Boot support `1.0-2`, runtime `1.0-3`, Phosh GDK `3.24.52-5`, and
GStreamer `1.28.10-3` built successfully in COPR. The builder installed
these signed RPMs. Phone startup and RPM integrity checks passed.
Vibration release `7.3.0-2` fixes an I2C adapter lock error found on the phone.

Runtime reads the desktop account from `/etc/pixel6a/session.conf`.
The builder uses the same file for user creation and automatic login.
Runtime generates UCM speaker controls from `audio-defaults.json` and
reads those controls during audio restoration. GStreamer owns the Video
Player wrapper. GTK and GStreamer requirements select the tested versions.
Both private library launchers stop on a mismatch or a missing library.
The driver readiness table separates current remote checks from earlier
physical checks. See the [image and driver test report](https://github.com/BOPOHA/pixel6a-builder/blob/main/docs/driver-support.md).

## Power repair

Kernel `7.3.0-10` keeps the GS101 UFS PHY state in Hibern8 and provides
wake diagnostics through dynamic debug. Wi-Fi `7.3.0-8` reads real modem
root-port configuration during normal operation and suspend-to-idle.
Modem `7.3.0-12` holds the PHY power rails before CP power-on and releases
them after power-off. The earlier CP port never requested this rail hold.
Runtime `1.0-24` requires all three fixes. The kernel ABI is unchanged.
Rebuild boot and userdata together. Vendor boot needs no change.

The previous kernel 9 RAM tests still reported UFS and modem PCI power
errors. The active-link diagnostic test caused storage access errors.
A direct reboot restored storage access. The four new signed RPMs passed
RAM boot, slot `a` flash, and normal startup. System and user services had
zero failures. One suspend cycle had zero modem PCI power errors. The
modem registered again, and PCI link-down and timeout counters stayed zero.
Wi-Fi gateway traffic passed without a firmware trap. Phosh did not restart.
The first wake interrupt was modem IRQ `190`. UFS still failed at Hibern8 exit.

Kernel release 11 writes PHY Hibern8 settings before it stops clocks, as
stock Android does. It also adds a missing PHY table end entry. Local C
checks pass. COPR build [11602861](https://copr.fedorainfracloud.org/coprs/build/11602861)
passed and published signed RPMs. Runtime `1.0-25` requires kernel release
11 and passed all 58 package tests in build
[11602897](https://copr.fedorainfracloud.org/coprs/build/11602897).
Display release 2 accepts disabled SysMMU identity mode only when hardware
version reads pass. Its C checks and signed build
[11602906](https://copr.fedorainfracloud.org/coprs/build/11602906) passed.
The kernel 11 RAM test still reported a Hibern8 exit failure and modem
IRQ `190` early wake. The user confirmed that the screen woke before Power.
Phosh, modem registration, gateway traffic, and protection services passed
after wake. There was no modem PCI error or kernel fault in that cycle.
No SysMMU control error appeared at startup or wake.

Kernel 12 adds GS101 reference-clock stop control. Modem 13 checks both
power workers and the PCI transition lock before completing sleep. Runtime
26 requires both versions. Signed builds
[11602955](https://copr.fedorainfracloud.org/coprs/build/11602955),
[11602956](https://copr.fedorainfracloud.org/coprs/build/11602956), and
[11602958](https://copr.fedorainfracloud.org/coprs/build/11602958) passed.
The kernel and modem C tests passed. Runtime passed all 58 tests.
Kernel 12 and modem 13 passed RAM startup. The phone woke early both with
USB connected and disconnected. Modem IRQ `190` caused wake. UFS Hibern8
exit still failed. Modem PCI error counts stayed zero. Registration and
small Wi-Fi gateway tests passed after wake. USB is not the cause of this
fault. Keep automatic suspend disabled.

Kernel 13 adds the GS101 VCC supply delay. Modem 14 checks pending host
wake requests and reserved messages before sleep. Local C tests pass.
Signed builds [11603019](https://copr.fedorainfracloud.org/coprs/build/11603019)
and [11603020](https://copr.fedorainfracloud.org/coprs/build/11603020) passed.
RAM startup passed. One sleep cycle still reported five UFS error lines
and early modem IRQ `190` wake. PCI power errors stayed zero. The modem
reported a real wake request. Wi-Fi and the desktop recovered.

Kernel 14 selects the stock GS101 system-sleep mode, `UFS_PM_LVL_5`.
Stock uses full storage power-off and link-off, then full initialization.
The native driver had kept the core Hibern8 default for system sleep.
Runtime idle is unchanged. Signed build
[11603055](https://copr.fedorainfracloud.org/coprs/build/11603055) passed
all three C test groups. The signed RPM and normal boot image passed
startup. The phone confirmed system mode 5 and runtime mode 3. One sleep
cycle removed the fatal Hibern8 exit errors. It still reported one peer
attribute error and three PHY calibration error lines. Modem IRQ `190`
still caused early wake. Wi-Fi and registration recovered.

Modem 15 passed signed build
[11603062](https://copr.fedorainfracloud.org/coprs/build/11603062).
It gives CP ownership of endpoint PCI power during system sleep. Startup
and registration passed on kernel 14. One sleep cycle still woke early
from a real modem request on IRQ `190`. PCI power errors stayed zero.
The same UFS errors remained. Wi-Fi and registration recovered.

Kernel 15 defers GS101 PHY power-on to full link initialization. It also
sets the connection idle before peer updates and returns PHY init errors.
Signed COPR build
[11603119](https://copr.fedorainfracloud.org/coprs/build/11603119) passed
all four C test groups. The RPM signature passed on the host and phone.
The kernel is installed. The normal rootless boot image passed header,
compression, and AVB checks. Its UFS module matches the signed package.
The phone sleep test remains required. Keep automatic suspend disabled.

Modem 16 requires 30 ms of continuous idle after AP-active is lowered.
The modem 15 log showed a real wake request about 15 ms after the sleep
check completed. The new check keeps handling requests during this
interval. Its one-second limit and noirq check remain. Signed COPR build
[11603130](https://copr.fedorainfracloud.org/coprs/build/11603130) passed
all C test groups. The RPM passed signature checks and installation on
the phone. The phone sleep test remains required.

Kernel 15 and modem 16 passed RAM startup together. One sleep cycle had
zero UFS, PHY, PCI power, Wi-Fi, and kernel fault errors. The modem still
woke the phone early from IRQ `190`. Longer sleep remains open. A separate
ModemManager isolation test did not restore USB or Wi-Fi SSH. The user
reported early screen wake. Its kernel log and recovery result remain
unconfirmed. Stopping ModemManager can also turn off the radio.

Kernel 16 balances PHY initialization after full link-off sleep. The old
link startup code only released initialization while the PHY was powered.
The new deferred power-on path can leave it initialized and off. The C
test now covers ten full link restarts and initialization cleanup. It
rejects the old code and passes the fix. All four local C test groups
pass. Signed COPR build
[11604633](https://copr.fedorainfracloud.org/coprs/build/11604633) also
passed all four groups. The host RPM signature passed. The normal `make -B boot` target passed. The image passed header,
compression, AVB, and initramfs UFS module checks. Phone tests remain
required.

Runtime 27 selects the existing SIT quick suspend mode. Full mode removes
and recreates the modem object. Quick mode keeps the control port open,
reduces notifications before sleep, and restores them after wake. Calls
and SMS stay outside the reduced notification filter. All 58 local
runtime tests pass. Signed COPR build
[11604678](https://copr.fedorainfracloud.org/coprs/build/11604678) passed
the same 58 tests. The host RPM signature passed. Phone tests remain
required.

## Driver readiness

Status date: 31 December 2026. All 27 source packages under `drivers/`
have a row below. Development subpackages are included with their parent.

The 27 December image checkpoint used normal `make clean`, `make build`,
and `make flash` commands. Kernel `7.3.0-8` and runtime `1.0-20` started from
the new userdata image in slot `a`. Firmware extraction, relabeling,
filesystem growth, driver startup, and slot confirmation passed.
System and user service checks showed zero failures. The user confirmed
Phosh, battery percentage, Settings, and Wi-Fi networks.

Earlier physical tests cover speaker audio, browser microphone input,
Bluetooth headset audio, mouse input, vibration, calls, SMS, and Wi-Fi
transfers. The latest checkpoint checked their automatic startup.
It did not repeat every physical test.

- **Device tested**: the listed functions passed device tests. Other functions remain open where stated.
- **Partial**: some functions pass. The row lists the remaining work.
- **Preparation only**: checks pass, but the full hardware function is incomplete.

Use the [fix and test order](https://github.com/BOPOHA/pixel6a-builder/blob/main/docs/driver-support.md#fix-order).
Three long Wi-Fi release 9 D0 sleep cycles pass with kernel 16, modem 17,
and the runtime sleep fixes. A later USB-free whole cycle lasted 708.6
seconds and resumed without a Wi-Fi fault. Its coarse power estimate was
244 mA and 1.02 W. CPU idle and timer changes, later modem wake, and charge
thresholds need further tests. RTC time writes and boot time policy now
pass. Signed camera 24 and runtime 46 provide native front and main camera
startup, app capture, and checked power handoff after normal reboot. Native
wide-angle power and the full GNSS interface remain open. Basic call speech, call
volume, ringtone, vibration, and SMS have passed.

| Package | Provides | Readiness and remaining work |
| --- | --- | --- |
| [kernel-pixel6a](drivers/kernel-pixel6a/README.md) | Linux kernel, Bluejay Device Tree, storage, USB, touch, thermal interfaces, and module build files. | Partial. Signed kernel 22 passes normal boot and accepted per-core power-down. The CPD RAM candidate passes two-minute and thirty-minute RTC tests. Middle and big clusters record almost the full interval in power-down. The USB-free thirty-minute result is 119.99 mA / 488.28 mW. The target is 20 to 50 mA. Signed kernel 24 RAM and normal boot checks pass. Kernel 25 passes read-only IPC checks, RTC wake, CPU hotplug, and both cameras in RAM. Signed kernel 25 normal boot and RTC wake pass with all six domains off. SICD, MIF sleep, and the power target remain open. |
| [pixel6a-boot-support](drivers/pixel6a-boot-support/README.md) | Dracut module for USB networking, initramfs SSH, and userdata root checks. | Device tested. USB SSH and userdata root checks pass. The latest slot a checkpoint passes. |
| [pixel6a-runtime](drivers/pixel6a-runtime/README.md) | Protected hardware startup, firmware extraction, charge policy, desktop helpers, and boot slot confirmation. | Partial. Signed runtime 51 passes normal boot, protection, slot confirmation, front/main startup, and GDC/MCSC/BO power control. Signed runtime 53 adds checked G3AA and TNR startup. All five domains return to off after RTC wake. Thirty-second, Wi-Fi-off two-minute, and ten-minute RTC repeats pass. Native codecs and GNSS chip-version checks pass. The WLAN L1 pair measures 0.486 W on and 0.772 W off. Runtime 54 packages guarded WLAN startup. Signed kernel 22 normal boot, automatic WLAN-only L1, and RTC wake pass. Signed runtime 55 and power 6 pass normal startup and six-domain RTC restoration with kernel 25. Physical charge thresholds need further checks. |
| [phoc](drivers/phoc/README.md) | Phosh display compositor with corrected output shield cleanup. | Local source tested. The original source fails output removal during animation. The corrected source passes the headless regression and a thirty-second RTC sleep test. Front and main cameras pass after wake. Signed COPR build remains pending. |
| [pixel6a-runtime-modules](drivers/pixel6a-runtime-modules/README.md) | Seven thermal, GSA, speaker, Bluetooth, display, and GPU helper modules. Includes a GPU shader check. | Device tested. Hardware node startup and GPU shader checks passed. |
| [pixel6a-trusty](drivers/pixel6a-trusty/README.md) | Trusty core, IRQ, Virtio, IPC, and module build files. | Device tested. Trusty startup, Virtio, and IPC passed. |
| [pixel6a-gsa](drivers/pixel6a-gsa/README.md) | GSA authentication, mailbox control, Trusty HWMGR access, and module build files. | Device tested. Authenticated AOC loading passes. The current modem startup also passes through its separate runtime services. |
| [pixel6a-aoc](drivers/pixel6a-aoc/README.md) | AOC firmware transport, service drivers, and the Bluejay ALSA card. | Partial. All 69 AOC services are present. Speaker audio, browser microphone input, Bluetooth headset media audio, and native call speech in both directions pass. Speaker and earpiece call volume pass. Headset microphone input and Bluetooth call routing remain untested. |
| [pixel6a-amplifiers](drivers/pixel6a-amplifiers/README.md) | CS35L41 speaker drivers, protection DSP controls, and the Bluejay speaker node. | Device tested. Speaker playback, both factory calibration checks, and stock gain passed. Native call playback and capture endpoints pass speech in both directions. |
| [pixel6a-battery](drivers/pixel6a-battery/README.md) | MAX77759 M5 gauge model setup and EEPROM learned state restore. | Partial. Protected gauge startup and battery percentage pass. Earlier image tests reported 100 percent. Runtime 33 checks all five battery readings before charging. Physical USB removal, charge thresholds, and temperature limits need tests. |
| [pixel6a-wifi-vendor](drivers/pixel6a-wifi-vendor/README.md) | BCM4389 Wi-Fi protocol driver and GS101 PCIe transport. | Client connection, routing, and earlier user traffic tests pass. Signed Wi-Fi 11 fixes offline-link resume and scan preparation. Normal boot and RTC repeats with Wi-Fi on and off pass. Signed Wi-Fi 12 and the WLAN I/A RAM image pass L1.2 and RTC wake. The matched USB-free pair measures 0.486 W with L1 on and 0.772 W off. Automatic signed startup and RTC wake pass with kernel 22 and runtime 54. Other Wi-Fi modes and the remaining sleep power need tests. |
| [pixel6a-bluetooth-input](drivers/pixel6a-bluetooth-input/README.md) | UHID support for Bluetooth mice and keyboards. Controller startup uses the kernel and runtime packages. | Partial. Bluetooth mouse input passes. Controller startup and ten-minute discovery with Wi-Fi scans and LAN echoes pass. Wi-Fi remains connected at 5 GHz. Keyboard input needs tests. Headset audio is provided through the audio and Bluetooth stack. |
| [pixel6a-nfc](drivers/pixel6a-nfc/README.md) | ST21NFC direct NCI transport, mode setup, and idle handling. | Partial. Controller startup, target detection, and read-only ISO-DEP data reading pass. Two tests read a 40-byte card directory response with status `9000`. Thirty standalone polls pass, including twenty without a power cycle. The earlier timeout with neard active remains unexplained. Repeat physical removal and reading. NDEF and card emulation remain untested. PC/SC is not the driver interface. |
| [pixel6a-display-native](drivers/pixel6a-display-native/README.md) | GS101 DRM, native DSI, Bluejay panel, and SysMMU drivers. | Partial. Native cold boot and display output pass on the latest image. Earlier brightness and screen wake tests pass. Earlier watched long sleep tests restore the desktop. Repeat physical checks after the next image flash. |
| [pixel6a-power](drivers/pixel6a-power/README.md) | Complete GDC, MCSC, BO, G3AA, TNR, and TPU power-off, secure-state, and context restoration through shared genpd callbacks. | Partial. Signed power 5 and runtime 53 pass normal boot. Each domain passes six controlled cycles, both native camera captures while off, and RTC wake. All five domains restore context and return to off in the USB-free ten-minute pair. The coarse power is 0.864 W on and 0.624 W off. The private TPU module passes six cycles, both native camera captures, and a thirty-second RTC wake. Power 6 and runtime 55 add its protected startup. Signed power 6 and runtime 55 pass normal startup, six-domain RTC restoration, and front/main capture with kernel 25. TPU power savings, further domains, and low sleep power remain open. |
| [pixel6a-gpu](drivers/pixel6a-gpu/README.md) | Mali-G78 Panfrost driver and a helper for GPU temperature and clock readings. | Partial. Startup passes. Fifty further signed runs pass all 150 shader and pixel checks at a fixed 151 MHz. The two-domain RAM provider passes RTC wake and camera checks. The ten-minute GPU-off arm averages 95.93 mA. Signed package startup, longer power pairs, and dynamic clocks remain open. |
| [pixel6a-mesa-g78](drivers/pixel6a-mesa-g78/pixel6a-mesa-g78.spec) | Private Mesa OpenGL, EGL, and GLES libraries for Mali-G78. | Device tested. Wayland EGL and GPU rendering passed. Vulkan is disabled. Full application coverage remains open. |
| [pixel6a-phosh-gdk](drivers/pixel6a-phosh-gdk/README.md) | GDK Wayland buffer scale fix and the freeze suspend setting. | Partial. Desktop startup passes. Long sleep cycles pass resume with the current Wi-Fi, modem, UFS, and runtime fixes. Whole-device power reduction remains open. |
| [pixel6a-mfc](drivers/pixel6a-mfc/README.md) | Native V4L2 H.264, HEVC, VP8, and VP9 decoding, SysMMU, and power control. | Partial. Signed release 3 passes normal reboot. All four codecs pass 900 Full HD frames each, stopped and truncated streams, and full-stream recovery. H.264 and HEVC resolution changes pass. Ten-bit HEVC and VP9 pass native P010 pixel checks. Each codec retains decoder state across RTC-woken sleep and delivers 300 frames after wake. H.264 High and HEVC Main/Main 10 pass 4K checks. Video Player starts in Wayland and uses the native decoder. Physical playback quality and further damaged streams need tests. |
| [pixel6a-gstreamer-v4l2](drivers/pixel6a-gstreamer-v4l2/README.md) | Private GStreamer V4L2 plugin with a capture buffer deadlock fix during seek. | Device tested. H.264 seeks pass. Release 4 adds native two-plane P010. Ten-bit HEVC and VP9 pass pixel checks. Signed installation and normal reboot pass. The plugin supports GStreamer 1.28.10. |
| [pixel6a-camera-gpio](drivers/pixel6a-camera-gpio/README.md) | S2MPG11 GPIO registration for six camera control lines. | Partial. Automatic GPIO startup passes with all outputs off. Front and main native capture pass with camera 25. Wide-angle capture still uses bounded manual power control. |
| [pixel6a-camera](drivers/pixel6a-camera/README.md) | IMX355, IMX363, IMX386, GS101 CSI, and checked camera power control. | Partial. All three sensors pass RAW, RGB, GStreamer, and bounded Camera app JPEG capture. Signed camera 25 and runtime 47 start front and main cameras in one native graph. Both sensors pass repeated capture, four app switches, and checked power handoff. Installation and normal reboot pass. Front and main rotation 270 is confirmed. Main JPEG orientation 6 and decode pass after reboot. Supplies turn off after capture. Native wide-angle power, autofocus, image tuning, and camera sleep power remain open. |
| [pixel6a-libcamera](drivers/pixel6a-libcamera/README.md) | Private libcamera 0.7.2 with GS101 support and software image processing. | Partial. All three sensors pass processed preview and Camera app JPEG tests. PipeWire and WirePlumber use the private libraries. Portal discovery and native front-camera idle power pass. Release 5 fixes metadata request cancellation and queued worker cleanup during stop. Ten local and ten signed photo sessions pass with one monitor process and no restart. Normal reboot and automatic front-camera startup pass. Image tuning remains open. |
| [pixel6a-rtc](drivers/pixel6a-rtc/README.md) | S2MPG10 time, checked alarms, and native PMIC alarm IRQ. | Partial. Signed release 4 and runtime 36 pass normal reboot. Nine awake hardware alarms pass on kernel 18. Startup does not set an alarm time. USB-free sleep cycles of 60.3 and 299.9 seconds and four decoder sleep cycles wake from RTC. All test alarms are cancelled. Longer wake cycles and backup retention need validation. |
| [pixel6a-vibration](drivers/pixel6a-vibration/README.md) | CS40L26A identification and bounded force feedback. Runtime owns firmware extraction, startup, and feedback integration. | Partial. The user confirmed the 100 ms pulse and incoming-call vibration. Automatic startup and feedback integration pass. The latest image has the vibration firmware marker and active startup service. Full output gain and vibration suspend need tests. The tested gain limit is ten percent. |
| [pixel6a-gnss](drivers/pixel6a-gnss/README.md) | SPI5 node, GPIO and supply checks, MCU wake, SSI transport, and BBD startup tests. | Partial. Signed GNSS 8 and runtime 37 pass startup and chip-version reads. The decoder handles split frames and ACKs. CRC checks and hardware restoration pass. Firmware loading, Linux GNSS, GPS service integration, and a satellite fix remain open. |
| [pixel6a-modem](drivers/pixel6a-modem/README.md) | SPI9, PCIe, CP memory, S5123 firmware boot, SIT communication, and packet queues. | Partial. CP boot, home LTE registration, LTE data, SMS sending and reception, and native call speech in both directions pass. Speaker and earpiece call volume follow the slider. The latest image starts and registers the modem automatically. IMS/VoLTE, 2G data, and long-term operation remain open. |
| [libsamsung-sit](drivers/libsamsung-sit/README.md) | Public SIT and AIMS codecs with a C interface. | Release 3 passes COPR codec and C interface tests. S5123 SIM padding and flat file metadata fixes pass live identity reads. |
| [pixel6a-modem-tools](drivers/pixel6a-modem-tools/README.md) | Private SIT ModemManager and mm-sit-tool. | Partial. All 21 COPR tests pass. Detection, enable, carrier selection, LTE registration, data, SMS, call speech, and call volume pass. Runtime selects the private SIT executable through the standard service. IMS/VoLTE and long-term operation remain open. |
| [pixel6a-modem-daemon](drivers/pixel6a-modem-daemon/README.md) | Public RFS, GEMS, radio extension, and GIPC channel handlers. | Partial. RFS and OEM startup pass. Release 3 adds the GEMS temperature response and passed all 44 package tests. Three long sleep cycles passed without early modem wake. Runtime starts the file services before CP boot. Repeat sleep and long-term operation tests. |

## Manual driver preparation

Camera, RTC, vibration, GNSS, and modem first used separate manual
preparation stages. The earlier tests used 180-second recovery timers.
The current runtime starts RTC, vibration, and modem automatically. It
runs the short GNSS check and then removes its test modules. Camera GPIO
startup is automatic. Camera clock and PMIC audit modules remain manual.
Full camera capture and GNSS support remain incomplete.

The following notes describe the earlier preparation stages.

Bluejay uses CS40L26A. Its Device Tree deletes the common CS40L25A node.
Do not select CS40L25A or CS40L50 from the common audio file.
The initial Samsung GPIO driver has no direction-read handler. Kernel
releases 3 and 4 add checked direction reads for PERIC and GPA6 banks.
Keep the driver preflight checks. GSA stays excluded. The RTC test reads
time but does not set the system clock.
After recovery, the clock returned to image build time. A new RPM
signature passed after the system clock was set from the host.
The initial kernel has RTC, GNSS, WWAN, and memoryless force feedback
support disabled. Release 5 enables the RTC class for manual read-only
tests. The test stages keep the exact stable kernel ABI. The other native
interfaces still need a kernel build and device tests.
The early tests had no native modem PCIe controller node. The current
runtime prepares the kernel ports before CP boot. Modem startup and
registration now pass.

All seven manual test modules compile and link for the current stable
kernel in COPR. Earlier local checks also applied the GNSS overlay to
the builder's previous kernel DTB. SIT codec vectors, truncated frames,
maximum sizes, and buffer limits passed with AddressSanitizer and
UndefinedBehaviorSanitizer.
No proprietary blob, calibration data, or SSH key is included.

## Manual suspend results

On 26 December 2026, one manual `freeze` (`s2idle`) cycle completed.
The user could use SSH after resume. Wi-Fi then reported a firmware
crash. The second suspend attempt failed because the Wi-Fi driver held
a wake lock. Device `0000:01:00.0` returned `-1` from
`dhdpcie_pci_suspend`. Systemd reported `Operation not permitted`.
Kernel statistics show one successful attempt and one failed attempt.
The exact cause of the first firmware crash is not confirmed.

SSH, Phosh, and protection services stayed active. The suspend service
remained failed after the second attempt. Keep readiness partial.
Deep suspend was not tested. Keep automatic suspend disabled.
See the [test report](https://github.com/BOPOHA/pixel6a-builder/blob/main/docs/driver-support.md#wi-fi-suspend-work-27-december-2026).

None of the five preparation drivers needs only human validation.
Each still has a code or kernel gap. On 27 December 2026, the user
confirmed Bluetooth headset audio and
browser microphone input through YouTube voice search. This does not
identify which microphone the browser selected. Headset microphone input
remains untested. The user also confirmed NFC target detection with
`nfctool`. One physical scan found a tag. Repeat after tag removal.
Two later read-only tests read raw card directory data. NDEF reading and
other NFC functions remain untested.

## Earlier configuration build records

| Package | Release | Successful COPR build |
| --- | --- | --- |
| `pixel6a-boot-support` | `1.0-2.fc45` | [11598550](https://copr.fedorainfracloud.org/coprs/build/11598550) |
| `pixel6a-phosh-gdk` | `3.24.52-5.fc45` | [11598551](https://copr.fedorainfracloud.org/coprs/build/11598551) |
| `pixel6a-gstreamer-v4l2` | `1.28.10-3.fc45` | [11598553](https://copr.fedorainfracloud.org/coprs/build/11598553) |
| `pixel6a-runtime` | `1.0-3.fc45` | [11598554](https://copr.fedorainfracloud.org/coprs/build/11598554) |
| `pixel6a-vibration` | `7.3.0-2.fc45` | [11598624](https://copr.fedorainfracloud.org/coprs/build/11598624) |

The four configuration builds use source commit `dc116d9`.
The vibration correction uses source commit `7d76eb8`.
The unchanged stable packages retain their successful builds.
The [GitHub image workflow](https://github.com/BOPOHA/pixel6a-builder/actions/runs/52013805906)
built all three images and verified the uploaded artifact and image hashes.
The phone was flashed with the local images.

## Source layout

Each package has `drivers/PACKAGE/PACKAGE.spec` and adjacent sources.
See [package naming rules](AGENTS.md) and [module builds](docs/module-builds.md).
Import downstream code through documented RPM patches. Preserve source
pins and license headers. Keep exact kernel ABI requirements.
The private Mesa libraries use a separate prefix. Fedora Mesa stays installed.

[pixel6a-boot-support](drivers/pixel6a-boot-support/README.md) supplies
initramfs USB networking, SSH, and root checks.
[pixel6a-runtime](drivers/pixel6a-runtime/README.md) supplies protected
hardware startup and retained stock firmware extraction.
The runtime owns NFC startup. The NFC driver RPM contains the module only.

## Public builds

Configure the package entries once with the `main` branch and the current
`drivers/` layout. Repeat setup when the project, source branch, or driver
layout changes:

```sh
make copr-sync
```

Push source changes before each build. The build targets submit the
configured package entries:

```sh
make copr-build package=kernel-pixel6a
make copr-build package=pixel6a-trusty
make copr-build package=pixel6a-wifi-vendor
make copr-build-all
```

`copr-build` returns a build ID. COPR creates the source RPM from Git.
`copr-build-all` submits all packages in dependency batches.
It builds the kernel before external modules, Trusty before GSA, and
GSA before AOC. Independent packages build in the same batch.
It waits for all builds and reports failures.
The default project is `vorona/pixel6a-copr`. The default source branch is
`main`. Set `copr_project` or `copr_chroot` for another build target.
`copr_ref` selects the branch during explicit `copr-sync` setup.

The public repository supplies the exact kernel development RPM:
`https://download.copr.fedorainfracloud.org/results/vorona/pixel6a-copr/fedora-45-aarch64/`.
A standard Fedora kernel development RPM cannot replace its interfaces.

## Native source exports

```sh
make native-vendor-source source_archive=out/native-vendor-source.tar.xz
make native-trusty-source source_archive=out/native-trusty-source.tar.xz
```

The exporters use the current driver specs. They check the Linux archive,
apply patches without fuzz, and record the source revision, expanded
spec, exact kernel ABI, and SHA256 values. They do not build an SRPM.
Signed COPR RPMs remain the release files. Keep signature checks enabled.

## Cleanup

```sh
make clean
```

This removes local `out/` and `build/` files. Save required inputs first.
After a complete successful COPR rebuild, remove old package entries and
old builds. Keep the latest successful build for each current package.
Keep the signing key and the aarch64 build repository.
The full source and release history remain in Git.

## Maintainer and license

Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>.
GitHub: [@BOPOHA](https://github.com/BOPOHA).

The root [LICENSE](LICENSE) is MIT. It covers original scripts,
configuration, specs, and documentation. Kernel patches use GPL-2.0-only.
New Device Tree files can use GPL-2.0-only OR MIT. Imported source keeps
its original license headers. Do not change existing GPL-only licenses.
Do not commit proprietary firmware, calibration data, or SSH keys.

## Vibration kernel and firmware tests

On 27 December 2026, [kernel build 11598885](https://copr.fedorainfracloud.org/coprs/build/11598885)
produced `kernel-pixel6a-7.3.0-3.fc45`.
[Vibration build 11600495](https://copr.fedorainfracloud.org/coprs/build/11600495)
produced `pixel6a-vibration-7.3.0-8.fc45`. Both signed RPMs are installed
on the test phone. Their signatures and module lookup passed.

Kernel release 2 caused an early SError when the GPIO direction callback
read a GSA register during GPIO registration. Release 3 enables direction
reads only for GS101 PERIC banks. The failed release 2 build was removed.
Release 3 also rebuilds the module index after a kernel RPM upgrade.
The kernel ABI and configuration remain unchanged.
The corrected kernel reached Fedora and Phosh in the Fastboot RAM test.
The installed boot partition remains unchanged. Its boot-slot confirmation
check rejects the different installed kernel during this RAM test.

The manual reset test read CS40L26A revision A1 and global output disabled.
Reset was already released at the start. Release 5 asserts it first and
restores the saved GPIO state after identification.

Native firmware startup first timed out during a 4096-byte I2C write.
The controller uses its 100 kHz default and a 100 ms timeout.
Release 7 sets firmware write chunks to 128 bytes in `CL_DSP_MAX_WLEN`.
Stock firmware 7.2.81, the input device, and 14 RAM waveforms then started.
One 50 ms standard rumble upload, play, stop, and erase sequence completed
at no more than ten percent gain. Heartbeat advanced and vibration state
returned to idle. No output error was logged.

Driver removal restored the GPIO state. Managed IRQ release logged power
management error -13. Release 8 removes requested IRQ handlers and the
regmap IRQ chip before power management teardown. The repeated release 8
test passed without IRQ cleanup errors. A second startup and removal test
also passed without another output pulse. The user felt the 100 ms pulse.
Upload, play, stop, erase, and GPIO restoration passed. SSH, Phosh, CPU
protection, charge policy, and protected audio remained active. The independent recovery timer
was stopped after the health checks. Stock extraction kept `super` read-only.
No proprietary firmware entered Git or COPR. No automatic vibration startup
was added. Normal startup, desktop feedback, full output gain, and suspend
remain untested.

## GNSS preflight and stock interface

The repeated GPIO check on 27 December 2026 reached GPA6 host request.
Kernel release 3 has no direction-read handler there. It stopped before
wake and receive. The test modules were removed. All four controller
nodes returned to disabled. Phone protection and Phosh checks passed.
Kernel release 4 adds only GPA6 to the existing PERIC direction-read scope.
GSA stays excluded. GNSS release 2 requires the corrected kernel and logs
each GPIO direction and logical value. Its signed COPR build passed.
Both signed builds passed: kernel [11600512](https://copr.fedorainfracloud.org/coprs/build/11600512)
and GNSS [11600513](https://copr.fedorainfracloud.org/coprs/build/11600513).
Both RPM signatures passed on the phone. The rootless boot image and
Fastboot RAM test passed. The running kernel build ID matches the installed
image. All four GPIO direction reads passed. MCU wake returned ETIMEDOUT.
The test removed its modules and restored all four controller nodes.
Phone protection and Phosh remained active. The installed boot partition
remains unchanged.

GNSS release 4 also passed its signed COPR build
[11600598](https://copr.fedorainfracloud.org/coprs/build/11600598). It passed
GPIO reads and output readback, but wake timed out after 100 polls and
four retries. Stock wiring, SPI feedback delay, and the 250 ms startup
delay are confirmed. The three native GNSS supplies are disabled. Google
keeps the corresponding S2MPG11 LDO9S, LDO10S, and LDO11S supplies on.
Release 5 adds checked manual supply control and saved-state checks. Its signed
COPR build [11600623](https://copr.fedorainfracloud.org/coprs/build/11600623)
passed. Its signatures passed on the host and phone. It is installed.
MCU wake passed on the first poll after the supplies were enabled. This
confirms that missing GNSS power control blocked wake. The separate SSI
test passed its handshake and read a header with status zero and length
zero. No payload was received. No firmware or application command was sent.

GPIO state and all three supply enable states were restored. The supplies
returned to disabled. Both modules were removed, and all four controller
nodes returned to disabled. Phone protection and Phosh stayed active.
The recovery timer was stopped. Manual overlay removal still logs property
memory leak warnings. No automatic GNSS startup was added.

A read-only stock inventory found Android LHD, gpsd, and GNSS HAL files.
Google uses the BBD transport with those Android services. The native Linux
GNSS class, firmware startup, and satellite fix need separate work.
No firmware or location data was copied into Git or COPR.

## Persistent GNSS startup check

Runtime `1.0-4.fc45` passed signed COPR build
[11600767](https://copr.fedorainfracloud.org/coprs/build/11600767).
All runtime tests passed. RPM signatures passed on the host and phone.
The tested kernel release 4 is installed in `boot_a`. Runtime release 4
and GNSS release 5 are installed. `pixel6a-gnss-check.service` passed when
enabled and ran automatically after a normal reboot. It checks the running
kernel build ID before GPIO access. It restores supply and GPIO state and
removes both test modules. Phosh and protection services started. No
system services failed. No recovery timer remained. The service does not
load firmware or provide a GNSS class, gpsd connection, or satellite fix.

## RTC class tests

Kernel release 5 passed signed COPR build
[11600777](https://copr.fedorainfracloud.org/coprs/build/11600777).
RTC release 2 passed signed COPR build
[11600792](https://copr.fedorainfracloud.org/coprs/build/11600792).
Signatures passed on the host and phone. The rootless test boot image
passed its checks and reached Fedora through Fastboot RAM boot. The test
RPMs were installed after boot. The kernel build ID check passed. GNSS,
Phosh, and protection checks passed. Boot-slot confirmation rejected the
unchanged installed boot image, as expected during this RAM test.

The release 2 read latch test passed. Two separate class load, read, and
remove tests passed. `/dev/rtc0` and sysfs reported valid UTC time.
Repeated `RTC_RD_TIME` ioctls advanced by one second and agreed with sysfs.
No alarm attribute was present. Removal removed the class device and node.
No kernel warning or fault appeared during these tests. Phosh and
protection checks passed. Each recovery timer was stopped after cleanup.

The installed `boot_a` was unchanged. Kernel and RTC RPMs were restored to
releases 4 and 1 after the tests. No RTC startup policy was added. Time
setting, alarms, backup power, and boot time policy remain open.

The return to normal boot passed. The kernel build ID matched the installed
image. GNSS startup ran automatically and passed. Phosh, protected audio,
CPU protection, and charge policy were active. No system services failed.
No RTC class device, test module, or recovery timer remained.

## Earlier read-only RTC startup

Runtime `1.0-5.fc45` passed signed COPR build
[11600898](https://copr.fedorainfracloud.org/coprs/build/11600898).
All 47 local runtime tests passed. Signatures passed on the host and phone.
The tested kernel release 5 was flashed to `boot_a`. Userdata and vendor
boot were unchanged. The installed signed kernel and RTC RPMs matched the
running kernel build ID. Runtime release 5 owns RTC startup and its preset.

RTC startup passed with an independent recovery timer. A normal reboot
then started the read-only class automatically. `/dev/rtc0` remained
available. Ioctl time reads agreed with sysfs and advanced. GNSS startup
and boot-slot confirmation passed. Phosh and protection services were
active. No system services failed. No recovery timer remained. The RTC
module stays loaded at idle. A repeated service start also passed with the
existing module. The service does not set the system clock,
hardware time, or alarms. Boot time policy, time setting, alarms, and
backup power remain open.

## Camera clock and PMIC device checks

Camera release `7.3.0-3.fc45` passed signed COPR build
[11600906](https://copr.fedorainfracloud.org/coprs/build/11600906).
Both modules compiled and linked with Clang and `W=1` against kernel
release 5. Signatures passed on the host and phone. The RPM was installed
separately. It has no startup service. Each test used an independent
180-second recovery timer.

The pinned stock Bluejay Device Tree selects these clocks:

| Sensor | Output | Required rate | Reported current rate |
| --- | --- | --- | --- |
| Rear IMX363 | CIS_CLK3 | 26 MHz | 24.576 MHz |
| Rear IMX386 | CIS_CLK0 | 24 MHz | 24.576 MHz |
| Front IMX355 | CIS_CLK1 | 24 MHz | 24.576 MHz |

The read-only audit covers CIS_CLK0 through CIS_CLK3. All select `oscclk`
at 24.576 MHz. Requests for 24 MHz and 19.2 MHz round to 12.288 MHz.
A 26 MHz request rounds to 24.576 MHz. None of the eight current parent
rates gives exact 24 MHz, 19.2 MHz, or 26 MHz with the checked divider
range of 1 through 32. The spare PLL reports 2.39616 GHz on this image.
The clock source shares that PLL with memory and CORE paths. Changing the PLL from a camera helper
is not qualified. Clock and firmware ownership need checks.
No clock parent, divider, gate, PLL, sensor reset, or sensor supply changed.
These kernel readings do not prove physical clock pin output.

The separate stock PMIC sequence passed. The matrix read zero. GPIO output
returned to zero and direction returned to 63. Both test modules were
removed. No kernel warning or fault appeared during the tests. Phosh,
protected audio, CPU protection, charge policy, GNSS, and persistent RTC
checks passed. No system services failed. No recovery timer remained.
Sensor clock correction, supplies, identification, CSI, ISP, and capture
remain open. No camera startup policy was added.

## Modem resource checks

Modem `7.3.0-2.fc45` passed signed COPR build
[11601022](https://copr.fedorainfracloud.org/coprs/build/11601022).
The module compiled and linked with Clang and `W=1` against the exact
stable kernel ABI. The offline SIT vectors and buffer limits passed.
RPM signatures passed on the host and phone. The RPM was installed
separately. Two manual load, check, and removal tests passed on kernel
release 5. Each test used an independent 180-second recovery timer.

| Resource | Result |
| --- | --- |
| Native SPI9 at `0x10d20000` | Present. The USI parent and SPI controller are disabled. No driver is bound. |
| SPI9 clock handles | Both resolve. Mask 3, errors `0,0`. No rate read or clock enable was done. |
| Modem PCIe channel 0 at `0x11920000` | No native controller node or endpoint. |
| Native HSI1 clock provider | Absent. TOP clock outputs alone do not provide the local HSI1 clocks. |
| CP interface | No native node. |
| Four named CP memory regions | No native nodes or early reserved-memory records. Both node masks are zero. |
| Inherited CP physical reservations | All four are present. Flat reservation mask 15. `/proc/iomem` lists all four ranges as reserved. |
| Synthetic SIT codec | Passes. No modem data was exchanged. |

The old controller check used an invented compatible string. The new
check uses the stock channel 0 ELBI address. It does not select the
working Wi-Fi controller on channel 1. Linux SPI bus numbers are assigned
at startup. The test identifies stock SPI9 by its native Device Tree path.

The stock-to-native Device Tree handoff already preserves CP physical
reservations. Keep them when adding native named memory nodes. Missing
node records do not mean these physical ranges are free. A runtime overlay
cannot create early reserved-memory records or reserve memory already in use.

The PCI list stayed unchanged. Wi-Fi stayed connected. No kernel warning
or fault appeared during either test. Phosh, protected audio, CPU protection,
charge policy, GNSS, persistent RTC, and boot-slot confirmation checks
passed. No system or user services failed. No recovery timer remained.
The modem module stayed unloaded. No modem power, reset, PCI configuration,
firmware, shared-memory data, or mailbox state was written.

The next kernel stage must add and test the native HSI1 clock provider,
PCIe channel 0 resources, and CP memory nodes. SPI9 activation and cleanup
need a separate test. Protected CP control, authenticated boot, mailbox,
DMA queues, WWAN ports, calls, and mobile data remain open. No automatic
modem startup or image dependency was added.

## LTE and SMS checks

Modem `7.3.0-10` passes signed COPR build
[11602049](https://copr.fedorainfracloud.org/coprs/build/11602049/). Runtime
`1.0-11` passes all 50 tests in build
[11602035](https://copr.fedorainfracloud.org/coprs/build/11602035/). Both RPMs
are installed on the phone. Normal reboot passes modem startup, Phosh, SSH,
CPU protection, protected audio, charge policy, and slot confirmation.

The home LTE connection passes a carrier DNS query and HTTPS status 204
through the modem interface. The successful test uses 9,215 interface bytes.
No speed test was run. SMS sending passes and the recipient confirmed
delivery. Three replies arrived from the same recipient. One contains the
original test text. Private phone numbers and message records stay on the phone.

The first APN change can cause the CP to register again. A second connection
passed. The private phone profile uses manual connection and metered data.
The image has no carrier-specific profile. Later call tests passed speech
in both directions and sufficient speaker and earpiece volume. IMS/VoLTE,
2G packet service, and long-term operation remain open.

## Incoming call alerts

The user confirmed the standard ringtone and a short vibration on a real
incoming call on 27 December 2026. Runtime release 17 requires the missing
`libcanberra-backend-pulse` package. It enables protected first-use ringtone
output and keeps saved user mute settings.

Runtime release 18 owns vibration firmware extraction, startup, the input
rule, and the device feedback theme. It requires vibration release 9. The
driver package has no runtime dependency. Its kernel code is unchanged
from release 8. Incoming call vibration uses a 100 ms rumble pulse with the
tested ten percent gain limit. Automatic startup and incoming feedback
invocation passed after normal reboot. Full gain and vibration suspend
still need tests.

Native call speech works in both directions. The native call output stayed at 35 percent during the initial volume
test. At 100 percent, the user confirmed sufficient speaker and earpiece volume and
working slider control. Runtime release 19 keeps the selected volume
across service restarts and calls. The modem was already at its maximum
volume setting. Saved volume restoration passed after normal reboot.

Signed COPR runtime build
[11602344](https://copr.fedorainfracloud.org/coprs/build/11602344) and vibration
build [11602329](https://copr.fedorainfracloud.org/coprs/build/11602329) passed.
Both RPMs were installed over USB with signature checks. Package verification
and normal reboot passed. Phosh, ModemManager, speaker protection, and
vibration startup remained active. All 69 AOC services were present. No
system services failed. Native call controls restored 100 percent volume
and closed cleanly. The known faulty AOC release 2 build was removed from COPR.

## Long sleep checks, 29 December 2026

Kernel 16, modem 17, runtime 29, Wi-Fi 9, and modem daemon 3 passed three
watched sleep cycles. Kernel entry-to-exit intervals were 85.5, 301.2,
and 307.7 seconds. Each test used Wi-Fi D0 mode. The screen stayed off
until Power. The first desktop return took 2.6 seconds. Both SSH paths,
modem registration, three small LAN gateway packets, and protection
checks passed after each wake.

There was no early modem wake. The CPU guard kept its process and had
no watchdog restart. Wi-Fi firmware traps and command timeouts were zero.
UFS, PHY, PCI power, and kernel error counts were zero. The GEMS response
fix and CPU sleep unit came from signed RPMs. Temporary tracing was removed.

Runtime 1.0-30 selects the tested Wi-Fi D0 setting in its existing startup
script. It requires Wi-Fi 7.3.0-9 or later. The driver still completes the
firmware D3 handshake and host-ready wake. No new service or kernel build
is needed. New userdata builds must require runtime 1.0-30.
Wi-Fi client operation and these repeated resume tests pass. Sleep power
use remains unmeasured. Keep automatic suspend disabled.
The installed boot image must use the same kernel as root before slot
confirmation.

Signed [COPR build 11607007](https://copr.fedorainfracloud.org/coprs/build/11607007)
passed all 58 runtime package tests. Host and phone signature checks and
installation passed. A normal reboot selected D0 `Y` from runtime 1.0-30
without a manual write. RPM verification passed. Both SSH paths, Wi-Fi
association, small LAN gateway tests, modem registration, Phosh, and
protection services passed. The CPU guard had no restart. No startup job
or failed system service remained. Test tracing was removed before reboot.
The builder requires runtime 1.0-30 for new userdata images.

## Unattended review, 29 December 2026

RTC release 3 adds checked time writes. Runtime release 31 reads RTC before
system initialization and never moves system time backward. Its timer
writes hardware UTC only after NTP synchronization. The signed RPMs and
normal phone reboot pass. Runtime release 32 also requires GNSS release 6.
The GNSS receive function now checks length limits in both SSI headers.
Nine regression cases and the manual device transport test pass.

Thirty standalone NFC polls pass. Twenty keep the controller powered.
No tag data was read. A generated ten-minute 1080p H.264 stream passes
all 18000 hardware-decoded frames. Twenty GPU shader checks pass at
151 MHz. Bluetooth discovery stays active for two minutes, then stops
cleanly. Wi-Fi LAN traffic and protection services remain available.

Camera PMIC restoration passes on kernel 16. All four sensor clocks remain
24.576 MHz. No checked parent provides exact 24 or 26 MHz. Stock and Fedora
Device Tree metadata agree on the external oscillator. Sensor clocks need
a checked fix before sensor power and identification. GNSS firmware startup
and satellite reception also remain incomplete.

See the [driver work and remaining tests](https://github.com/BOPOHA/pixel6a-builder/blob/main/docs/unattended-driver-review.md).
The image files were not rebuilt or flashed during this review. No cellular
traffic, call, SMS, or audio recording test was run. No private firmware,
SSH key, phone number, SIM record, or card payload was committed.

| Updated package | Release | Successful COPR build |
| --- | --- | --- |
| `pixel6a-rtc` | `7.3.0-3` | [11607044](https://copr.fedorainfracloud.org/coprs/build/11607044) |
| `pixel6a-gnss` | `7.3.0-6` | [11607126](https://copr.fedorainfracloud.org/coprs/build/11607126) |
| `pixel6a-runtime` | `1.0-32` | [11607128](https://copr.fedorainfracloud.org/coprs/build/11607128) |

The GNSS build uses source commit `9130c6f`. Runtime uses `5073289`.
All 65 runtime tests and nine GNSS receive cases pass. RPM signatures
pass on the host and phone. The kernel ABI remains unchanged.

Runtime 32 and GNSS 6 passed signed installation and normal reboot. RTC
advanced boot time at 7.13 seconds. GNSS restored state and finished at
9.29 seconds. RTC synchronization passed after NTP at 61.53 seconds. Both
SSH paths, Wi-Fi LAN traffic, Phosh, modem registration, and all checked
hardware services passed. No system service failed. No recovery timer
remained active.

## Charge policy repair, 29 December 2026

The old timer checked capacity and temperature only. It did not check
presence, health, or voltage. A sensor read error could stop the helper
before charge inhibit. Runtime 33 checks all five readings on every run.
Invalid, missing, or unreadable readings select inhibit. A control write
or readback failure requests inhibit and reports failure.

The policy stops charging at 80 percent and restarts at 78 percent. It
keeps the selected state at 79 percent. Manual and timer controls use one
lock. Fourteen regression tests pass. The candidate passed on the phone
at 98 percent with charge inhibit active. Physical USB removal, charge
current at the thresholds, and temperature limit tests remain open.

Signed COPR build [11609055](https://copr.fedorainfracloud.org/coprs/build/11609055)
uses source commit `3087505` for runtime `1.0-33`. All 79 package tests pass.
Host and phone signatures pass. The installed RPM passed verification.
The builder requires runtime 33 for new userdata images.

The installed signed runtime 33 RPM passed verification and normal reboot.
Four automatic timer runs checked all five readings and selected charge
inhibit at 98 percent. Both SSH paths, Phosh, modem registration, and
protection services passed. No system service failed. Physical charge
current and USB removal tests remain open.

## USB-free sleep power check, 29 December 2026

Kernel 16, modem 17, Wi-Fi 9, and runtime 33 passed resume after a
708.565-second whole cycle through logind. Both sleep notices passed.
Wi-Fi restored its retained D0 state without a timeout. The CPU guard had
no restart. The boot ID stayed unchanged, and no system service failed.
The user confirmed that the screen woke before Power. A modem wake GPIO
request was recorded around resume. Its message needs identification.

The gauge charge difference was 48000 microampere-hours. The coarse
whole-device estimate was 244 mA and 1.02 W. USB stayed disconnected.
Kernel 16 has CPU idle and idle tick suppression disabled. The phone has
no CPU idle driver, although its Device Tree includes idle-state nodes.
These functions need a separate kernel test. Keep the tested Wi-Fi D0
setting and automatic suspend disabled.

A second USB-free whole cycle lasted 1401.790 seconds. The user confirmed
that the screen stayed off until Power. Wi-Fi D0 resume passed. The CPU
guard had no restart. The boot ID stayed unchanged, and no system service
failed. Charge use was 100000 microampere-hours. The coarse whole-cycle
estimate was 257 mA and 1.06 W. No SIT receive header was recorded during
sleep. Headers appeared after resume. This does not identify the earlier
unrequested wake. Temporary tracing and recovery were removed.

The first two measurement helpers started `suspend.target` directly.
This bypassed logind and its ModemManager sleep notice. Those short
cycles are invalid for normal-suspend qualification. The corrected helper
uses logind and waits for its resume notice. Driver RPMs remain unchanged.

The Wi-Fi and Bluetooth test lasted 605.212 seconds. Ten Wi-Fi scans,
thirty LAN echo replies, and sixty Bluetooth state checks passed.
Wi-Fi stayed connected at 5200 MHz. Discovery stopped correctly. The CPU
guard had no restart, and no system service failed. Headset traffic,
2.4 GHz Wi-Fi, and access point mode remain untested.

## Clean GS101 sleep result, 30 December 2026

Kernel release 18 adds the clean WFI fallback after a failed GS101 sleep
entry. The RPM checks the actual callbacks and rejected-state accounting.
A 45.5-minute USB-free RAM test passed Power wake, Wi-Fi, modem registration,
Bluetooth discovery, and service recovery. The timer retry loop did not
return. No checked kernel, UFS, PHY, modem PCIe, or Wi-Fi error occurred.
The coarse power estimate is 224 mA and 0.89 W. Deep PSCI sleep remains
unresolved. Signed COPR build 11611162 and two normal boots now pass.

## Signed kernel 18 device check, 30 December 2026

COPR build [11611162](https://copr.fedorainfracloud.org/coprs/build/11611162)
passed from source `436ef93`. Host and phone RPM signatures passed. The
normal builder produced a checked `boot.img`. The installed RPM and boot_a
contain the same signed kernel. Full partition readback passed. Two normal
boots passed. The temporary RAM recovery guard is removed.

Slot confirmation, Phosh, protection services, modem registration, Wi-Fi
scans, small LAN transfers, and Bluetooth discovery pass. No system service
failed. Known startup notices match the prior RAM boot. No other checked
kernel, UFS, PHY, modem PCIe, or Wi-Fi fault occurred. Userdata and vendor
boot were kept. The WFI fallback is persistent. A watched sleep test of the
signed image remains open. The clean RAM build of the same source fix
passed the earlier 45.5-minute USB-free sleep test.

Ten NFC polling cycles and 300 generated Full HD H.264 decode frames pass
on the signed kernel. The RTC native-child read test also passes after a
local stock-latch correction. Its alarm IRQ resource is 128. The persistent
RTC release 3 and clock policy are restored after the test. Native alarm
handling and writes remain open. The local native RTC candidate is not
part of an RPM. No automatic wake alarm was set.

## Checked RTC alarms, 30 December 2026

RTC release 4 uses the existing S2MPG10 MFD child and native alarm IRQ.
Six awake alarms pass on signed kernel 18. The final three-alarm test
also passes module removal and clock service restoration. Alarm writes
check dates, update completion, and hardware readback. C tests cover all
alarm I/O failures. Reset and oscillator controls are unchanged.

Runtime 34 requires RTC 4. It checks the driver and wake capability. It
does not set an alarm time. A wake-capable RTC is held by the Linux alarm
subsystem. Use a normal reboot for driver replacement. Sleep wake and
backup retention remain open.

## Signed driver checkpoint, 30 December 2026

| Package | Release | COPR build |
| --- | --- | --- |
| RTC | `7.3.0-4` | [11611487](https://copr.fedorainfracloud.org/coprs/build/11611487) |
| MFC | `7.3.0-3` | [11611543](https://copr.fedorainfracloud.org/coprs/build/11611543) |
| GStreamer V4L2 | `1.28.10-4` | [11611544](https://copr.fedorainfracloud.org/coprs/build/11611544) |
| Runtime | `1.0-36` | [11611577](https://copr.fedorainfracloud.org/coprs/build/11611577) |

Host and phone signature checks pass. All four packages are installed.
Normal reboot passes on signed kernel 18. Phosh, RTC startup, boot slot
confirmation, modem registration, Wi-Fi, Bluetooth, and protection services
pass. No system service fails. New checked kernel, UFS, PHY, modem PCIe,
and Wi-Fi fault counts are zero. The runtime build passes 79 tests.
Eight further CPU guard tests pass locally. No cellular test is used.

RTC alarms, native codecs, P010 capture, resolution changes, and stopped
or truncated stream recovery have device evidence. RTC sleep wake,
backup retention, desktop video playback, and codec sleep state remain
open. GNSS firmware startup, camera clock control, and dynamic GPU rates
remain implementation work.

A further 302.7-second Wi-Fi and Bluetooth check passes after the signed
update. Five Wi-Fi scans, fifteen LAN echo replies, and thirty Bluetooth
state checks pass. Discovery stops correctly. The desktop user has no
failed services. Settings, Calls, Chatty, Video Player, and Terminal are
installed. The test uses only the local network.


## Sleep power and incomplete drivers, 30 December 2026

Sleep power remains open. A five-minute USB-free cycle on signed kernel 18
uses 22000 microampere-hours. The coarse whole-cycle estimate is 264 mA
and 1.08 W. This is one sample. It includes preparation and resume.
Automatic suspend remains disabled.

Partial driver support can affect power and wake. This is a possible cause,
not a confirmed cause for each driver. Record loaded modules, active
services, regulator state, and wake sources in each power test. Check power
again after each new driver becomes active.

The front IMX355 clock change is in kernel release 19 source. It accepts
24.576 MHz and gives a 368.64 MHz link with four lanes. It uses the public
GS101 clock entry. It keeps the shared PLL rates unchanged. The module
compiles against the exact kernel 18 development files with Clang and W=1.
This is a source and build check. Sensor power, identification, CSI, and
capture still need device tests. Rear IMX363 and IMX386 need separate clock
and power checks. No camera startup service was added.


Kernel 19 source also defines the missing S2MPG11 camera I/O supply at
1.8 V. The front ID trial stops because kernel 18 has no constraints for
this regulator. The new supply stays off at boot. The fragment passes
checks against the signed Device Tree. The complete patched Device Tree
compiles. A new kernel boot is required to test power enable.

The camera and GNSS source changes remain unpublished. The installed
signed checkpoint stays in use. New sensor and CSI probes stay manual.
No camera or GNSS firmware startup service is added. Remove manual test
modules and check restored supplies before each sleep power baseline.


The GNSS SPI comparison found a separate transfer bug. The driver sets
polling when DMA channels are absent, but ignored it above 32 bytes.
The correction completes the measured 35-byte transfer. Sixty-four source
regression cases pass. The old source fails the polling check. Normal
interrupt mode, DMA, and error IRQ handling stay available. No wake IRQ
is masked. No valid GNSS startup reply arrives after this correction.
The signed kernel build and firmware startup remain required.


## Other driver coverage gaps

The 30 December device inventory exposes no Linux IIO device.
iio-sensor-proxy is installed but inactive. Motion, compass, automatic
brightness, and proximity support need a stock transport audit and Linux
interfaces. The missing interface does not prove that sensors are powered
off. Include their state in the sleep power review.

fprintd and libfprint are absent. No fingerprint hardware driver or secure
authentication path is qualified. Check the stock transport and secure
service requirements before adding packages or startup.


Read-only stock inspection identifies sensors.usf.so, libsensorsuez.so,
the sensor multihal service, generic context-hub service, and Goodix
fingerprint service. USF references display_info, hall_effect_service,
magcc, and uinput device paths. Goodix startup references goodix_fp and
fth_fd. These are integration leads. No Android service or physical
sensor test was run. Private stock inputs stay outside Git and COPR.

## Camera and GNSS signed source checkpoint

Kernel 19, camera 4, and GNSS 7 pass COPR builds
[11620829](https://copr.fedorainfracloud.org/coprs/build/11620829),
[11620834](https://copr.fedorainfracloud.org/coprs/build/11620834), and
[11620835](https://copr.fedorainfracloud.org/coprs/build/11620835).
The package entries use source commit `bb7f693`. Camera and GNSS require
kernel 19. Signed installation and two normal kernel boots pass.
The builder installs GNOME Camera, its desktop portal, and libcamera
backends. Sensor capture and a satellite fix remain open.


## Front camera identification

The IMX355 returns sensor ID `0x0355` in four manual device checks.
The first three pass in one boot. A further check passes after the second
normal kernel 19 boot. Both camera supplies report voltage ready. The
24.576 MHz clock, reset, and temporary I2C controller pass. Saved pin,
supply, controller, and protection service state is restored.

The temporary controller needs `samsung,clkreq-on`. Pull-ups alone do not
fix the transfer timeout. Camera release 5 includes the checked manual
script and its temporary overlay. No sensor starts automatically.
Raw capture, the rear sensors, CSI, ISP, and image quality remain open.
GNOME Camera and its portal and libcamera backends are installed on the
phone and selected by the builder. App startup passes. No camera frame
has passed.


The local shared camera helper also passes both rear sensor ID checks.
IMX386 returns `0x0386`, and IMX363 returns `0x0363`. Every selected supply
reports voltage ready. Saved hardware state is restored. Camera release 6
includes all three checks in one manual RPM helper. No sensor stream or
raw frame has passed. IMX363 still needs a matching capture clock table.

## Signed camera 6 device result

Camera release 6 passes [COPR build 11620983](https://copr.fedorainfracloud.org/coprs/build/11620983)
from source commit `158ce36`. Host and phone signature checks pass. The
installed RPM passes file verification. All three packaged sensor ID tests
pass on signed kernel 19. Supply, pin, reset, controller, and protection
state is restored. GNOME Camera and its portal and libcamera backends
start in Wayland. Camera capture and a satellite fix remain open.

The latest battery check reports 80 percent, Good health, 30.2 C, and
charge inhibit. The protected policy timer is active. The 78 percent
restart threshold and physical temperature limits still need tests.


## Signed front and wide-angle capture

Camera `7.3.0-9` passes [COPR build 11621171](https://copr.fedorainfracloud.org/coprs/build/11621171)
from commit `075d58c`. Host and phone signature checks, RPM installation,
and file verification pass. Packaged front IMX355 and wide-angle IMX386
RAW10 color-bar capture pass before and after normal kernel 19 reboot.
Each passes 96 Bayer sample checks, complete-frame DMA, buffer boundary,
zero MMU and S2MPU faults, and hardware state restoration.

The RPM owns the manual sensor and CSI test settings. The builder selects
the signed RPM. No new sensor starts automatically. GNOME Camera is
installed, but no normal app capture device is ready. Permanent sensor
power control, libcamera, ISP, autofocus, and image quality remain open.
The active CSI idle power domain needs a matched sleep power test.

A separate local IMX363 trial starts the sensor but fails with a receiver
frame-height mismatch and an interrupt flood. Cleanup restores its state.
The trial is not a published clock or capture fix. No shared PLL changes.

Release 10 checks each protection service before CSI setup and after
cleanup. A combined systemctl is-active command succeeds if any listed
service is active. Each required service must pass separately. Five source
regression cases check one inactive service at each position and complete
success. The native sensor helper already checks each service separately.


## Main rear camera capture source

Camera release 11 adds a checked IMX363 24.576 MHz full-mode clock entry
and a bounded manual RAW10 frame test on CSI link 0. The exact source
passes main capture and both existing front and wide-angle tests.
The main test checks a nonempty 4032 by 3024 frame, DMA, buffer boundary,
memory faults, and hardware restoration. Image quality is not checked.
The new clock is limited to this four-lane mode. No shared PLL is changed.
The built-in main test pattern still causes a receiver height mismatch.
It remains disabled for the main frame test. No fault check is bypassed.
See [camera tests](drivers/pixel6a-camera/README.md#main-imx363-manual-frame-capture).


## Signed camera 11 device result

Camera `7.3.0-11` passes [COPR build 11621276](https://copr.fedorainfracloud.org/coprs/build/11621276)
from commit `1333a65`. Host and phone signatures, installation, and RPM file
verification pass. All three packaged capture tests pass before and after
normal signed-kernel 19 reboot. Front and wide-angle tests retain all 96
Bayer color-bar checks. The main sensor delivers a nonempty full-size RAW10
frame. DMA, buffer boundary, memory fault, and hardware restoration checks
pass. No system service fails after protected startup.

The builder requires camera 11 for future userdata images. The RPM owns
the manual sensor, supply, and CSI settings. No new sensor starts at boot.
Camera app capture, permanent power control, continuous capture, ISP,
autofocus, and image quality remain open. The main built-in pattern still
causes a frame-height mismatch. No error check is bypassed.

A further local GNSS comparison sends the 32-byte autobaud sequence in one
35-byte SPI transfer. The kernel 19 transfer correction works. All 45
startup bytes are sent, but one hundred polls still receive no BBD reply.
GPIO, supply, and controller state are restored. The comparison stays
outside the RPM. Firmware startup and satellite positioning remain open.

## Camera preview and GNSS startup checkpoint

Camera 15 adds a bounded continuous capture test. All three sensors pass
20 full-size RAW buffers, three libcamera RGB frames, and three GStreamer
preview buffers. Memory checks and hardware restoration pass. Front and
wide-angle tests use sensor color bars. Main rear uses scene data because
its built-in pattern causes a frame-height mismatch.

`pixel6a-libcamera` 0.7.2-2 supplies private software image processing
and the tested GS101 full sensor modes. PipeWire and WirePlumber both
select the patched libraries. The normal user receives preview frames.
The desktop portal detects the temporary device. Automatic power control,
normal Camera app capture, focus, image tuning, and sleep power remain open.

Signed GNSS 8 and runtime 37 pass the bounded synchronization and chip
version test. The parser preserves state across SSI reads and handles an
ACK before a reply. Public ASIC and ROM values are `0x4776a00c` and
`0x063c3b05`. All hardware settings are restored. No firmware is uploaded.
Linux GNSS, GPS service integration, and a satellite fix remain open.

Signed COPR camera build [11621481](https://copr.fedorainfracloud.org/coprs/build/11621481)
and private libcamera build [11621458](https://copr.fedorainfracloud.org/coprs/build/11621458)
pass installation and file verification. All three installed camera tests
pass. A further normal-user preview and portal test passes. Signed GNSS
build [11621451](https://copr.fedorainfracloud.org/coprs/build/11621451)
and runtime build [11621453](https://copr.fedorainfracloud.org/coprs/build/11621453)
pass repeated startup and version tests. Hardware state is restored.
The builder requires these updates for future userdata images.

Normal reboot passes with signed kernel 19 and these four updates. All
three camera capture tests, normal-user portal discovery, and GNSS startup
and version tests pass again. Desktop, modem, SSH, slot confirmation, and
protection services are active. No system service fails. Test modules and
power settings are restored.

Runtime 38 passes signed build
[11621495](https://copr.fedorainfracloud.org/coprs/build/11621495),
installation, file verification, and the GNSS startup/version test.
It requires `xdg-user-dirs` and initializes standard user directories at
desktop startup. This corrects the missing XDG Pictures path for Camera.
Existing user directory choices are kept.

A controlled front Camera app test saves a photo after WirePlumber is
restarted with the complete sensor graph present. This indicates a graph
discovery timing problem. Normal automatic camera power and discovery
remain open. The test image is removed and is not published.

All three shortened Camera app tests pass JPEG capture and decode.
Each then passes 20 RAW buffers and complete hardware restoration.
The monitor starts after the complete sensor graph is present. It stops
before module removal and restarts after cleanup. This is a controlled
test procedure. Automatic sensor power and graph discovery remain open.
All test images are removed. No always-powered camera service is added.

## Persistent kernel 20 camera checkpoint

Kernel 20 is installed in boot_a and its full readback matches the image.
Normal boot and all three camera test paths pass with camera 17 and
private libcamera 0.7.2-3. See the [camera results](drivers/pixel6a-camera/README.md).
Automatic sensor power and image tuning remain open.

The Wi-Fi 10 source fixes resume when Wi-Fi was off before system sleep.
The previous driver called endpoint resume with the GS101 PCIe link off.
A diagnostic RAM kernel captures the blocked `pci_pm_resume` callback.
The new driver records the offline link at suspend and keeps it off at
resume. All six device, late, and no-IRQ phase tests pass with Wi-Fi on
and off. A thirty-second RTC test with Wi-Fi off also passes. Wi-Fi
reconnects after wake. No failed services or checked kernel errors occur.
COPR test build
[11623401](https://copr.fedorainfracloud.org/coprs/build/11623401) passes.
The signed runtime RPM passes normal kernel 20 boot and Wi-Fi-off RTC
wake in 29.59 seconds. Wi-Fi reconnects, and no services fail. The normal
image check and RPM verification pass. Temporary diagnostics are removed.
Two diagnostic Wi-Fi-on tests reject sleep with an active scan wake lock.
The later matched power tests are recorded below.

### Idle power checks on 31 December 2026

Signed Wi-Fi 10 fixes resume when Wi-Fi is off before suspend-to-idle.
All six phase checks and normal reboot pass. Matched ten-minute USB-free
RTC tests measure 192.0 mA / 0.778 W with Wi-Fi off and 276.0 mA / 1.108 W
with Wi-Fi on. The difference is 84.0 mA / 0.330 W. Each arm has about
598.5 seconds of timekeeping suspension. RTC, service, and checked driver
results pass. These are single gauge samples. Repeat longer matched tests.

About 0.778 W remains with Wi-Fi off. Accepted deep CPU-idle entries are
zero. Retained CPU, clock, and domain state remain the main candidates.
The Wi-Fi link stays in L0, with L1 substates disabled and no I/A resource
in the current device tree. Keep automatic suspend disabled.

Wi-Fi 11 source completes scans before task freeze and blocks new scans
during system sleep. It waits at most two seconds for normal wake-lock
expiry. The local module and callback tests pass. A requested-scan RTC
test passes in 30.03 seconds. COPR build 11623465 passes. The signed
Wi-Fi 11 runtime RPM is installed and verifies. Normal kernel 21 boot
passes with the main-repository signed build.
The source fixes are included in Wi-Fi release 11.

Linux already has GS101 CPU preparation in exynos-pmu.c. Its no-IRQ
suspend callback skips that preparation in freeze. The live device tree
has the required interrupt-controller resource. Read-only gap-boundary
samples have zero hints and all CPU status bits on. A checked RAM image
tests the existing preparation for freeze, behind an option that is off
by default. The exported module ABI is unchanged. This candidate is not
in the persistent COPR kernel during the RAM tests. Both thirty-second
and two-minute RTC tests pass. Each CPU records two accepted sleep
entries. The earlier signed-kernel power pair records zero. The largest
CPU PM gaps now start with C2 hint 1. No checked Wi-Fi trap, UFS/PHY
fault, or kernel fault occurs. USB is connected, so these tests do not
measure battery power.

Kernel release 21 includes the tested state-selection fix without the
RAM-only option or diagnostic logging. It uses the existing GS101 CPU
preparation for suspend-to-idle. Full system sleep keeps its previous
behavior. Sleep, wake, reboot, hotplug, and lock checks use the actual
source callbacks. Main-repository COPR builds pass for kernel 21
([11624047](https://copr.fedorainfracloud.org/coprs/build/11624047)), Wi-Fi 11
([11624046](https://copr.fedorainfracloud.org/coprs/build/11624046)), and runtime 48
([11624041](https://copr.fedorainfracloud.org/coprs/build/11624041)).

All three signed RPMs are installed. The standard builder Make target
produces boot.img with the same kernel as the signed RPM. Kernel 21 has
the same 10975 exported symbol entries as kernel 20. Slot a is flashed
and confirmed. The normal boot passes the installed-image check,
Phosh, Wi-Fi, modem registration, camera setup, audio setup, and
protection. No system service fails. The original runtime kernel guard
is restored. The first normal-boot RTC test passes in 30.038 seconds.
Each CPU records two accepted sleep entries. USB-free power qualification
is still open. Keep automatic suspend disabled.

## Unused GDC power checkpoint

Signed driver build [11624209](https://copr.fedorainfracloud.org/coprs/build/11624209)
provides the complete public GDC power sequence. Six controlled cycles
and both native cameras pass with GDC off. The ten-minute RTC cycle lasts
599.723 seconds, with timekeeping suspended for 597.980 seconds. The
genpd wake path restores GDC once, then turns it off again. All context
checks pass. The original test expected no restore and rejected that
normal transition. No driver fault occurs.

Runtime 49 owns protected startup. It requires kernel 21, Wi-Fi 11, and
the power driver. The driver RPM keeps automatic loading disabled.
Signed startup verification is next. Power saving needs a matched
USB-free test. Keep `SuspendState=freeze` and automatic suspend disabled.

## MCSC power checkpoint

MCSC passes six controlled power cycles on signed kernel 21. Both native
cameras capture while MCSC is off. All 50 saved registers restore. A
30.066-second RTC cycle passes with GDC and MCSC off. The alarm is cleared,
Wi-Fi returns, and no system service fails.

Power 2 shares the checked callbacks between both providers. Runtime 50
verifies both modules before it releases references. A later failure
restores earlier changed domains. Signed power 2 and runtime 50 pass normal startup and a ten-minute RTC
repeat. Both domains restore context and return to off. The alarm is
cleared, Wi-Fi returns, and no service fails.
USB is connected, so these tests do not measure battery power.

## BO power checkpoint

BO passes six controlled cycles and both native camera captures while off.
Its public 17-register context restores. RTC wake passes with GDC, MCSC,
and BO off. Power 3 uses the same checked callbacks. Runtime 51 adds BO to
one protected startup service and attempts all prior restorations after a
later failure.

Signed power 3 and runtime 51 pass normal boot and all three RTC repeats.
The ten-minute cycle lasts 599.519 seconds. Timekeeping is
suspended for 598.155 seconds. All three domains restore context
and return to off. Both native cameras capture after the repeat. The alarm
is cleared, Wi-Fi returns, and no service fails. Signed builds are
[11624426](https://copr.fedorainfracloud.org/coprs/build/11624426) and
[11624434](https://copr.fedorainfracloud.org/coprs/build/11624434).
USB remains connected. USB-free power measurement is still required.


## G3AA and USB-free power checks, 31 December 2026

Signed kernel 21, Wi-Fi 11, power 3, and runtime 51 pass matched
ten-minute USB-free RTC tests. Wi-Fi on measures 227.8 mA / 0.929 W.
Wi-Fi off measures 168.1 mA / 0.684 W. RTC wake, all three domain context
checks, modem registration, Wi-Fi restoration, and protection checks pass.
No checked kernel fault occurs. The remaining power floor is still high.
These are single samples. Longer matched repeats remain required.

G3AA passes six controlled cycles and front/main capture while off.
Thirty-second RTC wake restores all 21 saved registers and returns the
domain to off. Power 4 adds its public context and shared provider.
Runtime 52 checks all four modules before it releases any reference.
Forty-four callback cases and twenty startup cases pass. Signed builds
and normal boot are the next checks.


## Signed G3AA startup, 31 December 2026

Signed power 4 and runtime 52 pass normal boot with kernel 21 and Wi-Fi
11. GDC, MCSC, BO, and G3AA are off through one protected startup service.
The installed kernel and slot checks pass. Phosh, modem registration,
Wi-Fi, cameras, audio, and protection services pass. No system service
fails. The temporary G3AA prototype is gone after reboot.

| Wi-Fi | Requested time | Cycle time | Timekeeping suspended |
| --- | --- | --- | --- |
| On | 30 seconds | 29.616 seconds | 27.979 seconds |
| Off | 120 seconds | 120.083 seconds | 118.781 seconds |

Each RTC test restores all four contexts and returns every domain to off.
The alarm is cleared and Wi-Fi returns. USB is disconnected. These short
functional tests do not give a useful battery-power estimate.

Power 4 and runtime 52 signed builds are
[11631652](https://copr.fedorainfracloud.org/coprs/build/11631652) and
[11631654](https://copr.fedorainfracloud.org/coprs/build/11631654).
Both RPM signatures pass on the device. COPR source commit is `92eca43`.
No userdata or vendor image is flashed during these tests.


## TNR power checks, 31 December 2026

TNR passes six controlled cycles and front/main capture while off.
RTC wake restores all 53 saved registers and returns it to off. Power 5
preserves both public conditional QCH writes and reads their exact
condition through the existing OTP regmap. Other product words skip the
writes. No OTP write or new register mapping is added. Runtime 53 checks
all five modules before power changes. Fifty-five callback cases, the
actual condition/error cases, and twenty-two startup cases pass. Signed
startup is the next check.

## Signed TNR startup, 31 December 2026

Signed power 5 and runtime 53 pass normal boot with kernel 21 and Wi-Fi
11. GDC, MCSC, BO, G3AA, and TNR are off through one protected startup
service. The installed kernel and slot checks pass. Phosh, modem
registration, Wi-Fi, cameras, audio, and protection services pass. No
system service fails. Both RPM signatures pass on the device.

TNR uses all 53 public saved registers. It retains both conditional QCH
writes and reads their condition through the existing OTP regmap. The
current phone correctly takes the non-matching branch. No OTP write or
second register mapping is added. Missing devices, regmaps, read failures,
and failed write checks reject the request. The shared callback restores
power and the full saved context after a failed pre-off step.

Five providers pass 55 callback and error-path cases. Separate tests use
the actual TNR condition functions and cover partial-write restoration.
Runtime passes 22 startup and restoration cases. TNR passes six controlled
device cycles and front/main capture while off. Its local thirty-second
RTC test restores all context and returns TNR to off.

The signed thirty-second RTC cycle lasts 29.991 seconds. Timekeeping is
suspended for 28.264 seconds. Every domain restores context and returns
to off. The alarm is cleared and Wi-Fi returns. USB stays disconnected.
The signed five-domain checkpoint passes two ten-minute USB-free tests.

| Wi-Fi | Average current | Average power | Cycle time | Timekeeping suspended |
| --- | --- | --- | --- | --- |
| On | 216.0 mA | 0.864 W | 600.006 seconds | 598.502 seconds |
| Off | 155.9 mA | 0.624 W | 600.227 seconds | 598.894 seconds |

Both logind sleep notices and same-boot RTC wake pass. Every domain
restores its complete context and returns to off. The alarm clears and
Wi-Fi returns. No checked kernel, Wi-Fi, UFS, or PHY fault occurs.
Timer IRQ rates are 1.58 and 1.97 per second. Every CPU
records accepted sleep entries. Protection stays active. The modem stays
registered. No cellular data, SMS, or call test is run.
Both native cameras then capture three buffers. Sensor supplies return
to idle. All five domains stay off. No photo file is saved.

The Wi-Fi radio and PCIe-link difference is
60.1 mA / 0.240 W. The remaining
0.624 W floor is still high. These are single gauge samples.
A one-milliampere-hour counter step changes a ten-minute estimate by
about 6 mA. Temperature and charge differ from the earlier three-domain
pair. Do not assign the version difference to one driver. Repeat matched
thirty-minute tests before the final power budget.

Power 5 and runtime 53 signed builds are
[11632192](https://copr.fedorainfracloud.org/coprs/build/11632192) and
[11632193](https://copr.fedorainfracloud.org/coprs/build/11632193).
COPR source commit is `e68b855`. New userdata images require runtime 53.
No userdata or vendor image is flashed during these tests.


## WLAN-only L1 test, 31 December 2026

Signed Wi-Fi 12 build
[11633167](https://copr.fedorainfracloud.org/coprs/build/11633167) passes.
Signature, installation, loaded module note, and RAM startup checks pass.
The WLAN-only selector keeps modem L1 disabled at every normal link start.
All 21 exported PCIe symbol CRCs match Wi-Fi 11.

The private kernel 21 I/A change alters only four WLAN DT properties.
All 9423 core symbol CRCs match. L1-off and L1-on thirty-second RTC tests
pass with Wi-Fi on and off. The enabled WLAN reports L1.1 before sleep
and L1.2 after wake. The modem stays registered with zero L1 sequence
counts. All five unused domains restore context and return to off. Both
native cameras capture three buffers afterward. No checked hardware
fault occurs. No boot, userdata, or vendor partition is flashed.

USB stays connected in these functional tests. Measured power saving is
pending. Kernel 22 source packages the tested DT change. The L1 switch
stays off by default. Signed kernel 22 normal boot remains pending. The
private ACPM counter diagnostic is not in the package.

## WLAN L1 power pair, 31 December 2026

The exact WLAN I/A RAM image and signed Wi-Fi 12 pass two USB-free
ten-minute RTC tests. Wi-Fi stays connected in both tests. Only WLAN L1
changes. Power 5 and runtime 53 keep all five unused domains off.

| WLAN L1 | Average current | Average power | Cycle time | Timekeeping suspended |
| --- | --- | --- | --- | --- |
| On | 119.9 mA | 0.486 W | 600.347 seconds | 598.770 seconds |
| Off | 192.1 mA | 0.772 W | 599.555 seconds | 598.045 seconds |

The measured WLAN L1 saving is 72.2 mA / 0.286 W. Timer IRQ rates are
2.41 and 2.20 per second. Both RTC wakes, empty alarms, Wi-Fi returns,
and all five restored domain contexts pass. No checked kernel, Wi-Fi,
UFS, or PHY fault occurs. The modem stays registered with L1 disabled
and zero L1 sequence counts. No cellular traffic test is run.

These are single gauge samples. A 1 mAh step changes each ten-minute
estimate by about 6 mA. Temperature changes from 27.6 to 25.2 C in the
on arm and 25.5 to 24.7 C in the off arm. Repeat matched thirty-minute
tests before the final standby power claim. The remaining 0.486 W is
still high. Firmware CPU, cluster, MIF, and SoC residency checks are next.

Runtime 54 selects WLAN-only L1 before Wi-Fi firmware startup. It checks
I/A resources, all clock names and IDs, the HSI2 provider, the running
kernel, and one pcie_aspm=off boot option. Missing prerequisites keep L1
off. The modem policy stays off. Kernel 22 and Wi-Fi 12 are required.
Five startup tests and all existing runtime tests pass. Signed runtime
54 build [11633313](https://copr.fedorainfracloud.org/coprs/build/11633313)
passes. Host and device signatures pass. Kernel 22 and runtime 54 are
installed. The packaged helper, exact RAM image check, five domain
contexts, protection services, and modem policy pass. Signed kernel 22
now passes normal boot with automatic WLAN-only L1. The driver reports
L1.2. Modem L1 remains off, with zero sequence counts. Kernel and slot
checks pass. The original packaged kernel guard is restored. No system
service fails. No userdata or vendor image is flashed.

The signed thirty-second RTC test lasts 29.903 seconds. Timekeeping is
suspended for 28.261 seconds. The alarm clears, Wi-Fi returns, and all
five domain contexts restore and return to off. WLAN L1 stays enabled.
Modem L1 stays off. Protection and service checks pass. USB stays connected
for this functional test. It does not measure battery power.


## Firmware residency check, 31 December 2026

A separate private read-only ACPM RAM diagnostic confirms the public
firmware counter format. The two-minute RTC test lasts 120.221 seconds.
Timekeeping is suspended for 118.481 seconds. The alarm clears and Wi-Fi
returns. All five unused domains restore context and return to off.
USB stays connected. This is not a battery-power measurement.

Each core records about 119 seconds of completed power-down time at
49,152,000 firmware ticks per second. Cluster counters do not advance.
All SoC, MIF, and SLC sleep records remain zero. An AoC MIF assertion has
no recorded release at either boundary. The active AoC firmware node
sets force-vnom to zero. The separate VoLTE MIF-release parameter still
needs source review. No AoC reload or memory-vote write is used.

Cluster preparation and AoC memory requests are the next checks. These
records do not assign a watt value to either. The diagnostic reuses the
existing SRAM owner and adds no register write, mailbox command, or IPC
payload read. It is not packaged. It is absent after signed normal boot.


## Current suspend power target

The target is 20 to 50 mA with normal Wi-Fi and modem function. A complete
thirty-minute USB-free CPD RAM RTC test measures 119.99 mA / 488.28 mW.
Clusters 1 and 2 record almost the full interval in power-down. The ARM
timer rate is 0.738 IRQ/s. RTC wake, five-domain restoration, cameras,
and protection checks pass. SoC, MIF, and SLC sleep counters remain zero.
The AoC MIF request has no recorded release. This is not a matched CPD
A/B pair. It does not meet the target or assign power use to one block.

Signed kernel 24 RAM tests confirm RTC wake and modem authorization after
resume. The modem 18 and AoC 4 loaded notes match their signed RPMs.
Both cameras, CPU hotplug, and protection checks pass. USB is connected
for these functional tests. The normal boot flash check is pending.
Keep SuspendState=freeze. Complete SICD and memory-request ownership
before another low-power claim.


## Signed kernel 25 checkpoint

COPR kernel 25 build 11634284, power 6 build 11634432, and runtime 55
build 11634433 succeed. Host and device RPM signature checks pass.
The tested normal kernel 25 image is flashed to boot_a. All six loaded
power module build notes match the installed RPM. GDC, MCSC, BO, G3AA,
TNR, and TPU are off. WLAN-only L1, modem registration, both native
cameras, and protection services pass. The standard kernel check is
restored. Diagnostic flags are off. No systemd unit fails.

The normal RTC cycle lasts 30.474 seconds, with 28.842 seconds of
timekeeping suspension. The alarm clears. Wi-Fi returns. Each domain
restores context and returns to off. Both cameras capture three buffers
after wake. USB is connected. This does not measure battery power.
The complete normal-boot USB-free RTC test lasts 1800.016 seconds.
Timekeeping is suspended for 1798.473 seconds. It measures 144.00 mA /
583.31 mW. Temperature changes from 27.9 to 25.9 C. The same-boot RTC
wake, alarm cleanup, six-domain context restoration, Wi-Fi, modem
registration, protection services, and front/main capture pass. The
checked kernel journal has no crash, Wi-Fi trap, or storage failure.
No systemd unit fails. The ARM timer rate is 0.626 interrupts per second.

The earlier CPD RAM result is 119.99 mA / 488.28 mW. These records are
not a controlled comparison. Do not infer a kernel regression or TPU
saving from the difference. The target remains 20 to 50 mA. Physical
display confirmation, SICD, MIF sleep, and GPU domain control remain open.
GPU software runtime suspend does not prove either GS101 domain is off.
The firmware cancellation page is in a reserved range. Its ABI needs
validation through a native owner. The complete stock initialization
table has 131 descriptors; the earlier count of 93 missed multiline
entries. No table write or incomplete SICD hint is applied.
See the [full power result](https://github.com/BOPOHA/pixel6a-builder/blob/main/docs/idle-power-investigation.md#signed-kernel-25-thirty-minute-power-test).

## Desktop recovery, 1 January 2027

Runtime 56 limits retries when the desktop audio session is absent.
Camera and power setup remain active when greetd stops. The tested
desktop restart keeps GPU and protection services active. Short Power
presses remain under Phosh and the display wake service. The logind
setting takes effect at the next boot.

Phoc 0.57.0-3 fixes output shield cleanup. The original source fails
the active-output-removal test. The corrected source passes. The local
phone build passes RTC wake and front/main capture. The separate kernel
subdevice removal race remains open. No suspend power saving is assigned
to this compositor correction.

## GPU parent qualification, 1 January 2027

The two-domain RAM provider restores the parent G3D and embedded G3D
state. The first strict check rejected PLL STABLE bit 29 as configuration.
The corrected check preserves stock writes, waits for stability, and
retains the failed-transition stop rule. A controlled cycle, RTC wake,
GPU shaders, and both cameras pass. Three shader jobs pass without an
extra runtime reference. Both domains return to off after each job.

The first new GPU-on power arm measures 108.05 mA / 439.19 mW over
599.719 seconds. The next arm stops at its GPU state precondition because
the first RTC wake turns the display on. The helper now turns it off for
each arm and rejects stale result files. A second GPU-on arm measures 108.04 mA / 435.26 mW. The off arm
stops after 3.337 seconds because Wi-Fi holds a wake lock. GPU restore
passes. A third pair adds thirty seconds of settling before each arm.
Its result is pending.
Do not assign a GPU saving from this incomplete pair. The target remains
20 to 50 mA.

The existing runtime-modules RPM owns the new provider. The matching
runtime requires that version and reads its one GPU overlay file.
Automatic power-off stays disabled until normal packaged startup passes.
See [GPU power domains](drivers/pixel6a-runtime-modules/README.md#gpu-power-domains).

## GPU failure-path review, 1 January 2027

Module release 4 stops after a failed secure save. It performs no
unmatched secure restore or register writes. A blocked child or parent
rejects repeated transitions and keeps the first error. GPU release 2
checks the native PM domain start result before register access. This
protects the consumer when synchronous genpd resume reports logical
power-on after physical restore fails.

The host tests pass 1312 parent cases, 162 child cases, and 13 consumer
checks. ARM builds pass against the stable kernel interface. Automatic
GPU power-off stays disabled. Test signed package startup on two fresh
RAM boots before automatic use. Then run thirty-minute power pairs in
both orders and a one-hour test with normal radio service. Next inspect
SICD admission and MIF/SLC residency. No component power budget is proved.

## Passed GPU power pair, 1 January 2027

A ten-minute pair on one RAM boot without USB passes both RTC wakes.
GPU-on averages 108.04 mA / 434.40 mW. GPU-off averages 95.93 mA /
384.93 mW. The paired difference is 12.11 mA / 49.47 mW. Front and main
camera capture, GPU restore, six unused domains, and protections pass.
No kernel fault or failed unit is found. The alarm is clear.

This difference is preliminary. Two fuel-gauge steps separate the arms.
The snapshots do not prove continuous GPU-off residency. Repeat
thirty-minute pairs in both orders. The upper target remains 50 mA.
The result does not replace the normal-boot thirty-minute baseline.

Builds 11647860 and 11647862 pass. Module release 4 and GPU release 2
have verified signatures and kernel exports. Their combined upgrade
with runtime 57 passes. Fresh signed-package RAM startup remains to be
tested. Automatic power-off stays disabled.

## Signed GPU startup, 1 January 2027

Two fresh RAM boots use signed kernel 25, module release 4, GPU release 2,
and runtime 57. Startup, three native shader jobs per boot, thirty-second
RTC wake, repeated 120-second RTC wake, and both camera checks pass.
The second immediate 120-second request is refused before sleep. Its
failed record is retained. A quiet repeat passes. The first physical
desktop check passes; the second remains pending. These USB tests do not
measure power or prove image persistence.

Build 11647935 supplies signed module release 5 with optional transition
records. Signature, module exports, and combined transaction checks pass.
The package is installed. A fresh RAM boot remains required. Automatic
GPU power-off stays disabled. Longer power pairs and complete SICD
admission remain open. The target is 20–50 mA.
