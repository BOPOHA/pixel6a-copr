# Mali-G78 on stable kernel

Signed Panfrost and private Mesa pass shader checks and normal desktop
startup at fixed 151 MHz. The bus rate is 302 MHz.
The first three model and board patches stay byte-identical.

Release 2 adds a separate read-only helper. It reads the stock ACPM GPU
sensor on channel 9, sensor ID 3, and both ACPM GPU clock rates.
The exact native stable kernel test reports 59 to 60 C during a combined CPU,
Wi-Fi, and GPU load. Five sensor samples, clock checks, and removal pass.
It changes no firmware threshold, interrupt, rail, calibration, or rate.
The module requires enable=1. The package enables no hardware node.

Stock GS101 source: f87212fc996b154b017736e5cd5497a943b82166.
The GPU table Git blob is 23a887b0bf7073ef9fef72535f9961bc6402d046.
The thermal Device Tree Git blob is e022615ae76f281711017b465e5337dda2bd0f21.
Git blob and SHA256 source checks pass in the private test record.

Dynamic clocks, full GPU thermal control, power transitions, and suspend
remain incomplete. Keep the tested fixed point and timed recovery.

## Repeated render checks, 29 December 2026

Twenty signed Mesa shader checks pass on kernel 16. Each check runs three
offscreen shader and pixel tests. The GPU remains at 151 MHz and the
desktop stays active. This test makes no clock, voltage, or threshold
change. Dynamic rates and full GPU power control remain incomplete.
