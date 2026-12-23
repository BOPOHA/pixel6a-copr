# GDK suspend fix for Pixel 6a

Phosh can commit a Wayland surface during resize before Cairo attaches a
new buffer. Phoc rejects the commit if the old buffer dimensions do not
match the new scale. The patch sends the new scale when Cairo attaches its
buffer. EGL still receives the scale during resize.

The RPM requires `kernel-pixel6a-uname-r = 7.3.0-pixel6a.51.fc45.aarch64`.
The Phosh launcher checks the running kernel and Fedora GTK release. It
loads the private GDK library on the tested pair. On a different pair,
Phosh uses Fedora GDK. The RPM puts the library in its own directory.
DNF can update Fedora GTK 3 independently.

The system service sets `SuspendState=freeze` on the tested running kernel.
Systemd uses its default user-session freeze behavior. The Phosh launcher
accepts additional arguments in `PIXEL6A_PHOSH_ARGS`. The default argument
list is empty.

The spec checks the GNOME GTK archive with SHA256. It applies the two
patches from Fedora `gtk3-3.24.52-7.fc45` and the Wayland scale patch.
The GTK library uses its original LGPL license. The package scripts and
settings use MIT.

COPR build `11585958` supplies version `3.24.52-3.fc45` for aarch64.
