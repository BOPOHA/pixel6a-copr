# GS101 DSIM CAL preparation

This exact kernel 37 package contains the original GS101 DSIM register
library and Google secure-call interface. It adds no hardware node,
probe, or automatic startup service. Keep simpledrm and kernel 33 recovery.

Patch 90 imports these public sources. Original license headers stay exact.

| Source | Commit | Files |
| --- | --- | --- |
| Samsung display | `2606e7143f21c4ff9be51d94922c1106a3aec071` | DSIM CAL, panel types, register header, and the original DPU dump function. |
| Google SoC modules | `204078758737776959ecc85c527a00fd2cabb62f` | `exynos-pd_el3.c` and `exynos-el3_mon.h`. |
| Google GS kernel | `af03195582e97014b27c7163fd8e5860a74acdbc` | `exynos-smc.h`. |

Patch 91 adds external Kbuild and module metadata. Native compilation,
full module linking, and two unbound load and removal rounds pass with
exact kernel 37 files. The unbound test calls no register function.
No display power, clock, DSI transfer, or visible output test passes yet.

Build through public COPR SCM. Do not make a host source RPM.
Keep source checks and raw device logs in the private notebook.
