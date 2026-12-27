# Fedora kernel and drivers for Pixel 6a

Build Fedora 45 aarch64 RPMs for Google Pixel 6a, Bluejay, GS101.
Public COPR SCM builds create the source RPM and signed binary RPMs.
Do not build an SRPM on the development host.
The image builder installs signed RPMs. It needs no local firmware.

## Stable packages

The kernel and external drivers use version `7.3.0`.
Their RPM release starts at `1` and increases for each package update.
The kernel ABI is `7.3.0-pixel6a.fc45.aarch64`.
Boot support uses `1.0-2.fc45`. Runtime uses `1.0-20.fc45`.
Runtime modules use `1.0-2.fc45`.
Mesa, GTK, and GStreamer keep their upstream versions.
Package names identify the device and function. They have no kernel
generation suffix. Compatibility metadata replaces the old RPM names.

The source and hardware settings of the stable kernel remain the same.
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
select boot support, driver modules, the audio stack, the H.264 decoder,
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
All seven dconf defaults kept their previous values. Image builds and
phone tests for this configuration move remain open.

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

## Driver readiness

Status date: 27 December 2026. The original 24 packages built in COPR
for Fedora 45 aarch64. Three new modem userspace packages are in testing.
This table covers every package under `drivers/`.
Development RPMs are included in their parent package rows.

The current images pass Fedora startup, USB SSH, slot confirmation,
Phosh startup, private GDK selection, GPU shader checks, battery reads,
charge protection, Wi-Fi scan, Bluetooth startup, protected audio setup,
and private decoder selection. Physical playback and input results
below come from earlier phone tests.

- **Device tested**: the listed functions passed phone tests. The row states the limits.
- **Partial**: some functions passed. Other functions or tests remain open.
- **Blocked**: a preparation test found a missing kernel or hardware interface.

| Package | Provides | Readiness and remaining work |
| --- | --- | --- |
| [kernel-pixel6a](drivers/kernel-pixel6a/README.md) | Linux kernel, Bluejay Device Tree, storage, USB, touch, thermal interfaces, and module build files. | Partial. Boot, touch, USB, and bounded CPU control passed. Full CPU limits, real thermal shutdown, and suspend remain open. |
| [pixel6a-boot-support](drivers/pixel6a-boot-support/README.md) | Dracut module for USB networking, initramfs SSH, and userdata root checks. | Device tested. USB SSH and userdata root checks passed. |
| [pixel6a-runtime](drivers/pixel6a-runtime/README.md) | Protected hardware startup, firmware extraction, charge policy, desktop helpers, and boot slot confirmation. | Partial. Firmware extraction, startup, and boot confirmation passed. Physical charge threshold tests remain open. |
| [pixel6a-runtime-modules](drivers/pixel6a-runtime-modules/README.md) | Seven thermal, GSA, speaker, Bluetooth, display, and GPU helper modules. Includes a GPU shader check. | Device tested. Hardware node startup and GPU shader checks passed. |
| [pixel6a-trusty](drivers/pixel6a-trusty/README.md) | Trusty core, IRQ, Virtio, IPC, and module build files. | Device tested. Trusty startup, Virtio, and IPC passed. |
| [pixel6a-gsa](drivers/pixel6a-gsa/README.md) | GSA authentication, mailbox control, Trusty HWMGR access, and module build files. | Device tested. Authenticated AOC loading passed. Modem boot needs separate integration. |
| [pixel6a-aoc](drivers/pixel6a-aoc/README.md) | AOC firmware transport, service drivers, and the Bluejay ALSA card. | Partial. All 69 AOC services and speaker playback passed. On 27 December 2026, the user confirmed Bluetooth headset audio and browser microphone input through YouTube voice search. Headset microphone input remains untested. Native call endpoints pass speech in both directions. Speaker and earpiece call volume passed at 100 percent. |
| [pixel6a-amplifiers](drivers/pixel6a-amplifiers/README.md) | CS35L41 speaker drivers, protection DSP controls, and the Bluejay speaker node. | Device tested. Speaker playback, both factory calibration checks, and stock gain passed. Native call playback and capture endpoints pass speech in both directions. |
| [pixel6a-battery](drivers/pixel6a-battery/README.md) | MAX77759 M5 gauge model setup and EEPROM learned state restore. | Partial. Battery percentage and protected gauge startup passed. Unplugged use and charge thresholds need tests. |
| [pixel6a-wifi-vendor](drivers/pixel6a-wifi-vendor/README.md) | BCM4389 Wi-Fi protocol driver and GS101 PCIe transport. | Partial. Scan, connection, routing, and transfers passed. The current freeze test exposed a firmware crash after resume and a wake lock that blocked the second suspend. Suspend and resume need fixes and repeat tests. |
| [pixel6a-bluetooth-input](drivers/pixel6a-bluetooth-input/README.md) | UHID support for Bluetooth mice and keyboards. Controller startup uses the kernel and runtime packages. | Partial. Bluetooth mouse input passed. Keyboard input needs tests. |
| [pixel6a-nfc](drivers/pixel6a-nfc/README.md) | ST21NFC direct NCI transport, mode setup, and idle handling. | Partial. Controller registration, initialization, and native NCI polling passed. On 27 December 2026, target detection passed. A later repeat scan timed out with neard active. After recovery, six standalone scans passed. Two read-only ISO-DEP tests each read a 40-byte card directory response with status `9000`. The earlier stalled state needs a confirmed cause. NDEF reading, payments, and card emulation remain untested. PC/SC is not the driver interface. |
| [pixel6a-display-native](drivers/pixel6a-display-native/README.md) | GS101 DRM, native DSI, Bluejay panel, and SysMMU drivers. | Partial. Screen output, brightness, and screen wake passed. Cold boot and full suspend need more tests. |
| [pixel6a-gpu](drivers/pixel6a-gpu/README.md) | Mali-G78 Panfrost driver and a helper for GPU temperature and clock readings. | Partial. Shader checks passed at fixed 151 MHz. Dynamic clocks and suspend remain open. |
| [pixel6a-mesa-g78](drivers/pixel6a-mesa-g78/pixel6a-mesa-g78.spec) | Private Mesa OpenGL, EGL, and GLES libraries for Mali-G78. | Device tested. Wayland EGL and GPU rendering passed. Vulkan is disabled. Full application coverage remains open. |
| [pixel6a-phosh-gdk](drivers/pixel6a-phosh-gdk/README.md) | GDK Wayland buffer scale fix and the freeze suspend setting. | Partial. Desktop startup passed. One manual freeze cycle completed. Wi-Fi blocked the second attempt. Full suspend and resume are not qualified. |
| [pixel6a-mfc](drivers/pixel6a-mfc/README.md) | GS101 V4L2 H.264 hardware decoder, DMA helpers, power domain, and startup service. | Partial. Generated 1080p H.264 decoding and seeks passed. Test Video Player with longer clips. |
| [pixel6a-gstreamer-v4l2](drivers/pixel6a-gstreamer-v4l2/README.md) | Private GStreamer V4L2 plugin with a capture buffer deadlock fix during seek. | Device tested. H.264 seeks passed. The plugin supports GStreamer 1.28.10. |
| [pixel6a-camera-gpio](drivers/pixel6a-camera-gpio/README.md) | S2MPG11 GPIO registration for six camera control lines. | Partial. Registration passed with all outputs off. Camera supply control needs device tests. |
| [pixel6a-camera](drivers/pixel6a-camera/README.md) | Read-only camera clock parent audit and the stock PMIC GPIO sequence. | Partial. Release 3 clock audit and PMIC restoration pass on kernel release 5. All four CIS outputs report 24.576 MHz. Current parent rates cannot give exact stock 24 MHz and 26 MHz with the checked divider. Sensor clocks, supplies, identification, CSI, ISP, and capture remain open. |
| [pixel6a-rtc](drivers/pixel6a-rtc/README.md) | Manual S2MPG10 snapshots, stock read latch, and a read-only RTC class interface. | Read-only class tests passed twice on kernel release 5 with RTC release 2. Runtime release 5 starts the interface after normal reboot. Sysfs and ioctls agree. Phone health checks pass. Time setting, alarms, backup power, and boot time policy remain open. |
| [pixel6a-vibration](drivers/pixel6a-vibration/README.md) | Manual CS40L26A identification, native force feedback, and retained firmware extraction. | Manual tests passed with release 8. The user felt the 100 ms pulse. Firmware 7.2.81, force feedback, IRQ cleanup, GPIO restoration, and phone protection checks passed. Runtime release 18 adds guarded startup, input permissions, and a bounded device theme. The user confirmed ringtone and vibration on a real incoming call. Automatic startup and incoming feedback invocation passed after normal reboot with runtime 19 and vibration 9. Full output gain and vibration suspend remain open. |
| [pixel6a-gnss](drivers/pixel6a-gnss/README.md) | Manual SPI5 node, GPIO checks, supply control, timed MCU handshake, and one SSI receive test. | Release 5 passes GPIO checks and MCU wake on kernel release 4. SSI returns status zero and an empty header. GPIO and supply restoration and phone health pass. Missing GNSS power control blocked the earlier wake test. Firmware startup, payload receive, GNSS class, gpsd, and satellite fix remain open. Runtime release 4 runs a bounded startup check. |
| [pixel6a-modem](drivers/pixel6a-modem/README.md) | SPI9, PCIe, CP memory, S5123 firmware boot, SIT communication, and packet queues. | Partial. Kernel 8 passes CP boot. SIM identity and operator reads, carrier selection, home LTE registration, and SMS sending and reception pass. Release 10 passes modem-bound LTE DNS and HTTPS with native packet queues. The user confirmed call speech in both directions on 27 December 2026. Speaker and earpiece call volume passed at 100 percent. IMS, 2G packet service, and long-term stability remain open. |
| [libsamsung-sit](drivers/libsamsung-sit/README.md) | Public SIT and AIMS codecs with a C interface. | Release 3 passes COPR codec and C interface tests. S5123 SIM padding and flat file metadata fixes pass live identity reads. |
| [pixel6a-modem-tools](drivers/pixel6a-modem-tools/README.md) | Private SIT ModemManager and mm-sit-tool. | All 21 COPR tests pass. Modem detection, enable, carrier selection, home LTE registration, and SMS sending and reception pass. Runtime release 11 selects it through the standard service. LTE DNS and HTTPS pass. The user confirmed call speech in both directions on 27 December 2026. Call volume and IMS qualification remain open. |
| [pixel6a-modem-daemon](drivers/pixel6a-modem-daemon/README.md) | Public RFS, GEMS, radio extension, and GIPC channel handlers. | COPR tests and live port startup pass. File services stay active during CP boot and network registration. Runtime starts it before the separate S5123 boot client. Data-load tests remain open. |

## Manual driver preparation

Five packages supply manual preparation stages: camera, RTC, vibration,
GNSS, and modem. Signed COPR RPMs are available for all five. Runtime
release 5 requires GNSS for its bounded startup check and RTC for its
read-only class interface. The other three packages remain manual. All five stages were tested separately with
180-second recovery timers. The test
modules were then unloaded. Add automatic startup only after the required
hardware functions pass.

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
The current DTB also has no modem PCIe controller node. A missing endpoint
is a dependency result, not a modem function pass.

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
See the [test report](https://github.com/BOPOHA/pixel6a-builder/blob/main/docs/driver-support.md#suspend-tests).

None of the five preparation drivers needs only human validation.
Each still has a code or kernel gap. On 27 December 2026, the user
confirmed Bluetooth headset audio and
browser microphone input through YouTube voice search. This does not
identify which microphone the browser selected. Headset microphone input
remains untested. The user also confirmed NFC target detection with
`nfctool`. One physical scan found a tag. Repeat after tag removal.
Two later read-only tests read raw card directory data. NDEF reading and
other NFC functions remain untested.

## Current build records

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

Push the source commit before a COPR build. Sync the package entries
with the current `drivers/` layout:

```sh
make copr-sync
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
The default project is `vorona/pixel6a-copr`. The default ref is `main`.
Set `copr_project`, `copr_ref`, or `copr_chroot` for another target.
Use a commit ID in `copr_ref` for a fixed source revision.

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

## Persistent read-only RTC startup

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
The image has no carrier-specific profile. Calls, IMS, 2G packet service,
and long-term stability remain open.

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
