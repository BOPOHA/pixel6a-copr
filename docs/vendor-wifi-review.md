# BCM4389 vendor driver review

Review date: 2026-12-20. Target: Fedora 45 aarch64 on Pixel 6a `bluejay`.
The user now prefers the Google Broadcom vendor driver with local patches.
This preference replaces the earlier plan to keep only `brcmfmac`.

## Source revisions

| Source | Pinned revision | Evidence |
| --- | --- | --- |
| Google vendor source | `3c27c64da28d46fdf0298e0956381cf6fac5d83d` | Dated 2026-05-15. The community import has the exact same Git tree. |
| Rocho vendor import | `53cd30fb2cf8fe1ddcaaedb04da6750d4b144bdc` | Tree `c060fc71593e1d57f537a0704295f85dbdb311e5` matches Google. |
| Rocho vendor port | `c5d9fc4948690e13de595bf0cd7a68bcef6ad445` | Latest commit: 2026-12-20 at 17:03 UTC. Sets the PCI device as the parent of the Wi-Fi devices. |
| Rocho kernel | `6128a6d38e88848ea4b3d9ce2ece221c9b46de50` | Supplies the PCIe compatibility layer and GPIO compatibility headers. |
| Current Google mainline vendor branch | `823ed9c9d468e6918601ab9bfe233eda54d08cdd` | `android-gs-raviole-mainline`, dated 2026-10-21. Keep it as a second source comparison. |

Google's repository `main` branch is an empty initial repository.
Use an explicit driver branch and commit.

- [Google vendor source](https://android.googlesource.com/kernel/google-modules/wlan/bcmdhd/bcm4389/+/3c27c64da28d46fdf0298e0956381cf6fac5d83d/).
- [Rocho driver](https://github.com/Rocho-EL-Locho/bcmdhd-gs101/tree/c5d9fc4948690e13de595bf0cd7a68bcef6ad445).
- [Pinned PCIe compatibility layer](https://github.com/Rocho-EL-Locho/linux-gs101/blob/6128a6d38e88848ea4b3d9ce2ece221c9b46de50/drivers/pci/controller/dwc/pcie-gs101-exynos.c).
- [Published traffic test record](https://github.com/Rocho-EL-Locho/pixel6-nura-postmarketos-unofficial/blob/main/docs/wlan/2026-10-14-c2-ledger.md).
- [Published recovery record](https://github.com/Rocho-EL-Locho/pixel6-nura-postmarketos-unofficial/blob/main/docs/wlan/2026-12-17-wlan-heilung.md).

## Important differences

| Area | Vendor driver and Rocho port | Current Fedora driver |
| --- | --- | --- |
| Protocol | Complete Google `bcmdhd4389` firmware protocol. | Upstream `brcmfmac` with BCM4389 protocol patches. |
| Recent transmit changes | The port does not change `dhd_pcie.c`, `dhd_msgbuf.c`, or `dhd_flowring.c` from the Google import. | Receive and control indices advance. Transmit completions stop during repeated traffic. |
| PCIe control | Channel 1. Separate link and chip power control. Custom `exynos_pcie_*` and `gs101_pcie_*` interfaces. | Manual `PCIE_GS101_TEST` driver. The custom interfaces are absent. |
| Wake | Out-of-band host wake. Oriole uses `gpa7-0`. | Check the Bluejay source and GPIO ownership before adding a wake definition. |
| DMA | The vendor GS101 path sets a 36-bit DMA mask. | Include DMA address limits in the test scope. This is not a proved fault cause. |
| NetworkManager | Saves a MAC set while the interface is down. Applies it when the interface opens. | Saved access point and Wi-Fi default routing already passed. |
| Unload | Removes the actual dynamic CPU hotplug callback state. | Keep the existing package as a separate comparison baseline. |
| Firmware fault | Disables the default kernel BUG on a firmware trap. User space handles the vendor HANG event. | USB SSH and timed recovery are available. Stable Wi-Fi recovery is not proved. |
| Suspend | Runtime PCIe control, packet filters, and cached station queries. | Suspend remains disabled during initial driver tests. |

The newer Google branch has API and string handling changes.
Its `dhd_pcie.c` and `dhd_flowring.c` match the older Google import.
The reviewed `dhd_msgbuf.c` difference removes an unused declaration and
changes a diagnostic string copy. It does not supply a new transmit fix.
Today's Rocho commit changes device parent links. A recent commit date
does not prove a fix for our fault.

The community record reports 100 MB at about 73 Mbit/s and 2.9 GB of
traffic over about four minutes on Pixel 6 `oriole`. Its recovery record
reports reconnect after a firmware fault in 12.6 seconds. These are
useful published results. They are not our Pixel 6a results. Fedora can
use the driver source without a Nura or postmarketOS base OS.

## Native build results

Both checks used the installed, signed `kernel-pixel6a-devel` package for
`7.3.0-pixel6a.31.fc45.aarch64`. Clang used four jobs and the existing
256 MB compiler cache. The compiler ran as `pixel6a-build`.
Neither check loaded a vendor module or flashed a partition.

1. The exact Rocho source failed after 33.885 seconds.
   `CFG80211_PORT_AUTHORIZED` selected a three-argument call.
   Our kernel requires five arguments.
2. `KCFLAGS=-DWL_MLO_BKPORT_NEW_PORT_AUTH` selected the existing
   five-argument code. The build passed that point. It failed after
   53.701 seconds at the missing `linux/of_gpio.h` header and missing
   `vmalloc` and `vfree` declarations in `dhd_pktlog.c`.

The GPIO header is also absent from the Linux 7.3 source archive.
It is not an omitted development package file. The community kernel
supplies a compatibility header. Our kernel also lacks
`linux/exynos-pci-ctrl.h` and the custom PCIe exports. Header copies alone
will not supply the missing interfaces.

Source and partial objects on the phone used 26 MB. The source archive
used 1.9 MB. USB SSH and `pixel6a-native-phosh.service` stayed active.
Battery temperature reached 30.4 degrees C. Private build logs are held
by the independent image test repository.

## Implementation plan

1. Use the verified Google import as the first vendor comparison base.
   Keep the complete firmware protocol. Put community changes and Fedora
   changes in separate, documented RPM `Patch:` sources. Check newer
   Google API fixes before writing replacements.
2. Add a vendor driver RPM beside `pixel6a-wifi`. Keep the existing
   package for comparison. Use exact kernel development files and public
   COPR SCM builds for signed release RPMs. Do not build local SRPMs.
3. Resolve authorization, GPIO, logging, compiler, and module link gaps.
   Prefer GPIO descriptor APIs for new Fedora code.
4. Add the required PCIe interfaces as a separate RPM patch. Preserve
   chip power when only the link stops. Guard register access while the
   link is down. Check DMA limits, interrupts, callback removal, and
   Bluejay wake GPIO ownership. Do not use success-returning stubs.
5. Test PCIe support before loading vendor Wi-Fi. Reuse kernel 31
   development files where possible. Required kernel changes use public
   COPR builds and RAM-only boot images.
6. Pass repeated direct traffic and a 100 MB transfer. Then test
   reconnect, unload, fault recovery, runtime power control, and suspend.

The vendor driver is a suitable candidate. It is not yet a working
Bluejay replacement. The first target is a complete module build with
all required interfaces. The next target is sustained direct Wi-Fi
traffic. A stable Wi-Fi ETA needs evidence from those tests.

## Fedora module implementation

Four new RPM Patch sources implement the candidate. Patch 55 imports
Google source. Patch 56 imports the reviewed community driver changes.
Patch 57 imports the PCIe support code. Patch 58 adapts both modules to
kernel 31. See [the vendor RPM](../drivers/wifi-vendor/README.md).

The Fedora change selects the five-argument authorization API, GPIO
descriptors, and kernel time conversion without RTC support. The PCIe
module uses the existing PMU and HSI2 resources, WLAN enable GPIO, and
shared interrupt. The first candidate supports channel 1 only. Out-of-band wake,
automatic PCIe runtime idle, and L1 substates remain disabled.

Both modules built with exact kernel 31 development files. The Wi-Fi
build took 83.295 seconds. The corrected build took 9.459 seconds with
ccache. Exact module version and dependency checks passed. Source and
objects used 43 MB on the phone. Public COPR and hardware tests remain
pending. No phone partition was flashed.

The first native PCIe test hit a kernel fault at an added HSI2 syscon
clock access. USB SSH stayed available. Release 2 removes this invalid
access. Do not load release 1. Hardware checks remain pending. The fault
log stays private in the independent image test repository.
