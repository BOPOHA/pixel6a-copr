# Samsung SIT protocol library

Build the public SIT and AIMS codecs and their C interface from
`akita-hwe/exynos-modem`, commit
`7a9e22bac7500766e0b74aa0e18bba03fd4413e8`.
The Samsung SIT ModemManager port uses this library.

Fedora supplies the Rust compiler and available Rust source dependencies.
Fedora does not supply `binrw` 0.15.1, `binrw_derive` 0.15.1, or `array-init` 2.1.0.
The spec uses
these three public MIT source archives from crates.io. The package declares
all three bundled crates. COPR runs the upstream codec tests.

This package does not start the modem. It has no firmware, calibration,
subscriber records, or startup service. Hardware tests remain separate.

The crates.io binrw archives omit the license file. `BINRW-LICENSE`
comes from the public `jam1garner/binrw` tag `v0.15.1`, source commit
`27e35354f1c85d6aa47fb3ff1a1d3a493bd92e89`. The text stays unchanged.

Release 2 accepts the S5123 SIM card block without final padding. Its live
SIM status test passed. Release 3 also accepts the standard 15-byte flat
SIM file record. The phone returned valid metadata for EF_IMSI with
status `9000`. File identity reads and carrier selection still need tests.
The tests use synthetic fields. No subscriber data is included.
