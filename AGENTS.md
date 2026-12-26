# Driver package names

Use stable device and function names for packages under `drivers/`.
Do not put a kernel generation in a package name.
Keep the directory, spec file name, RPM `Name`, and COPR entry in agreement.

Keep packages small and dependencies clear.
Use `Provides` and `Obsoletes` when an RPM upgrade needs a name change.
Keep exact kernel ABI requirements for external modules.
Rebuild all external modules after a kernel ABI change.
