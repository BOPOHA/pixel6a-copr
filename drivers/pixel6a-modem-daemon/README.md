# Exynos modem channel daemon

Build `akita-hwe/exynos-modem`, commit
`7a9e22bac7500766e0b74aa0e18bba03fd4413e8`, with Fedora Rust sources.
COPR runs the upstream RFS and GEMS tests. The local path test rejects
parent-directory components and backslashes in CP file requests.

Use `--boot-dev none` on Bluejay. The upstream boot path is for S5300.
The separate `pixel6a-modem` boot client uses the S5123 SPI procedure.
Start the RFS and OEM readers before CP firmware reaches normal mode.
Use the CP interface node names from the active kernel.

Factory partitions stay read-only. Use a private test state directory
and umask `0077`. CP file writes go to that directory. Keep carrier and
UE capability files on the phone. Do not put these files in Git or COPR.
The test package has no automatic startup service.
