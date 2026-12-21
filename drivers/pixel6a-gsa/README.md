# Google GSA transport

Patch 70 imports Google GSA at
`204078758737776959ecc85c527a00fd2cabb62f`.
Patch 71 updates Linux 7.3 APIs and external build paths.

Build for exact kernel 33 and Trusty release 4. Keep the authenticated
mailbox load and Trusty HWMGR protocol unchanged. AOC firmware stays
private. Signed public build `11568089` and native kernel 33 tests pass
authenticated AOC firmware load and Trusty HWMGR transport.

Source: https://android.googlesource.com/kernel/google-modules/gsa/+/204078758737776959ecc85c527a00fd2cabb62f/

Specs use MIT. Imported kernel code keeps its license headers.
