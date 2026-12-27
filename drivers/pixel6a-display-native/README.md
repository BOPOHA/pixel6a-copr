# Native GS101 display preparation

This package builds DRM, SysMMU v8, and the standard Bluejay panel port
for exact stable kernel. It adds no hardware node or startup service.
Use cold RAM boot and Keep a tested recovery image.

The original GS101 source is pinned to Rocho-EL-Locho/linux-gs101
commit 6128a6d38e88848ea4b3d9ce2ece221c9b46de50. Patch 97 imports the DRM
files, SysMMU v8 files, and public headers into a separate source path.
It does not replace the kernel PMU or CPU idle implementation.

Patch 98 removes Pixel 6 panel commands and Android idle calls. CPU idle
is disabled in stable kernel. The build rejects later CPU idle configurations
until protection is qualified. The display stays at 60 Hz. Power, DECON,
and DSIM keep switches are enabled and read-only for initial tests.

Google Bluejay commit 4dfaec9d2702c67a33093e2bf8cab0c9dd9db075 supplies
the 684 Mbps clock, PLL values, panel commands, and DSC data. Google
Samsung display commit 2606e7143f21c4ff9be51d94922c1106a3aec071 supplies
the PHY timing table. The 690 Mbps row applies to the 684 Mbps request.
Stock bootloader readback confirms the PLL, TE, and underrun values.

Patch 99 imports the original Bluejay panel. Patch 100 uses the standard
DRM API and checks the active panel before handover. The optional
google,bootloader-initialized property requires the enabled 3.025 V
supply and an asserted reset signal. The first enable reads DCS power
state and brightness. It keeps the existing panel state. A later full
panel initialization uses the original Google command and DSC data.

Native object compilation and module linking pass. Four RPM patches
replay and all 34 source files match the native build tree. Hardware
binding, DSI transfers, visible output, and brightness remain untested.
The DRM and SysMMU reference modules have no module exit. After a load
test, use a cold RAM reboot. Do not force module removal.

Build with public COPR SCM. Do not build a host source RPM.
Firmware, calibration, raw device logs, and network identities stay private.

Patch 101 adds staged DSI probing. The default dsi_probe_only=1 keeps
the DRM master disabled. The DSI host holds the supplied display clocks.
Probe requires both active power domains and an active PHY. It reads
isolation state and does not change it. Full display handover needs an
explicit dsi_probe_only=0 and complete hardware prerequisites.
Native staged mode compilation and linking pass. Hardware remains open.

Exact stable kernel build metadata replaces stable kernel. Imported driver
patches stay byte-identical. stable kernel hardware tests remain pending.

## SysMMU identity mode

Release 2 corrects the read-only resume check. With no translation client,
the driver leaves hardware unchanged. CTRL can remain zero from the
bootloader. This value is accepted only when VERSION is `0x80200001`.
Warnings remain active for translation clients and inaccessible hardware.
The change writes no register and enables no translation.

Signed build [11602906](https://copr.fedorainfracloud.org/coprs/build/11602906)
passed. C checks use the actual function. They check identity mode,
translation mode, missing hardware access, and disabled diagnostics.
Device validation remains required.
