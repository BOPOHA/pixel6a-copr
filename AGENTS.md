# Driver package names

When you change a package under `drivers/`, remove `kernel51` from its package name.
Update the package directory, spec file name, and RPM `Name` together.
Use device and function names for new packages.

A change can also require a clearer package name or a merge with a related package.
Keep the package set small and its dependencies clear.
Update dependent RPM requirements and COPR entries when a package name changes.
Use `Provides` and `Obsoletes` when an RPM upgrade needs them.
Keep exact kernel ABI requirements for modules that need them.
