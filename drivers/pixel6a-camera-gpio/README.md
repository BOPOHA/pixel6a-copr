# Checked camera GPIO interface

Source pin: `6128a6d38e88848ea4b3d9ce2ece221c9b46de50`.
Source file: `drivers/gpio/gpio-s2mpg11.c`.
Patch 0001 preserves the original GPL-2.0-only source.
Patch 0002 matches only the checked S2MPG11 MFD child.
Patch 0003 reads state before registration and checks unchanged output
and direction afterward. Default enable is false.

The native stable kernel test passes read-only binding, six-line registration,
unchanged output and direction, and removal. It uses GPIO character
chip information without a line request. Camera supplies stay off.
This result does not prove sensor operation or capture.

Use public COPR SCM builds. Do not build a host source RPM.

Exact stable kernel build metadata replaces stable kernel. Imported driver
patches stay byte-identical. stable kernel hardware tests remain pending.
