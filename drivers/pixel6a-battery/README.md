# Bluejay battery gauge initialization for stable kernel

Google BMS source commit: `183509aff980610401869deca9f6ce8836980fe7`.
Source: https://android.googlesource.com/kernel/google-modules/bms/
Board tag: `android-16.0.0_r0.9`.
Board source: https://android.googlesource.com/kernel/devices/google/bluejay/

Patch 1 imports `max_m5_reg.h`, reference `max_m5.c`, `max_m5.h`, `maxfg_common.h`, and the exact stock
`gs101-bluejay-battery-data.dtsi`. Original license headers remain unchanged.
Board Git blob: `5f767c9c89a6b2750defdcc278dee26fa38ed3ec`.
Board SHA256: `e157c841e7138bb5a169ed07f67f7cc6db62b53cc5036fbc36a7117e2a054e12`.

Patch 2 adds a guarded one-shot module and the two published stock models.
It follows the M5 model load and parameter sequence in the pinned source.
The model header is generated from the board file. There are 48 model
words and 28 parameters per model. No private calibration values appear
in the source. EEPROM identity and learned state are read at runtime.

Default module loading only reads voltage, temperature, and reset state.
Explicit `apply=1` requires Bluejay, M5, an unbound reporting driver,
charge inhibit, a known battery identity, and valid learned CRC.
Model writes, readback, lock checks, parameter restore, and model loading
must pass before the reset flag is cleared. EEPROM and charger registers
are never written. Unknown models and invalid saved state stop the helper.
The module is blocked from automatic loading. Use guarded startup.

## Native hardware result

Exact stable kernel build and timed initialization pass on 21 December 2026.
The learned state is restored. Model readback and locks pass. The reset
flag clears only after these checks. The read-only reporting driver binds.
Battery reports 100 percent, 4.30 V, about 30.4 C, and health Good.
EEPROM SHA256 is unchanged. The helper unloads. The 80 percent policy
keeps charge inhibit. The CPU guard returns to tested adaptive limits.

SOC validation uses `reg_to_percentage()` from `maxfg_common.h`.
Its integer conversion is `val >> 8`. The first test incorrectly rejected
fractional SOC above 100.00 percent. The final check follows Google.
No stock Android image or partition flash is used for this repair.

## Cold startup correction in release 2

Physical cold startup failed in release 1 before USB power was online.
The helper incorrectly required ONLINE=1. The current boot is recovered
with the same signed helper after USB becomes online. Stock model load,
learned-state restore, unchanged EEPROM, reporting, and charge inhibit pass.

Patch 3 removes the external USB power requirement. The pinned stock M5
model loader has no such requirement. Battery voltage, temperature,
identity, saved-state CRC, charge inhibit, model contents, locks, and load
checks remain required. The helper never enables charging. This permits
protected initialization when the phone starts on battery power.
Physical cold startup qualification remains open until the corrected
package and automatic service pass a new physical power-on test.
