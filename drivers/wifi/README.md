# Driver-only BCM4389 build

This SCM build uses `kernel-pixel6a-devel` for kernel 31. It compiles
brcmfmac and brcmutil. It does not compile another full kernel.
The kernel and Device Tree stay at `7.3.0-pixel6a.31.fc45.aarch64`.

Release 22 tests DMA index ordering for BCM4389. Firmware can poll
coherent indices before a doorbell. The candidate orders ring access
before an index write and ring data reads after an index read. It uses
single index loads and stores. A new numeric report reads current
firmware indices without changing cached ring pointers. Four source
tests check production helpers. Build `11567749`, the signed update,
and scan passed. Initial IP HTTP and Google HTTPS passed. The second
IP request timed out. DMA ordering did not fix repeated traffic.


Release 20 passed public SCM build `11567720` and the signed native
update. PCIe passed, but the first firmware command timed out. Release
21 returns to the release 19 start path. It excludes receive packet ID
zero, which the pinned Google driver reserves as invalid. It reserves
one extra receive ID. Build `11567739`, the signed update, and scan
passed. Initial IP HTTP and Google HTTPS passed. The second IP request
timed out. Packet ID zero did not fix repeated Internet traffic.

Driver release 9 passed public COPR build
[11567465](https://copr.fedorainfracloud.org/coprs/build/11567465).
Its source build took 55 seconds and its RPM build took 38 seconds.
All three production tests, signature checks, and the native update
passed. Wi-Fi association, DHCP, direct IP HTTP, and gateway ping passed.
A reverse ping established the laptop neighbor entry. The next laptop
ping passed. A 1 MiB transfer then stopped after 584 KiB.

The transmit ring held 510 pending packets and 161 queued packets.
Receive buffers still had space. TCM indices did not fix the stall.
Earlier driver release 8 found the same full transmit ring. Driver
release 10 passed SCM build `11567474` and the signed native update.
Its host capability test failed at firmware start. No Wi-Fi interface
appeared. USB SSH and Phosh stayed active. Release 11 removes the failed
TCM and host capability tests. It initializes all BCM4389 flow creation
fields in reused control slots. Build `11567484`, the signed update,
association, DHCP, direct IP HTTP, and ping passed. The 1 MiB transfer
still stopped after 640 KiB. The log found stale priority and interrupt
vector fields. Clearing them did not fix the full transmit ring.
Release 12 tests correct version 7 shared buffer fields and a 4 KiB host
trap buffer. It does not set phase or wake capability flags. Kernel 31, the rootfs, and boot images are reused. No further
DNS checks are used. Stable transfers and reconnect remain pending.

The following records describe earlier tests.

Release 4 passed public COPR build `11567248`. Its build phase took
37 seconds. The signed RPM passed native DNF upgrade, module selection,
and PCIe tests. Wi-Fi scan passed on Bluejay. Fedora created `wlp1s0`
and found access points on 2.4 GHz and 5 GHz. USB SSH and Phosh stayed
active. No firmware H2D livelock appeared in this test. Association,
data transfer, reconnect, and long use remain pending. Receive packet
ID warnings and an unsupported channel specification warning remain.
Do not claim stable Wi-Fi or 6 GHz support from this result.

Release 4 did not complete association. Phosh password entry and the
Stevia keyboard now work. The driver rejects `BRCMF_C_SET_SSID` with
Linux error `-52`. Many receive packet ID allocation warnings remain.
Release 5 reserves space for in-flight control completions. It leaves
992 data buffers and 32 control IDs. It also logs firmware rejection
status without command payloads. Host helper tests pass. COPR build and
device tests remain pending.

Release 5 passed COPR build `11567304`. Its build phase took 36 seconds.
The signed native DNF upgrade passed. A module reload did not restart
firmware. A clean kernel 31 RAM boot passed PCIe and Wi-Fi scan. Receive
packet ID warnings were zero. Association still failed. The firmware
reported `BADSSIDLEN` for the join iovar and `BUFTOOSHORT` for the fallback.
Release 6 tests the Google extended join v1 layout for BCM4389 only.
Its production message layout test passes on the host. Build and hardware
results remain pending.

The parent repository supplies the upstream source archive and RPM
patches. Run this build from the full repository checkout. The COPR
entry is the root `.copr/Makefile`. It uses the selected spec name.
COPR builds the source RPM from the full checkout.

```sh
copr-cli buildscm vorona/pixel6a-copr \
    --clone-url https://github.com/BOPOHA/pixel6a-copr.git \
    --commit COMMIT --subdir drivers/wifi \
    --spec pixel6a-wifi.spec --method make_srpm \
    --nowait -r fedora-45-aarch64
```

The COPR chroot needs the public project repository as an additional
repository. It supplies the exact development package dependency.

Patch 32 selects BAR1 windows with the mapped PCI aperture size.
A lock protects each window selection and RAM access. Bulk copies
use at most four KiB per lock. Firmware, NVRAM, shared rings, scalar
access, and failure dumps use the same helpers. The mapping remains
inside its four MiB PCI resource. Firmware first and last word readback
must pass before startup. No phone firmware partition is written.

The RPM installs under `updates/pixel6a-wifi`. `depmod` selects those
modules for kernel 31. The native radio blacklist remains active.
Load the modules only through a manual test with USB SSH and timed
recovery. Remove the RPM and run `depmod` to restore the kernel modules.

Do not raise the accepted firmware protocol version without a protocol
port. A firmware upload does not prove a Wi-Fi interface or connection.
The first source build, `11567161`, failed because COPR selected the
root entry while its current directory was `drivers/wifi`. The root
entry now uses the repository path and the requested spec. The next
build, `11567167`, passed. Its build phase took 38 seconds. The signed
RPM download is about 140 KiB. The matching module check and host memory
tests passed in the native aarch64 build root.

Native kernel 31 passed offline DNF installation and module selection.
Firmware upload, first and last word readback, and firmware startup
passed. The firmware then reported a D11 core reset failure and an AXI
fault. The first control query timed out. No Wi-Fi interface or scan
passed. USB SSH and Phosh remained active. The failure dump stayed inside
the PCI mapping. The remove path reported a workqueue warning for an
uninitialized reset work item. Chip power sequencing and that cleanup
guard are the next candidate changes. Firmware protocol acceptance did
not block this test.

Release 2 passed public COPR build `11567199`. Its build phase took
40 seconds. The signed RPM passed native offline DNF upgrade and module
selection. All five backplane power domains became ready. Coherent BAR
readback passed. Firmware initialized all three radio sections and
ThreadX. The earlier D11 reset fault and Linux cleanup warning are gone.
Firmware then reported an H2D message livelock and trap. The first control
query timed out. No Wi-Fi interface or scan passed. USB SSH and Phosh
remained active. The full kernel and Device Tree stay at kernel 31.

Release 3 is the next candidate. Patch 35 sets the BCM4389 host message
epoch for each submission ring. The pinned Google source starts at one
and advances modulo 253. Patch 36 reserves sixteen receive packet IDs
for event and IOCTL response buffers. Release 2 exhausted those IDs with
data buffers. Host tests execute the production helpers. They check
sequence wrap, separate rings, buffer limits, and other chip behavior.
Ring phase and completion synchronization still need review. Build and
hardware results remain pending. COPR build `11567227` failed because
the new log statement used an absent helper. The statement now uses
standard `wiphy_info`. No device test ran from that failed build.

The corrected release 3 passed COPR build `11567234`. Its build phase
took 37 seconds. Both production helper tests and module vermagic passed.
The signed RPM passed native DNF upgrade and PCIe tests. Firmware still
reported the same H2D livelock. Control buffer IDs remained exhausted.
No Wi-Fi interface or scan passed. USB SSH and Phosh stayed active.

The device result showed that the BCM4389 message checks did not run.
PCIe probe copies an unset `coreid` field into the bus chip ID. Release 4
adds Patch 37 to copy the detected chip ID and revision. The host test
now includes the production PCIe identity assignments. It rejects the
old initialization and passes the new initialization with the message
helpers. Release 4 passed the build and scan tests described above.

The user requested reference review of
https://github.com/Rocho-EL-Locho/bcmdhd-gs101.
It adapts Google's downstream driver for another project's GS101 kernel.
It produces `bcmdhd4389.ko`, not brcmfmac. Its kernel interfaces and
firmware paths need a separate port. Its repository claims do not prove
working Wi-Fi on Bluejay. The Nura Bluejay page lists Wi-Fi as broken.
Use the code as a reference only. Keep the upstream Fedora driver path.
Import any needed downstream code through documented RPM patches.


## Native development build

Use `make native-wifi-source` at the repository root to export the active
RPM Patch sources for a native module build. The archive includes checksums,
source tests, and the source commit. It has no firmware. A native Fedora
45 build with the exact kernel 31 development package passed. The first
build took 39.1 seconds. A clean rebuild with ccache took 4.3 seconds.
All 47 cacheable calls were hits. Module hashes stayed the same. Device
loading of those native modules remains pending. COPR continues to build
signed release RPMs from public Git. No local SRPM build is needed.
