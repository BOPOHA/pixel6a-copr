# Pixel 6a hardware runtime

This RPM supplies protected hardware startup for Fedora 45.
It uses the existing driver RPMs for exact stable kernel.
It contains no copied kernel modules or device firmware.

## Package contents

Release `1.0-20` owns the hardware defaults used by the image. The builder
selects image settings and applies the RPM service presets.

| Settings | Installed path |
| --- | --- |
| Display size and scale | `/etc/phoc/phoc.ini`. |
| Phosh Suspend button | `/etc/dconf/db/local.d/50-pixel6a-hardware`. |
| Desktop account name and UID | `/etc/pixel6a/session.conf`. |
| Speaker and microphone profiles | `/usr/share/alsa/ucm2/Pixel6a-AOC/` and its card alias. |
| WirePlumber audio rules | `/usr/share/wireplumber/wireplumber.conf.d/40-pixel6a-alsa.conf`. |
| Initial volume, mute, and speaker controls | `/usr/share/pixel6a/audio-defaults.json`. |
| Wi-Fi interface names | `/usr/lib/systemd/network/10-pixel6a-wifi-*.link`. |
| Display handoff options | `/usr/lib/modprobe.d/pixel6a-display.conf`. |
| Early display and touch loading | `/usr/lib/modules-load.d/pixel6a-*.conf`. |
| Hardware startup before greetd | `/usr/lib/systemd/system/greetd.service.d/50-pixel6a-runtime.conf`. |
| ALSA restore masks | `/etc/systemd/system/alsa-*.service` and `/etc/udev/rules.d/90-alsa-restore.rules`. |

Release `1.0-20` moves the display settings and the manual Suspend button
setting from the builder into this RPM. Display values are unchanged.
Both configuration files preserve user changes during RPM upgrades.
RPM installation and removal update the dconf databases. Fedora owns
`/etc/dconf/profile/user`; this RPM does not replace it. The builder keeps
automatic login, screen lock, idle suspend, and application preferences.

The display handoff and touch modules retain their early loading order.
The firmware service still runs before static module loading and udev
coldplug. Audio startup checks the packaged masks and stops any old ALSA
restore services. Speaker calibration and protection checks remain active.

WirePlumber uses one configuration file. First-use speaker and ringtone
output start unmuted after the protection checks. Saved user settings
override the packaged defaults. Partial saved state
uses the defaults for other nodes. Missing or invalid defaults stop audio
restoration. The RPM checks this behavior without hardware access.

The speaker control values are in `audio-defaults.json`. The RPM generates
the UCM profile from `HiFi.conf.in` with `audio_config.py`. Audio restoration
reads the same values. Playback volume stays at 1000, amplifier gain at 17,
and digital volume at 817. Calibration and protection checks remain active.

## Call audio

Release `1.0-16` adds the `Voice Call` UCM profile. It requires amplifier
release 2 and AOC release 3. The amplifier RPM adds native AOC EP5 playback
and EP4 capture.
Calls selects this profile through callaudiod. The profile supplies
separate Earpiece and Speaker routes. Both retain protection firmware
and factory calibration. The earpiece uses amplifier gain 6.

The profile starts `pixel6a-call-audio.service` in the desktop account.
The service prepares native PCM 4 and PCM 5. PCM 4 starts the modem audio
flow. No audio is recorded or copied through the service. The first call starts unmuted at 35 percent volume. Release 19 saves
the selected volume in the desktop account and restores it on later calls.
It preserves the saved media mute state. It waits for the call
audio nodes before it prepares the PCM handles. It maps desktop volume and mute to the modem controls. The UCM profile stops
it when the call ends. The service is not enabled at desktop startup.

The service reads the Calls speaker state from the desktop bus. It changes
the protected amplifier gain and output enables. It keeps the desktop
profile and native PCM handles active during this change. Speaker gain
comes from the common audio defaults. The UCM generator and service use
the same earpiece gain constant.

The media PCM nodes remain available for desktop controls. The modem
carries call audio through the AOC direct path. Media playback keeps the
HiFi profile. The media state service preserves its saved settings during
a call. It restores these settings after HiFi returns. AOC release 3 implements the
call receive-volume control through the native telephony receive gain. The user confirmed speech in both directions on 27 December 2026.
Speaker selection, mute, and call-end restoration passed the control tests.
The user confirmed speech in both directions. The native output stayed at
35 percent during the initial volume test. At 100 percent, the user confirmed
sufficient speaker and earpiece volume and working slider control. Release 19 keeps the
selected volume across service restarts and calls. It stores only one volume
value. It stores no call history or audio.

## Modem startup

Release `1.0-11` starts the tested S5123 modem on kernel release 8.
It requires modem release 10, the public file daemon, the SIT ModemManager,
and SIT library release 3. The service order is:

1. `pixel6a-modem-setup.service` checks the running kernel and protection
   services. It reads stock boot inputs and prepares the kernel ports.
2. `pixel6a-cp-files.service` opens RFS, GEMS, radio extension, and GIPC ports.
3. `pixel6a-cp-boot.service` downloads the seven firmware stages. It reports
   readiness only after the CP is online and the SIT port is closed.
4. The standard `ModemManager.service` starts the private SIT executable.
   NetworkManager uses its standard D-Bus interface.

Carrier files are cached under `/var/lib/pixel6a/modem/stock`.
A modem image hash identifies the cache. Private NV changes stay under
`/var/lib/pixel6a/modem/state`. RFS serves this saved state. Firmware boot
uses the full checked stock input. Stock partitions remain read-only.
Fresh boot inputs stay under `/run/pixel6a-modem`. Private directories use
mode `0700`. Private files use mode `0600`. No private data enters the RPM.

SIM identity and operator reads, carrier selection, home LTE registration,
modem-bound DNS and HTTPS, and SMS sending and reception pass on the phone.
Native call speech, volume, ringtone, and vibration pass. IMS/VoLTE,
2G packet service, and long-term operation remain open. The package creates
no mobile data profile. Configure the carrier settings for your SIM.
The tested phone profile uses manual connection and metered data.
Restart the phone to remove the modem overlays. Do not unload attached drivers
or restart the CP boot service during use.

## Modem sleep mode

Release `1.0-27` selects `--test-quick-suspend-resume` for the private
SIT ModemManager. This option already exists in the packaged source.
The full mode removes the modem object before sleep and scans again
after wake. Quick mode keeps the object and control port open.

Before sleep, quick mode calls the SIT notification filter and screen-off
commands. The filter keeps registration-failure reports. Calls, SMS, SIM
changes, and network time remain outside that filter. After wake, the
existing synchronization restores notifications and registration state.
The service does not select the modem low-power option or stop the CP.
This change needs a phone sleep and wake test. It does not yet prove that
modem IRQ `190` stops waking the phone early.

Signed COPR build
[11604678](https://copr.fedorainfracloud.org/coprs/build/11604678) passed
all 58 runtime tests. The RPM signature passed on the host. Installation,
sleep, physical wake, and modem recovery tests remain required.

## Dependencies

| Dependency | Function |
| --- | --- |
| `pixel6a-boot-support >= 1.0-2` | USB networking, root checks, UFS driver selection, and firmware loading rules. |
| `pixel6a-runtime-modules >= 1.0-1` and driver RPMs | Hardware modules for the exact kernel ABI. |
| `pixel6a-mfc >= 7.3.0-2` | H.264 decoder and startup service. The runtime preset enables it. |
| `pixel6a-phosh-gdk >= 3.24.52-5` | The tested Phosh GDK path. |
| ALSA UCM, PipeWire, and WirePlumber | Speaker and microphone profiles and audio nodes. |
| greetd, Phosh, NetworkManager, and OpenSSH | The desktop and services required by hardware startup. |

The runtime reads `/etc/pixel6a/session.conf`. Its default is user `pixel6a`,
UID 1000. The UID must be from 1000 to 65535. `session.py` supplies the same
account and bus paths to the helpers. It checks the account UID before
running user commands. Display wake changes to this account before its
Python helper starts. Audio restoration and media keys keep root access
for protected hardware and saved state.

The builder reads this file before creating the user. It also creates
`/.pixel6a-fedora-root` and selects automatic login, desktop preferences,
the filesystem, and SELinux first-boot settings. An image can replace the
default configuration before user creation. On an installed image, the
account, home directory, and greetd settings must match the configuration.

Boot support owns one firmware module list. Its build generates both the
root modprobe blacklist and the initramfs exclusions. The runtime requires
that package version before it can start firmware-dependent drivers.

Publish boot support `1.0-2`, runtime `1.0-3`, Phosh GDK `3.24.52-5`, and
GStreamer `1.28.10-3` in COPR before building new images.
Local package checks passed. All four releases then built in COPR.
On 26 December 2026, the new images passed phone startup, RPM integrity,
shared account setup, private library selection, and speaker control
checks. A normal reboot passed. The kernel ABI and
external driver sources are unchanged.

For an RPM upgrade of an old builder image, check the old `/etc/` hardware
overrides first. Remove unchanged builder copies so the RPM defaults can
take effect. Preserve user changes and the packaged ALSA masks.

## Earlier device results

The startup source comes from `pixel6a-private/device/runtime/`.
The charge policy comes from `pixel6a-image/device/ram/charge-policy.sh`.
The original MIT license is retained. Release 1-2 adds CPU protection, audio, Bluetooth, native display, GPU,
NFC, camera GPIO, media keys, and display wake. The installed paths use
`/usr/libexec/pixel6a/`. The Wi-Fi helper has no saved network identifier.
The runtime module package requires release 1-2 for eight-byte Device Tree
alignment. All firmware stays local. Audio reads factory calibration from
the device persist partition with `ro,noload`. AOC loads once per boot.
Native display and GPU startup retain live Device Tree checks and fixed
GPU rates. The desktop selects GLES2 only after the GPU shader check passes.
Normal startup uses bounded systemd services. Hardware tests must use a
separate 180-second recovery timer.

Battery startup checks the stock model and learned-state CRC. It checks
voltage, temperature, charge inhibit, and EEPROM readback. It writes only
the volatile gauge through the guarded driver. The timer inhibits charge
at 80 percent and resumes at 78 percent when valid data permit charging.
Missing or invalid battery data keep charging inhibited.

Release 1-6 adds `pixel6a-firmware.service`. Signed COPR build 11593641 passed.
It runs after the root remount. It runs before static module loading and
`systemd-udev-trigger.service`.
It does not wait for device units or `local-fs.target`. The checked reader
uses `PARTLABEL=super` and the supplied Android boot slot. Release 1-7
handles a Fedora kernel without Android bootconfig. If no slot is supplied,
it selects checked retained `vendor_a`, then tries `vendor_b`. An invalid
supplied slot fails. It opens super read-only and reads only validated
linear vendor extents. The temporary vendor image
stays under `/run` and is removed after extraction. No partition is mounted
or changed. The stock vendor filesystem must be ext2, ext3, or ext4.

`debugfs` reads only the nine required stock files under `/firmware`.
It checks each regular file and its size before publication. The speaker
coefficient files are taken directly from stock storage. No coefficient
file is generated. Missing files fail extraction and leave no completion
stamp. The source image must supply all nine files. Extraction from retained
`vendor_a` passed on the phone on 25 December 2026. Unsupported snapshots or filesystems are not
converted by this service.

The service installs files under `/usr/lib/firmware/`. The ES21 Wi-Fi name
and two Bluetooth names are relative symlinks. The completion stamp is
`/usr/lib/firmware/.pixel6a-stock-ready`. Later boots skip the service.
Remove the stamp on the phone to repeat extraction if firmware files are
removed. Copy the nine required files only. Keep calibration on `persist`
and in the battery EEPROM. No firmware is included in Git, COPR, or the
cloud image build inputs.

Boot support blocks automatic loading of firmware-dependent modules. Runtime
services still load them explicitly after the firmware service succeeds.
It also sets `aoc_autoload_firmware=0`. Boot support omits these modules
from the initramfs. The four hardware startup units require the firmware
service through drop-ins. No module reload is used during extraction.

Local tests use synthetic AOSP metadata and synthetic firmware files.
They check both slots, metadata backup, checksums, extent bounds, missing
files, MFC size, alias symlinks, and the completion stamp. They also check
absent bootconfig and retained source selection. Device extraction passed.
A boot with the completion stamp removed passed on 25 December 2026.
Extraction finished at 5.98 seconds, before static module loading and
udev coldplug. All runtime services passed. Signed runtime release 1-7
comes from COPR build 11593934.

Release 1-9 supplies `pixel6a-boot-success.service`. It runs after protected
hardware startup and the desktop session. It requires the userdata root,
USB SSH, CPU protection, charge policy, and protected desktop audio.
The helper checks the selected installed boot kernel against the running
kernel package. It waits for battery setup to finish. Battery setup stops
and starts the charge timer. The confirmation unit requires battery setup
instead of the timer, so this timer stop does not cancel confirmation.
The helper still checks that the charge timer is active. Its read-only command is:

```sh
/usr/libexec/pixel6a/mark-boot-success.py check
```

The Pixel DEVI layout comes from Google's
[DevInfo.h](https://android.googlesource.com/device/google/gs-common/+/755a64eca6e84e1dbcf9bc5b79d4e5e20ec6d331/bootctrl/aidl/DevInfo.h).
The success bit follows Google's
[markBootSuccessful](https://android.googlesource.com/device/google/gs-common/+/755a64eca6e84e1dbcf9bc5b79d4e5e20ec6d331/bootctrl/aidl/BootControl.cpp).
The helper is an original MIT implementation of this record format.
It accepts the checked 8192-byte partition and DEVI version 3.3 or later
within major version 3. It requires one active, bootable slot. A supplied
Android boot slot must match it. It sets bit `0x02` in that slot's flag
byte. It preserves every other byte and verifies the full partition after
`fsync`. If the kernel exposes devinfo read-only, it permits writing for
this update and restores the original read-only state on exit.
An already confirmed slot causes no write or read-only state change. Invalid metadata,
failed health checks, or a different installed boot kernel fail the service.
Nine synthetic tests cover both slots, the write checks, and read-only
state restoration after a failed write.

On 24 December 2026, the phone test reports 96 percent, about 29.5 C,
and battery health Good. Charging stays inhibited. Wi-Fi startup and
scanning pass. A second automatic startup and physical cold boot remain open.

Build this package through public COPR SCM:

```sh
make copr-build package=pixel6a-runtime
```

## GNSS startup check

Runtime release 4 requires GNSS release 5 and kernel release 4 or later.
Its preset enables `pixel6a-gnss-check.service`. The oneshot service runs
after SSH, CPU protection, and battery setup. It checks the running kernel
build ID before GPIO access. It checks MCU wake and one SSI header, then
restores supply and GPIO state and removes both GNSS test modules.
It reports only status and byte counts. It does not load firmware or
provide a GNSS class, gpsd connection, or satellite fix. The service does
not hold the GNSS supplies on after the check.

COPR build 11600767 and all runtime tests passed. RPM signatures passed
on the host and phone. The startup check passed when enabled and ran
automatically after a normal reboot with kernel release 4 installed in
`boot_a`. Phosh and protection services started. No system services failed.
No test modules or recovery timer remained.

## Persistent read-only RTC interface

Runtime release 5 requires kernel release 5 and RTC release 2.
The RPM owns `pixel6a-rtc-setup.service`, its helper, and its preset.
The service checks the running kernel build ID before loading the module.
It requires valid advancing RTC samples and compares read-only ioctls with
sysfs time. It then keeps the module loaded and `/dev/rtc0` available.
The helper accepts a repeated start only if the same checked interface is
already present. A failed first start removes its module when possible.

The service does not set the system clock, hardware time, or alarms.
Kernel hardware-to-system reads, system-to-hardware writes, and update IRQ
emulation remain disabled. Runtime release 5 also checks each GNSS
protection service separately. All 47 local runtime tests passed.
COPR build and normal reboot tests passed as recorded below.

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
module stays loaded at idle. The service does not set the system clock,
hardware time, or alarms. Boot time policy, time setting, alarms, and
backup power remain open.

A repeated RTC service start also passed with the existing module loaded.

## Incoming call sound

Release `1.0-17` requires `feedbackd`, `sound-theme-freedesktop`, and
`libcanberra-backend-pulse`. The image disables weak dependencies. Without
the PulseAudio backend, libcanberra reports `No such driver` and the phone
does not ring. The user heard the standard ringtone after backend installation
on 27 December 2026. The user confirmed ringtone and vibration during a real incoming call.

The first-use defaults enable the protected speaker at 35 percent and the
ringtone role at 100 percent. Audio startup checks the protection firmware
and calibration before it enables output. Saved user volume and mute settings
remain in effect. Other media roles keep their existing mute defaults.

## Vibration startup

Release `1.0-18` requires vibration release 9. The runtime owns retained
firmware extraction, the startup service, input permissions, and the device
feedback theme. The vibration RPM owns the kernel modules. It has no runtime
dependency. This keeps package dependencies in one direction.

`pixel6a-vibration-setup.service` starts after SSH, CPU protection, and
protected audio setup. It checks the running kernel build ID, module paths,
firmware state, and one input device. It sends no effect at startup. The
service removes the node and driver if startup fails. Its stop action
removes the node first, so the driver restores the GPIO state.

The input rule gives the active desktop account access to the motor. The
device theme inherits the standard ringtone. It replaces incoming call
vibration with one 100 ms rumble pulse. The driver keeps the tested ten
percent gain limit. Full gain and suspend still need tests. No proprietary
firmware is included in either RPM. Firmware extraction keeps `super`
read-only and skips files that are already installed.

Startup, the input rule, feedback invocation, idle state, and phone health
checks passed on 27 December 2026. The user confirmed physical vibration during a real incoming call.
Automatic startup and incoming feedback invocation passed after normal
reboot with the signed release 19 RPM. The motor returned to idle.

## Signed phone verification

COPR build [11602344](https://copr.fedorainfracloud.org/coprs/build/11602344)
produced signed runtime `1.0-19`. Build
[11602329](https://copr.fedorainfracloud.org/coprs/build/11602329) produced
signed vibration `7.3.0-9`. Both were installed over USB. Package verification
passed after normal reboot. Phosh, ModemManager, speaker protection, and
vibration startup were active. All 69 AOC services were present. No system
services failed. Native call controls restored 100 percent volume, selected
both amplifier routes, and closed the PCM handles cleanly. Incoming feedback
completed and the motor returned to idle. No mobile data test was run.

## Display wake and upgrade clock

Release `1.0-22` requires Wi-Fi driver `7.3.0-6`. The driver uses Linux
firmware sleep transitions. The display wake helper waits for `user.slice`
to thaw before it sends a Phosh screen request. It retries temporary
D-Bus failures. This prevents a frozen session from stopping the helper.
Four local helper checks passed. COPR passed all 58 existing runtime tests.

Release 22 keeps the release 21 clock floor update. After a verified RPM
upgrade, the transaction updates `/usr/lib/clock-epoch`. This prevents
an immediate reboot from using a clock value before the new RPM signature.
It does not replace RTC or NTP. A normal device reboot passed without a
manual clock correction. Wi-Fi, Phosh, and ModemManager started correctly.
Longer suspend and physical screen wake still need tests.

## Power repair dependencies

Release `1.0-24` requires kernel `7.3.0-10`, modem `7.3.0-12`, and
Wi-Fi `7.3.0-8` or later. These drivers retain UFS PHY state, hold the
modem PHY rails, and read real offline root-port configuration.
The modem sleep handshake and display thaw wait remain active.
Rebuild boot and userdata together. The UFS driver is also in initramfs.
No runtime service changes a UFS suspend level. Automatic suspend stays
an image preference. Device tests must qualify the new power transitions.

Release `1.0-25` requires kernel `7.3.0-11` for the UFS PHY clock-order
fix and table end entry. Signed COPR build
[11602897](https://copr.fedorainfracloud.org/coprs/build/11602897) passed all
58 package tests. Rebuild boot and userdata together. Device suspend
validation remains required.

## Power work dependencies

Runtime `1.0-26` requires kernel `7.3.0-12` and modem `7.3.0-13`. These
versions add the GS101 reference-clock control and wait for modem power
work before sleep. COPR build
[11602958](https://copr.fedorainfracloud.org/coprs/build/11602958) passed all
58 package tests and published the signed RPM. The signature passed on
the host and phone. The RPM is installed. The new kernel RAM test remains
required. No protection limit or hardware helper changed in this release.


## Power checkpoint dependencies

Release `1.0-28` requires kernel `7.3.0-16` and modem `7.3.0-17` or newer.
It keeps the runtime 27 quick SIT sleep path and service presets. This
release changes package requirements only. It adds no test timer,
private input, or manual device configuration.

Kernel 16 and modem 17 passed RAM startup and a longer physical Power
wake test. UFS and modem PCI power errors were zero. Wi-Fi had a command
timeout and firmware trap, then recovered. Keep automatic suspend
disabled until repeated Wi-Fi resume tests pass without those faults.
The normal image build must install this dependency set. The installed
boot image must use the same kernel as root before slot confirmation.


## Persistent power checkpoint

The tested kernel 16 boot image was installed in `boot_a`. Its readback
hash matched the RAM-tested image. Read-only access was restored. Normal
reboot passed with kernel 16, modem 17, runtime 28, and Wi-Fi 8 installed.
Userdata and vendor boot were unchanged. Slot `a` is confirmed.

No startup jobs or failed system units remain. Modem setup, CP boot,
file services, RTC, GNSS, vibration, audio, CPU protection, and charging
services are active. Registration state 8, USB SSH, Wi-Fi SSH, and three
small Wi-Fi gateway packets passed. No test recovery timer remains.
The previous boot image is saved on the host. The known Wi-Fi resume
command timeout and firmware trap still need repair. Keep automatic
suspend disabled until repeated error-free resume tests pass.

The user confirmed that the desktop is visible after normal reboot.
The physical desktop check passed for the persistent checkpoint.

## CPU guard during sleep

Release 29 adds `pixel6a-cpu-sleep.service` as a required sleep dependency.
It freezes the CPU guard cgroup before `sleep.target` and thaws it after
sleep. Systemd pauses the watchdog while the cgroup is frozen and resets
it on thaw. The guard keeps its PID and active service state. Dependent
modem services stay active. The awake five-second watchdog stays enabled.
CPU frequency limits and kernel thermal control stay in place.

The RPM owns the unit and a relative link in `sleep.target.requires`.
Upgrades install the same dependency as fresh images. No preset change
is needed. `ExecStopPost` also attempts thaw if unit startup fails.
The unit does not enable automatic suspend or the Wi-Fi D0 test mode.

Two seven-second awake checks passed. Cycles 28 and 29 kept the CPU guard
PID and restart count unchanged. Cycle 29 completed about 5.6 seconds
between kernel sleep entry and exit. This exceeds the old watchdog
interval. All modem services stayed active. No watchdog abort occurred.
The modem still woke early. Long system sleep validation remains open.
Release 29 requires the GEMS temperature response fix from daemon release 3.

Cycle 30 used the installed RPM unit without a temporary copy. It passed
an 85.5-second sleep cycle with modem daemon 3 and Wi-Fi 9 D0 mode.
The CPU guard kept its PID and had no watchdog restart. All modem services
stayed active. There was no early modem wake. Wi-Fi, UFS, PHY, PCI power,
and kernel error counts were zero. The desktop returned in 2.6 seconds.
Normal Wi-Fi mode was restored after that test. The two later long
cycles are recorded below. Automatic suspend remains disabled.


## Wi-Fi resume setting

Release 30 sets `s2idle_keep_d0=Y` in the existing `wifi-setup.sh` script,
after the module load block. The same write covers a module that is
already loaded. Startup uses `insmod`, so a `modprobe.d` setting alone
would not apply. The RPM requires Wi-Fi release 9, which supplies this
parameter. No new service, configuration file, or kernel module is added.

Three watched cycles passed with this setting and the installed CPU sleep
unit and GEMS response fix. Kernel intervals were 85.5, 301.2, and 307.7
seconds. The screen stayed off until Power. Both SSH paths, modem
registration, and small LAN gateway tests passed. The CPU guard did not
restart. Wi-Fi traps, command timeouts, UFS, PHY, PCI power, and kernel
error counts were zero. Sleep power use is unmeasured. Automatic suspend
remains disabled.

Signed [COPR build 11607007](https://copr.fedorainfracloud.org/coprs/build/11607007)
passed all 58 runtime package tests. Host and phone signature checks and
installation passed. A normal reboot selected D0 `Y` from runtime 1.0-30
without a manual write. RPM verification passed. Both SSH paths, Wi-Fi
association, small LAN gateway tests, modem registration, Phosh, and
protection services passed. The CPU guard had no restart. No startup job
or failed system service remained. Test tracing was removed before reboot.
The builder requires runtime 1.0-30 for new userdata images.


## RTC clock policy, release 31

The existing RTC startup service runs before `time-set.target` and
`sysinit.target`. It waits for module loading and root remount. It has
no CPU, SSH, or battery dependency. RTC reads use the native PMIC map.
The service checks the running kernel, loads RTC release 3 with checked
calendar writes enabled, and verifies advancing class samples.
It advances system UTC only when RTC is more than two seconds newer.
It never moves the system clock backward.

The RTC synchronization timer runs after one minute and then every
30 minutes. The helper writes hardware UTC only when `timedatectl`
reports NTP synchronization. It checks write readback. Unsynchronized
system time leaves RTC unchanged. The RPM owns the early startup and
timer links. They apply to upgrades and new images. A unit mask can
stop this policy. Alarms and physical backup retention remain untested.

Thirteen RTC helper tests pass locally. They cover invalid dates, stale
samples, disagreement, clock rollback, unsynchronized writes, leap dates,
calendar limits, and write readback. The service order passed verification
on the phone. The advance policy kept the already correct live system
clock. Signed RPM installation and normal early boot remain to be tested.

## RTC and GNSS updates, 29 December 2026

Release 31 requires RTC release 3. RTC startup runs before `time-set.target`
and `sysinit.target`. It advances system time from a valid RTC reading.
It never moves system time backward. The hardware clock uses UTC. A timer
synchronizes it only after NTP reports synchronization. The timer runs one
minute after boot, then every 30 minutes. RTC alarms remain unsupported.

The signed release 31 RPM passed 65 package tests and a normal phone reboot.
RTC startup advanced the system clock before Wi-Fi startup. The timer wrote
checked UTC after NTP synchronization. Both SSH paths, Phosh, modem
registration, Wi-Fi LAN traffic, and protection services passed.

Release 32 requires GNSS release 6. This driver checks length limits in
both SSI receive headers. The normal boot check still reads one header,
restores GPIO and supply state, and removes both manual modules. It does
not load GNSS firmware or provide satellite reception.

## Protected charge policy, release 33

The timer now checks battery presence, health, voltage, capacity, and
temperature on every run. A missing, unreadable, or invalid reading selects
charge inhibit. Only a present battery with Good health, 3.0 through
4.45 V, and 10 through less than 40 C can use automatic charging.

Charging stops at 80 percent and restarts at 78 percent. At 79 percent,
the policy keeps the selected automatic or inhibited state. Decimal values
with leading zeros are checked without shell arithmetic errors. Manual
and timer controls use the same lock. If a control write or readback fails,
the helper requests charge inhibit and reports failure.

Fourteen policy tests cover thresholds, hysteresis, invalid readings,
sensor read errors, and control failures. Physical USB removal, charge
current near the thresholds, and temperature limit tests remain open.
Keep kernel charger protection, calibration, and CPU limits unchanged.

## Native RTC alarms, release 34

RTC startup requires RTC release 4. It enables the checked alarm and wake
interfaces on the native MFD child. It verifies the driver, wake attribute,
and alarm IRQ. Startup does not set an alarm time. Boot clock advancement
and NTP synchronization keep their existing checks.

Linux holds a wake-capable RTC module. A normal reboot is needed to load
a replacement module. Do not force module removal. Awake alarm IRQ tests
pass. Wake from sleep and backup retention remain open.

## Video codecs, release 35

Runtime requires MFC release 3 for native H.264, HEVC, VP8, and VP9
decoding. No new service or firmware path is added. The existing signed
GStreamer package selects the native V4L2 decoder. Eight-bit Full HD
streams pass separate device tests. Other profiles and sleep state need
further validation.

## Native video capture, release 36

Runtime requires MFC release 3 and GStreamer V4L2 release 4. These packages
provide four native codecs and the two-plane P010 capture mapping.
The builder requires runtime 36 and does not repeat the plugin dependency.
No new hardware service or firmware path is added.

Signed build [11611577](https://copr.fedorainfracloud.org/coprs/build/11611577)
passes all 79 runtime tests. Host and phone signatures, installation, and
normal reboot pass on kernel 18. Native RTC alarms, all four codecs, and
ten-bit capture pass device checks. No system service fails. Protection
services and the CPU guard stay active.

Eight further thermal policy tests check sensor errors, invalid readings,
hot values, cool thresholds, and recovery hysteresis. Run them locally:

```sh
python3 drivers/pixel6a-runtime/test-cpu-guard.py
```

These tests do not heat the phone or change live protection limits.
Physical thermal response remains open.

## Desktop user directories

Runtime 38 requires `xdg-user-dirs`. Desktop startup runs
`xdg-user-dirs-update` as the session user. This creates the standard user
directories and preserves existing user choices. GNOME Camera needs the
Pictures directory to save a photo. A fresh account previously had no
XDG Pictures path. No photo or user configuration is included in the RPM.

## Front-camera startup

Runtime 45 requires camera 23 and private libcamera 0.7.2-5. `pixel6a-camera-setup.service` starts after
protected CPU, charge, audio, and camera GPIO setup. The helper registers
the complete front-camera graph. The native sensor controls clock, reset,
and supplies when the Camera app starts and stops capture. Idle supplies
are off. There is no capture timer or always-powered sensor.

Service stop removes the graph and restores the saved PMIC, sensor, pin,
controller, and CSI state. A failed detach keeps the module loaded.
Startup rejects an existing manual session. The helper shares preflight
and restoration checks with the camera package. Its state record stays
in `/run` on the phone. It contains no firmware or user credentials.

The user confirms normal app reopen, photo capture, video capture, and
QR scanning with the local startup module. Private libcamera release 5
fixes request cancellation and worker message cleanup on stop. Ten local
photo sessions pass with one WirePlumber process. Camera 21 and runtime 43 passed ten further signed
photo sessions after normal reboot. The camera service starts
automatically. Native supplies are off after each stream. No system
service has failed. The front sensor supplies location and rotation
metadata. Host and phone signature checks pass.
Native rear-camera power and camera sleep power remain open.

## Camera startup and charge timer ordering

Runtime 41 fixes a canceled camera start job during normal boot. Battery
setup stops and restarts the charge timer while it initializes the gauge.
A direct camera requirement on that timer canceled the pending camera job.

The camera now requires and waits for battery setup. It wants the timer
and keeps its ordering after the timer. The shared preflight still checks
that the charge timer, CPU guard, protected audio, and SSH are active
before any module loads. No hardware protection setting changes.

## Front-camera orientation

Runtime 45 requires camera 23. Both front stream overlays set sensor
rotation to 270 degrees. The user confirms that the front preview is
upright with this setting. Signed RPM installation and normal reboot pass. The stream sends
`image-orientation=rotate-90`. A new JPEG has EXIF orientation 6. Photo
capture and decode pass. Sensor supplies are off after the test.

## Native front and main camera startup

Runtime 46 requires camera 24. It enables the startup service for front
IMX355 and main IMX363. The helper saves both pin states and uses automatic
CSI link selection. Sensor supplies turn off between captures. Signed installation, normal
reboot, photo capture, and repeated app switching pass.

See the [camera package](../pixel6a-camera/README.md#native-front-and-main-camera-startup)
for power handoff, device tests, and remaining checks.

## Signed main-camera orientation

Runtime 47 requires camera 25. Both signed packages are installed. Normal
reboot starts both native sensors on kernel 20. The service is enabled
and active. Package files and protection checks pass. Main-camera JPEG
capture and decode pass with EXIF orientation 6. Sensor supplies turn off
after capture. WirePlumber has no restart. No system service has failed.

See the [camera package](../pixel6a-camera/README.md#main-camera-orientation)
for signed build links, rotation checks, and remaining work.

## Unused local power control

Runtime 53 requires signed kernel 21, Wi-Fi 11, and pixel6a-power 5.
One `pixel6a-power-setup.service` starts after CPU, charge, audio, and
camera setup. It checks the running kernel, driver RPM, all loaded module
build notes, and protection services. It then releases unused GDC, MCSC,
BO, G3AA, and TNR references. A failed release restores the powered state. A later
failure attempts every earlier changed domain restoration. Multiple errors
are reported together. Repeated starts accept already-off domains.
No resident process is needed.

The driver RPM contains shared hardware callbacks and separate public
domain tables. It keeps automatic loading disabled. Runtime owns startup
policy and the service preset. No hardware sequence is copied here.

Signed power 2 and runtime 50 pass normal boot and a ten-minute RTC
repeat. The cycle lasts 599.991 seconds. Timekeeping is suspended for
598.604 seconds. GDC and MCSC restore context and return to off.

BO passes six controlled cycles, both native camera captures, and RTC
wake with all three domains off.

Signed power 3 and runtime 51 pass normal boot and all three RTC repeats.
The ten-minute cycle lasts 599.519 seconds. Timekeeping is
suspended for 598.155 seconds. All three domains restore context
and return to off. Both native cameras capture after the repeat. The alarm
is cleared, Wi-Fi returns, and no service fails. Signed builds are
[11624426](https://copr.fedorainfracloud.org/coprs/build/11624426) and
[11624434](https://copr.fedorainfracloud.org/coprs/build/11624434).
USB remains connected. USB-free power measurement is still required.

See the [power driver](../pixel6a-power/README.md).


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


TNR passes six controlled cycles, both native camera captures while off,
and RTC wake. Runtime 53 verifies all five modules before it changes any
power reference. A fifth-domain failure restores all four earlier changes.
The driver RPM owns the conditional hardware sequence. Twenty-two startup
and restoration tests pass. Signed power 5 startup remains the next check.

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

## Six unused power domains

Release 55 requires pixel6a-power 6. Its protected startup service checks
GDC, MCSC, BO, G3AA, TNR, and TPU before it releases any reference.
A failed later request restores every earlier changed domain. A domain
that was already off stays off during this recovery. Repeated startup
leaves the six domains off. The 25 startup tests pass. The private TPU
module passes controlled cycles, native camera capture, and RTC wake.
Signed runtime 55 and power 6 now pass normal startup with kernel 25.
All six domains are off. The normal RTC wake restores each domain.
Both native camera captures and protection checks pass.
No TPU battery power saving is measured.

See the [signed kernel 25 checkpoint](../../README.md#signed-kernel-25-checkpoint)
for normal startup, RTC wake, and current power limits.

## Desktop recovery and short Power press

The audio state helper checks the desktop audio and bus sockets before
it starts a command. Failed retries increase to thirty seconds. Identical
errors are logged once. Normal volume polling and protected call-profile
restoration stay enabled.

Camera and power setup require the stable audio setup service. They keep
audio-ready startup ordering. Desktop exit does not stop these hardware
services. A short Power press is handled by Phosh and the display wake
service. Logind does not power off when the desktop is absent. The new
logind policy takes effect at the next boot.

This service change does not fix concurrent media-device removal. The
separate kernel subdev_open shutdown race remains under review.
