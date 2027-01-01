# Pixel 6a runtime modules

Build the missing hardware node modules from source for exact stable kernel.
Use public COPR SCM. Do not copy the private `.ko` files into an image.
The module sources keep their GPL-2.0-only headers. The GPU shader check
keeps its MIT header.

Sources come from `pixel6a-private/device/native/` and `device/modules/`.
The display and GPU Device Tree sources come from the checked stable kernel
integration inputs. Thermal and GSA Device Tree values were recovered
from the checked stable kernel overlay payloads. The new C loaders require
Bluejay and explicit `enable=1`. They refuse duplicate hardware nodes.
Active hardware overlays stay loaded until restart.

| Module | Function |
| --- | --- |
| `pixel6a_thermal_node` | Three CPU zones, stock temperature reads, and CPU cooling maps. |
| `pixel6a_gsa_node` | GSA, authenticated AOC load, and mailbox nodes. |
| `pixel6a_speaker_dsp` | Protected DSP setup before factory calibration. |
| `pixel6a-bt-baud-probe` | Checked Bluetooth UART speed of 921600 baud. |
| `display-dsi-node` | Checked native DECON, DSI, and panel nodes. |
| `display-dsi-read` | Panel power and brightness readback. |
| `gpu-node` | Mali-G78 at 151 MHz with linked parent and embedded power domains. |

The runtime must check live display and GPU phandles before it loads these
overlays. The overlays use exported Device Tree symbols. The kernel resolves each
reference when it applies the overlay. Phandle numbers can change between
kernel builds. Do not load the overlays without the runtime checks.

Thermal values retain 90 C BIG and MID passive trips, 95 C LITTLE passive
trip, and 115 C hot and critical trips. The CPU guard must keep the tested
caps and select minimum frequency for invalid data. Full stock limits
remain disabled.

Source records:

- Pixel 6 port: `6128a6d38e88848ea4b3d9ce2ece221c9b46de50`.
- GS101 board: Android tag `android-16.0.0_r0.9`.
- GSA: `204078758737776959ecc85c527a00fd2cabb62f`.
- AOC: `ac69293d11343b47f0b2b758b0df9f936360dbd4`.
- Amplifiers: `33976d763bc0ace11603e7ecb207fc2b6e3f2608`.

Keep authentication, factory calibration, speaker protection, and all
thermal checks. Load AOC firmware only once per boot. Use bounded RAM
tests before enabling each hardware service on a new image.

## GPU power domains

The GPU node now uses one provider for the parent G3D domain and the
embedded G3D domain. The provider owns both clock regions and links the
child to its parent through genpd. It preserves the native GPU clocks,
interrupts, and operating point. The runtime checks cmu_top, gic, and
acpm_ipc before it loads the overlay. This package owns the validator and its one gpu.dts file.
Runtime 57 requires this module version. Older runtime versions conflict
with it. Module release 4 also requires pixel6a-gpu release 2. Upgrade all three
packages together.

The parent table preserves all 58 stock descriptors from Google SoC
revision 204078758737776959ecc85c527a00fd2cabb62f. The source file is
flexpmu_cal_local_gs101.h, Linux tables. The secure save and restore call
comes from exynos-pd_el3.c at the same revision. cmucal-sfr.c defines the
PLL_CON3 STABLE bit at bit 29. A bounded wait checks this changing status
bit. The saved configuration check excludes only this status bit at the
two PLL_CON3 offsets. A configuration mismatch or lock timeout blocks
further transitions. Status reads do not access clocks when the parent
is off. One lock protects status and both domain callbacks.

The RAM provider passes a controlled cycle and a thirty-second RTC wake.
Both domains turn off and restore. Native shaders and both cameras pass.
Three separate shader jobs also pass without an extra runtime reference.
Each job restores both domains; automatic idle returns both to off.
All protection checks pass. No GPU power saving is confirmed yet.

Keep automatic power-off disabled in the package until normal startup,
repeated RTC wake, and matched USB-free power tests pass. The existing
kernel ABI dependency remains exact. Do not unload the active provider.
The host tests cover 1312 parent cases, 162 child cases, and 13 consumer
checks. A failed secure save stops the sequence. It keeps clocks on and
blocks further transitions. A blocked parent or child rejects repeated
calls without hardware operations. The first error stays available.

The native PM domain start callback checks physical power. Panfrost calls
it before probe and resume register access. This also rejects failed
physical restore when synchronous genpd resume reports logical power-on.
Status reads avoid CMU access after a blocked transition. Six actual
overlay checks and all seven ARM module ABI checks pass. Signed package
startup and repeated resume checks remain required.

Signed module release 4 and GPU release 2 build and signature checks pass.
The combined upgrade with runtime 57 passes. Fresh RAM startup remains
required. The separate private ten-minute pair passes at 108.04 mA with
GPU on and 95.93 mA with GPU off. Treat the 12.11 mA difference as
preliminary until longer reversed pairs and transition timing pass.

## Transition record candidate

Module release 5 adds optional transition records. The module parameters
`trace=1` and `auto_off=1` are separate choices at load. Both default to
zero. `parent_off` remains a separate parent policy. Normal runtime 57
sets only `enable=1`. Automatic GPU power-off remains disabled.

The root-only `events` parameter contains the last 32 records. The
`sleep_events` parameter keeps the snapshot at PM_POST_SUSPEND. Later
rendering does not replace that snapshot. Each record gives sequence,
boottime nanoseconds, event, provider phase, return code, completed power
state, and clock/block flags. The total and retained counts expose lost
history. Reject a residency claim if its required records are absent.

Power fields describe completed transitions from this single owner.
Phase markers name the PM notifier and this provider's callbacks. They
do not trace all device callbacks or sample the PMU during sleep. Markers
read no hardware. No event is printed from a transition callback.

Host ring-order, snapshot, sequence, child, and consumer tests pass. The
ARM build and signed-kernel export checks pass. Device tests are pending.
One fresh boot with signed release 4 and GPU release 2 passes startup,
three shader jobs, thirty/120-second RTC wake, and both camera captures.
The user confirms the first desktop. The second fresh boot passes thirty-second
and repeated 120-second RTC wake, three shader jobs, and both camera checks.
Its immediate 120-second request is refused before sleep. The failed record
is retained. The repeat passes after thirty quiet seconds. The second
physical display check remains pending.

Keep the tested release 4 available. Test the signed release 5 with its
default policy before an automatic candidate. Complete transition timing
and thirty-minute power pairs in both orders before normal automatic use.

COPR build 11647935 supplies signed module release 5. Its signature, all
seven module ABI checks, and combined RPM transaction pass. The package
is installed. The loaded release 4 provider stays active until the next
RAM boot. Release 5 startup, transition records, and automatic policy
remain untested on the phone.
