# Kernel patches

The spec applies the patches in order on upstream Linux v7.3.

- `0001` adds the Bluejay board compatible to the Google binding. [Source](https://github.com/omamobile/linux-omamobile/commit/e1d191f926d5a36dc21b4fc28aa0018fb9438ceb)
- `0002` adds the Bluejay board and the retained framebuffer. It uses the v7.3 Device Tree build list and the shared GS101 boot arguments. [Source](https://github.com/omamobile/linux-omamobile/commit/cc144e3c9393889368f5213d733ed999eebd6516)
- `0003` adds the stock ramoops address and zone sizes to the Fedora DTB. The values match both base DTBs from the test phone.
- `0004` uses the packaged Fedora DTB during Linux setup when the bootloader passes the stock Bluejay DTB. It preserves firmware memory ranges, reserved ranges, initramfs addresses, and EFI properties. The kernel linker includes the DTB and working buffers in the arm64 and EFI images. This patch is local Fedora bring-up work.

- `0005` imports the ST SPI touchscreen source from [Nura Linux](https://gitlab.nura.eco/nura/linux/-/tree/e8f42849a581ea8e915ad0f10c25951e696dc6b5/drivers/input/touchscreen/fts_spi). The source commit is `e8f42849a581ea8e915ad0f10c25951e696dc6b5`. The import omits the firmware and limit headers.
- `0006` disables firmware update, flash programming, lockdown writes, calibration commands, and diagnostic interfaces. It corrects IRQ and DMA cleanup. It keeps device information interfaces read-only.
- `0007` adds the touchscreen pins, SPI controller, and supply references from the same Nura source. It applies these nodes to Bluejay. The kernel builds the touchscreen driver as a module. The RAM boot initramfs does not load this module.

The touchscreen patch is an experiment. Load it only after USB SSH and a
recovery timer are active. Do not load the original driver for a RAM test.
It can update touchscreen firmware during probe.

- `0008` uses the upstream MAX77759 fuel gauge driver in a read-only mode for RAM tests. It blocks regmap writes. It skips gauge initialization, configuration changes, and IRQ alert setup. It exposes only read-only properties. It returns an error if the gauge needs initialization.

Release `7.3-9` disables the touchscreen module. Build `11564432` failed
because Linux `7.3` has removed the legacy `linux/of_gpio.h` header.
The source patch stays separate from the battery test.

- `0009` converts the MAX77759 M5 cycle register from one-percent units to whole cycles. It uses the conversion in the Google `max1720x` driver. It does not recover a saved cycle-history offset.
- `0010` tests `0xf9fe0000` as the retained framebuffer address. The test bootloader passes `reserve-fimc=0xffffff90f9fe0000`. This is an address hypothesis for a RAM-only test. Keep the tested `7.3-9` images for recovery.

Release `7.3-10` passed the RAM boot, USB SSH, kernel RPM update, and
read-only gauge module reload tests. The physical panel still showed
the Google logo. The spec no longer applies `0010`. The patch stays as
a record of the failed framebuffer address test.

- `0011` reads the two-byte CNHS cycle-history cell at EEPROM offset `0x5a`. Google sets its high bit after the M5 register rolls over. The driver adds 655 cycles when that bit is set. The Device Tree marks the EEPROM read-only. The AT24 module supplies the NVMEM cell. [Google EEPROM source](https://android.googlesource.com/kernel/google-modules/bms/+/refs/heads/android-gs-bluejay-6.1-android16/google_eeprom.c)
- `0012` removes unset temperature limits and unverified alert values from the read-only gauge property list. It keeps battery measurements. It adds no charger control.
- `0013` saves the bootloader Device Tree before the Fedora handoff. It exposes `/sys/firmware/pixel6a_bootloader_fdt` for root reads. It removes RNG and KASLR seed properties from the saved copy. Use this file for RAM display tests.


- `0014` links the fuel gauge to the TCPM USB power supply. The live Fedora source reports `online=1`. This lets the upstream gauge status code use that supply. It does not configure the charger.
- `0015` ports the ST SPI touchscreen to managed GPIO descriptors. It uses standard `irq-gpios` and `reset-gpios` properties. It keeps the IRQ pin as an input. Raw reset operations keep the physical pin levels unchanged. Device Tree and IRQ setup errors now stop probe. Firmware write blocks remain active. Compilation and first probe passed on kernels 16 and 17.


- `0016` omits firmware table parsing in the ST RAM test. Bluejay has no such table. The firmware update and diagnostic paths are disabled, so the driver does not need it. Hardware GPIO and coordinate checks remain active.
- `0017` reads MAX77759 full capacity from `FullCAPNom` after five cycles. It uses `DesignCap` during the first five cycles. This matches the Google M5 reporting choice. It keeps the existing capacity units and does not write the gauge.


- `0018` guards ST debugfs cleanup when `FTS_DEBUG_FS` is disabled. Build `11564746` failed on the absent structure field. The patch keeps the debugfs interface disabled.

- `0019` adds the optional `pixel6a_display_handoff` module. The verified DPP0 shadow registers use `0xfac00000`, `1080x2400`, and BGRA8888. Readback contains Phosh. DECON0 stays at frame 5 while the TE counter advances. The module reads this setup by default. Set `enable=1` only for the RAM display test. It checks the board and display registers before it changes the hardware trigger enable and DECON mask bits. It restores those bits on removal or if no frame advances. It adds no panel firmware update, native panel driver, or brightness control.

- `0020` fixes ST class cleanup and class creation errors. The first probe passed on kernel `7.3-14`. Removal left `/class/touch` behind. Reload caused a kernel Oops when error cleanup used the failed class pointer. This patch destroys the class and checks the creation result. Kernel 16 passed removal and reload with Phosh stopped. No Oops appeared in that test. Physical touch remains unconfirmed.

- `0021` restores the two display trigger bits before restart and power off. Module removal already passed this restore test. Kernel restart does not remove modules, so a reboot notifier is required. The kernel `7.3-16` restart left the screen black and USB absent. Kernel 17 restart with the display active returned to GrapheneOS. This test also used PID 1 and a 30-second watchdog. It does not isolate the callback. The power-off request returned successfully; the panel became dark and USB remained absent for more than 90 seconds. Hardware power state was not measured independently.

- `0022` adds standard MAX77759 `charge_behaviour` control. It supports `auto` and `inhibit-charge`. Probe starts with charging inhibited. Buck mode `0x4` keeps the input power path active without charging. TCPM events retain that policy. The mode lock serializes policy and register updates. Current, voltage, JEITA, gauge, and calibration settings stay unchanged. Google defines this mode in [max77759_regs.h](https://android.googlesource.com/kernel/google-modules/bms/+/refs/heads/android-gs-bluejay-6.1-android16/max77759_regs.h). COPR build `11566708` and kernel 19 RAM boot passed. At 99%, the charger reports external power and `inhibit-charge`. The Fedora policy service passed. The 78–80% transition remains untested.

- `0023` adds the optional `pixel6a_tmu_monitor` module. It uses the upstream Linux 7.3 ACPM TMU read API. The [Google GS101 Device Tree](https://android.googlesource.com/kernel/devices/google/gs101/+/refs/tags/android-16.0.0_r0.9/dts/gs101.dtsi) defines IPC channel `9` and CPU sensor IDs `0`, `1`, and `2`. The module checks the Bluejay board and reads each sensor before it registers a tripless thermal zone. It has no automatic module alias, threshold, interrupt, calibration, or firmware control write. Kernel 21 passed manual load, removal, reload, and native service startup. Idle readings were about 38–43 degrees C. It supplies measurements, not thermal protection. A future native driver needs proper Device Tree bindings and tested cooling policy.

- `0024` reports the MAX77759 constant charge-voltage maximum in microvolts. The internal linear ranges use millivolts. Kernel 19 returned `4300` for a 4.3 V setting. The patch multiplies only a successful property result by 1000. It retains negative errors and makes no hardware setting change. COPR build `11566777` and kernel 21 readback passed with `4300000` microvolts.

- `0025` adds an experimental GS101 PCIe port 1 driver. It ports the PHY
  register sequence from Google commit
  `204078758737776959ecc85c527a00fd2cabb62f`. The driver uses Linux 7.3
  DesignWare, clock, GPIO, regulator, and PMU APIs. The Bluejay test node
  uses one lane at Gen1. The source omits automatic module loading. Use
  `modprobe pcie_gs101 enable=1` for the register read test. Remove it before
  `modprobe pcie_gs101 enable=1 train=1` for the link test. USB SSH and timed
  recovery must be active. This test has no suspend support. The binding
  is a local test interface. PCIe enumeration, BCM4389 support, firmware
  loading, and a Wi-Fi scan still need device tests.

The Google reference is
[GS101 PHY setup](https://android.googlesource.com/kernel/google-modules/soc/gs/+/204078758737776959ecc85c527a00fd2cabb62f/drivers/pci/controller/dwc/pcie-exynos-gs101-rc-cal.c).
The board resources come from Google's `gs101-pcie.dtsi` and
`gs101-common-wlan.dtsi` at tag `android-16.0.0_r0.9`. Linux 7.3 already
contains the HSI2 clock gates and PCIe pin definitions. The initial test
uses the dedicated MSI0 interrupt, SPI 510. The shared port interrupt
is SPI 509. No modem PCIe port is added.

- `0026` adds a BCM4389 C1 test entry to upstream brcmfmac. Google
  defines PCI ID `0x4441`, chip ID `0x4389`, and CA7 RAM base `0x200000`.
  The map accepts only revision 3, C1. Firmware protocol, scan, and
  association remain untested. Use the retained Bluejay firmware and
  regulatory files. Keep brcmfmac blacklisted for the first PCIe test.
- `0027` adds a disabled Bluejay APM USI1 UART node at `0x175b0000`,
  SPI 69, and the existing `uart16_bus` pins. It adds `brcm,bcm4389-bt`
  to the standard hci_bcm serdev match table. The manual
  `pixel6a_bt_test` module enables the USI parent through an OF changeset.
  Use `modprobe pixel6a_bt_test enable=1`, then `modprobe hci_uart` after
  USB SSH and timed recovery are ready. The first test uses 115200 baud.
  Keep the Device Tree change until reboot. The initial test module
  cannot be removed. No firmware, HCI controller, scan, or pairing test
  has passed yet. Bluetooth uses a physical UART, not AOC IPC.

Kernel 24 compiled in COPR build `11566876`. Kernel 25 is still a build
check. Source review found incorrect PCIe address and interrupt cell
counts in both candidates. Kernel 26 corrects them and checks the
compiled values. Use kernel 26 for the first hardware probe. No PCIe
probe ran on kernels 24 or 25. Kernel 21 remains installed.

Kernel 27 is the first radio hardware candidate. It uses the original
GS101 PHY isolation mask, bit 0 only. It prepares the PHY and controller
power and non-sticky resets before DesignWare setup. PLL and offset
calibration waits are bounded. It omits two writes absent from the pinned
GS101 controller sequence. Kernels 24 through 26 remain compile checks.
Kernel 27 passed the register test, Gen1 x1 link, and PCI enumeration.
Linux detected BCM4389 `14e4:4441`. Its firmware failed with shared RAM
address `0xffffffff`. Bluetooth created a UART and `hci0`, but its first
baud command timed out. No Wi-Fi or Bluetooth scan passed.

- `0028` uses the pinned BCM4389 SYSMEM RAM bank fields and skips ROM
  banks. It checks RAM bounds and the first firmware word readback.
  It sets the BAR1 window to zero for firmware download. Other chips
  keep their existing sizing path. Device tests remain pending.
- `0029` uses the existing `no_early_set_baudrate` option for BCM4389.
  Kernel 27 timed out on command `0xfc18` before HCI reset. The first
  UART speed remains 115200 baud. Device tests remain pending.

Controller source: https://android.googlesource.com/kernel/gs/+/993d11ecb15948d2af1bbf1414e73ba00343d57b/drivers/pci/controller/dwc/pcie-exynos-rc.c

- `0030` adds a manual Bluejay NFC bus and direct Linux NCI transport.
  The Pixel ST21NFC firmware uses three-byte NCI headers without NDLC.
  The driver uses the verified USI7 bus, reset and IRQ GPIOs, and PMU
  clock-pad bit 0. Close restores the saved clock bit. It adds no firmware
  download or secure-element command. The manual bus module keeps the
  Device Tree change until reboot. Source patches apply without fuzz.
  The compiled Device Tree keeps USI7 disabled and checks its NFC address
  and IRQ shape. Clock source setup and hardware tests remain pending.

NFC source: https://android.googlesource.com/kernel/google-modules/nfc/+/bc086de230162e9fc77bd59f9791d30d7f2c9e47/st21nfc.c

NFC board source: https://android.googlesource.com/kernel/devices/google/gs101/+/refs/tags/android-16.0.0_r0.9/dts/gs101-whitefin-nfc.dtsi

- `0031` checks the mapped memory limit before a Wi-Fi failure dump.
  Kernel 28 found RAM base `0x200000` and size `0x2a0000`, beyond its
  `0x400000` PCI aperture. The firmware bounds check stopped the load.
  The debug dump still crossed the aperture and caused an Oops.
  This patch returns `EOVERFLOW` before that read. A windowed-memory
  port is still required for firmware load and later shared RAM access.

- `0032` selects bounded BCM4389 BAR1 windows. One lock protects window
  selection and each RAM access. Bulk copies use at most four KiB per
  lock. Firmware, NVRAM, shared rings, and failure dumps use the same
  helpers. Firmware first and last word readback must pass. The
  `pixel6a-wifi` spec uses this patch against kernel 31 development files.
  The full kernel spec does not use it yet. Firmware upload, readback,
  and startup passed on kernel 31. No Wi-Fi scan has passed.

Window source: https://android.googlesource.com/kernel/google-modules/wlan/bcmdhd/bcm4389/+/de86f6ec77fd3ea86aba02b8c045a4f9fac69732/dhd_pcie.c

- `0033` requests BCM4389 ARM backplane power before enumeration. After
  reset, it requests the five chip domains and checks status with a
  100 ms limit. It sets and verifies CA7 coherent BAR access. This manual
  candidate keeps power requested until chip reset. Runtime power
  management remains pending. Firmware core reset and AXI faults from
  the first driver-only test are the reason for this candidate. Release 2
  passed all five domains and all three radio sections on the phone.
  The earlier reset fault is gone. Firmware then trapped on a host message.
- `0034` checks reset work initialization before cancellation. Firmware
  setup can fail before `brcmf_bus_started` initializes that work item.
  The existing schedule path uses the same guard. This prevents the
  cleanup warning seen after the kernel 31 Wi-Fi firmware test. Release 2
  passed this cleanup without the warning.

- `0035` sets the BCM4389 H2D message epoch. Each submission ring starts
  at one and advances modulo 253. It uses the fourth message header byte.
  Other chips keep the existing behavior. Host tests check sequence wrap
  and separate rings. Device tests remain pending.
- `0036` reserves sixteen receive packet IDs for event and IOCTL response
  buffers. BCM4389 data buffers use at most 1008 of the 1024 IDs. Smaller
  firmware limits and other chips remain unchanged. It records shared
  protocol flags and buffer limits. Device tests remain pending.

Epoch source: https://android.googlesource.com/kernel/google-modules/wlan/bcmdhd/bcm4389/+/de86f6ec77fd3ea86aba02b8c045a4f9fac69732/dhd_msgbuf.c

Header source: https://android.googlesource.com/kernel/google-modules/wlan/bcmdhd/bcm4389/+/de86f6ec77fd3ea86aba02b8c045a4f9fac69732/include/bcmmsgbuf.h

- `0037` copies the detected PCIe chip ID and revision into the bus
  fields. The existing probe uses an unset `coreid` field. This prevents
  the BCM4389 message epoch and buffer limits from running. The host
  regression test rejects the old initialization. Release 4 passed
  Wi-Fi interface creation and 2.4 GHz and 5 GHz scanning on Bluejay.

- `0038` reserves another sixteen receive packet IDs for in-flight
  control completions. The event and query paths free the old ID after
  replacement buffers are posted. BCM4389 data buffers now use at most
  992 of 1024 IDs. Host tests check the full reserve, smaller limits,
  and other chips. It also logs rejected firmware command IDs and status.
  Command payloads and network credentials stay out of that log.
  Release 4 failed association with `BRCMF_C_SET_SSID` error `-52` and
  many packet ID allocation warnings. Release 5 device tests are pending.

- `0039` converts BCM4389 join requests to the Google extended join v1
  layout. Release 5 cold boot passed scanning without packet ID warnings.
  Firmware rejected the old join message with `BADSSIDLEN` and the
  fallback with `BUFTOOSHORT`. The new layout adds the header and the
  association fields from the pinned Google definition. It keeps the
  reference's zero header fields. The host test checks exact offsets,
  message length, zero or one channel, allocation failure, and other chips.
  Release 6 COPR, association, DHCP, and ping passed. A large transfer
  stalled. Stable data transfer remains pending.

- `0040` sets the BCM4389 H2D common header phase bit. The pinned Google
  driver toggles this bit at the first ring slot, including initial use.
  Each ring keeps its own phase. The test checks three 512-slot cycles,
  separate rings, other header flags, and other chips. Release 7 tests
  this missing protocol handling. It does not prove the cause of the
  release 6 transfer stall. COPR and device results remain pending.

- `0041` extends the existing debugfs ring report with BCM4389 receive
  buffer counts, epoch, phase, and outstanding transmit counts. It reads
  host state only. It does not copy packet data or firmware memory.
  Release 8 explicitly keeps the upstream debug build option. The base
  kernel configuration already enables that option.
  This is a diagnostic change. A large-transfer fix is still pending.

- `0042` uses the existing TCM ring index path for BCM4389 only. Release 8
  filled the transmit ring while its completion count stayed almost
  unchanged. This test separates DMA index handling from the packet
  protocol. It keeps both advertised DMA index sizes for other chips.
  The production helper test checks all flag combinations. No protocol
  version or firmware memory layout is changed.

- `0043` writes the BCM4389 version 7 host capability field at the pinned
  Google ABI offset. It advertises the active version, existing H2D phase
  handling, and no out-of-band device wake. Other chips and versions
  receive no write. The TCM test still stalled, so this candidate restores
  advertised DMA indices. It does not enable extended packet formats or
  host-ready signaling. The production test checks all version values,
  the exact field offset, and the capability bits. Hardware is pending.

- `0044` initializes the complete BCM4389 flow creation request. A reused
  control slot can retain an IOCTL address at traffic class, priority,
  and interrupt vector offsets. It can also retain interface flags.
  The candidate logs old numeric fields and clears the message before
  setting the required fields. Other chips keep their existing behavior.
  Release 11 excludes `0042` and `0043`. The TCM test still stalled, and
  the host capability test failed at firmware start. These two files
  remain as test records. Hardware validation for `0044` is pending.

- `0045` provides the BCM4389 version 7 host trap DMA buffer before
  advertising version 7. The pinned Google ABI uses offsets 84 and 88
  and a 4096-byte trap buffer. It does not set phase, wake, extended trap,
  or host-ready capability flags. It skips legacy ring update fields,
  which are SCB fields in version 7. Other chips and versions keep their
  existing path. Allocation failure and removal free the new buffer.
  The production helper test checks exact offsets, size, all version
  values, and other chips. Release 12 passed its signed build and update.
  Firmware trapped before scan. Release 13 excludes this patch.

- `0046` requests `bus:fr_phase_nibble` during BCM4389 firmware setup.
  The pinned Google startup code enables this mode. Its transmit rings
  use phases `0xa0` and `0x50`. The common rings keep their phase bit.
  The Google transmit path does not advance a common ring epoch. This
  candidate sets that transmit byte to zero. If the firmware rejects
  the mode request, the transmit ring keeps its phase bit. Production
  helper tests check three ring cycles, common rings, the fallback,
  transmit epochs, packet IDs, and other chips. Release 13 passed its
  signed build and update, scan, association, DHCP, direct IP HTTP, and
  ping. The transfer still stopped after 632 KiB. The firmware accepted
  the phase mode. It did not fix the full transmit ring.

- `0047` uses the pinned Google host-ready DoorBell1 value `0x12345678`
  for BCM4389. Fedora writes `1` through the same existing path. Keep
  the existing firmware support guard and call order. Other chips keep
  `1`. No host capability or protocol version changes. Production
  tests check the BCM4389 value and other chips. Hardware is pending.

- `0048` supplies the required BCM4389 version 7 host-ready capability.
  The retained firmware map places the earlier caller at `0x23053b` in
  `pciedev_init_sharedbufs_hostcap_rev7`. Its check at `0x23049e` tests
  host-ready bit `0x400` and enters the die path when it is absent.
  Releases 10 and 12 omitted this bit. Release 15 uses capability value
  `0x1507`: version 7, phase, host ready, and no OOB wake. It requires
  the firmware host-ready support flag. It restores `0045` with this
  capability fix. No in-band wake, IDMA, SCB, extended trap, or offload
  capability is advertised. Tests check offsets, buffer size, all
  versions, unsupported firmware, and other chips. Hardware is pending.

- `0049` selects legacy BCM4389 doorbells `0x140` and `0x144`, with the
  Google value `0x12345678`. The Google submission helper selects the
  legacy bank when DAR is not active. Its host-ready helper always
  uses the legacy register. Fedora uses the newer `0xa20` and `0xa24`
  bank for this PCIe core. Keep the interrupt register setup and all
  other chips unchanged. Release 15 passed its signed build and update.
  The first command timed out. Its private dump has no CPU trap record
  and retains capability `0x1507`. Fedora reports a crash on any setup
  failure. Tests check both doorbells and other chips. Hardware is pending.

Release 16 passed public SCM build `11567615` and the signed update.
PCIe passed. The first firmware command timed out before scan.
Release 17 excludes patches `0045` and `0048`. It keeps patches `0047`
and `0049` to test the legacy doorbells against the working start path.
No IP test passed in release 16. USB SSH and Phosh stayed active.

Release 17 passed public SCM build `11567642`, all three source tests,
the signed update, PCIe, scan, association, DHCP, direct IP HTTP 403,
and ping. Its transfer stopped after 56 KiB. The next HTTP request
failed. The legacy doorbells did not fix data transfer.

- `0050` tests host IPC version 6 with matching TX and RX completion
  sizes. The Google start code selects the active version from host
  capabilities. Version 7 uses sizes 24 and 40. Earlier versions use
  sizes 16 and 32. The existing Fedora path did not advertise a host
  version. Release 18 retains `0045` for the trap buffer and correct
  shared fields. It excludes `0048` and `0049`. It advertises no OOB
  wake, but no phase validation or host-ready gating. Other chips keep
  their existing version and sizes. Source tests cover all versions
  and other chips. Hardware validation remains pending.

Release 18 passed public SCM build `11567647`, all three source tests,
and the signed native update. PCIe passed. The first firmware command
timed out before scan. No IP or website test passed. USB SSH and Phosh
stayed active. The explicit version 6 test did not fix firmware start.

- `0051` preserves BCM4389 version 7 SCB address and size fields at
  offsets 64 to 76. The legacy ring update buffer writes those fields.
  Release 19 isolates this difference without host version or capability
  changes. It keeps scratch memory, ring sizes, and existing doorbells.
  Other chips retain the legacy path. Tests cover all versions and
  other chips. Hardware validation is pending.

Release 19 passed public build `11567698`, all three source tests,
the project signature check, and the native update. PCIe, scan,
association, DHCP, default Wi-Fi route, IP HTTP 403, and Google HTTPS
200 passed. Both web requests used the phone Wi-Fi source address.
The later laptop ping failed before bulk transfer. IP HTTP then failed.
The SCB field change did not fix the traffic fault. USB SSH stayed active.

Release 19 repeated Internet requests after a clean RAM boot. Initial
IP HTTP 403 and Google HTTPS 200 passed. The second IP HTTP request
failed after five seconds. No laptop peer ping or Wi-Fi SSH transfer
ran. The fault also affects repeated Internet requests.

- `0052` signals BCM4389 host ready after common ring setup and before
  receive buffer posts. The Google driver defaults `hostrdy_after_init`
  to true. It always uses legacy DoorBell1 `0x144`. The candidate
  restores the version 7 shared fields and capabilities from `0045`
  and `0048`. Device IRQs stay masked until bus preinit. The initial
  ready signal is sent once. Normal doorbell registers and other chips
  stay unchanged. Existing resume signals remain. Source tests check
  setup order, masked IRQs, both doorbell cases, versions, and other
  chips. Hardware validation is pending.


Release 20 passed public SCM build `11567720`, all three source tests,
signatures, the native update, and PCIe. The first firmware command
still timed out. No scan or IP test passed. USB SSH and Phosh stayed
active. Moving the ready signal did not fix firmware start.

- `0053` excludes receive packet ID zero for BCM4389. The pinned Google
  driver reserves zero as invalid. The Fedora allocator can return zero
  when it wraps. Data, event, and IOCTL receive buffers share this pool.
  Leave the excluded slot free for safe cleanup. Count it in the bounded
  search and reserve one extra ID. Transmit wire IDs already start at
  one. Keep their allocation and other chips unchanged. Source tests
  cover all receive indices and buffer limits. Hardware is pending.

Release 21 uses patches `0046`, `0047`, `0051`, and `0053`. It excludes
`0045`, `0048`, `0049`, `0050`, and `0052`. This returns to the release
19 start path and isolates the receive packet ID test. The kernel,
Device Tree, root file system, and boot images stay unchanged.


Release 21 passed public SCM build `11567739`, all three source tests,
project signatures, native update, PCIe, scan, association, and DHCP.
The default route used `wlp1s0` through the access point. IP HTTP returned
403 and Google HTTPS returned 200. Both used phone source `192.168.1.155`.
The second IP request timed out. No laptop peer traffic ran. Excluding
packet ID zero did not fix repeated Internet traffic. USB SSH and Phosh
stayed active. The RX and TX ring counters in `msgbuf_stats` are cached.
They do not prove the current firmware index. A five-second firmware
console capture showed ongoing event records, with no new trap text.
The debug settings were restored. Stable browser use remains pending.


- `0054` orders BCM4389 coherent DMA index access. It uses `READ_ONCE`,
  `WRITE_ONCE`, `dma_rmb`, and `dma_mb`. Firmware can poll an index
  before a doorbell. Complete host ring reads and writes before index
  publication. Read DMA ring contents after the producer index. Barriers
  apply to BCM4389 only. A production test records memory operation order
  and checks each aligned index offset and other chip behavior.
  The `pcie_ring_indices` debug file reads current numeric firmware
  indices. It does not change cached ring pointers or include payloads.
  The report is a snapshot. Firmware can change indices during the read.
  Hardware validation remains pending.


Release 22 passed public SCM build `11567749`, all four source tests,
project signatures, the native update, PCIe, scan, association, DHCP,
and the default route. The first IP HTTP request returned 403. Google
HTTPS returned 200. Both used the phone Wi-Fi source address. The second
IP request timed out without laptop peer traffic. DMA index ordering
did not fix repeated traffic. USB SSH and Phosh stayed active.

The new index report passed its native test. Firmware consumed receive
posts through wrap. Receive and control completion indices matched host
indices. The transmit completion index stayed at three. The flow consumer
index stayed at two as its producer index advanced to 132. This narrows
the fault to transmit completion and flow progress. Cached receive index
1023 did not show a receive ring stall. The current index was 95.
Disabling Wi-Fi power saving after the fault passed, but IP HTTP still
failed. A clean test with power saving disabled before traffic is next.
