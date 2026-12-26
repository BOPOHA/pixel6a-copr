# GDK suspend fix for Pixel 6a

Phosh can commit a Wayland surface during resize before Cairo attaches a
new buffer. Phoc rejects the commit if the old buffer dimensions do not
match the new scale. The patch sends the new scale when Cairo attaches its
buffer. EGL still receives the scale during resize.

The RPM requires `kernel-pixel6a-uname-r = 7.3.0-pixel6a.fc45.aarch64`.
The Phosh launcher checks the running kernel and Fedora GTK release. It
loads the private GDK library on the tested pair. It stops with a clear
message on a mismatch or a missing library. The RPM puts the library in its
own directory and requires `gtk3 = 3.24.52-7.fc45`. DNF keeps this tested
GTK release. Check and rebuild the private library before changing GTK.

The system service sets `SuspendState=freeze` on the tested running kernel.
Systemd uses its default user-session freeze behavior. The Phosh launcher
accepts additional arguments in `PIXEL6A_PHOSH_ARGS`. The default argument
list is empty.

The spec checks the GNOME GTK archive with SHA256. It applies the two
patches from Fedora `gtk3-3.24.52-7.fc45` and the Wayland scale patch.
The GTK library uses its original LGPL license. The package scripts and
settings use MIT.

Release `3.24.52-5` adds the exact GTK requirement and strict launcher checks.
Local launcher and install checks passed. The install checks used test
library files. COPR build `11598551` then compiled GTK for aarch64.
On 26 December 2026, the phone booted the new image. Phosh started and
mapped the private GDK library. Full suspend remains open.

Earlier COPR build `11585958` supplied version `3.24.52-3.fc45` for aarch64.

## Manual suspend test

On 26 December 2026, one manual `freeze` (`s2idle`) cycle completed.
The second attempt failed in the Wi-Fi PCI suspend callback because a
wake lock was held. Phosh stayed active after both attempts.
Wi-Fi also reported a firmware crash after the first resume.
Full suspend and resume remain open. Deep suspend was not tested.
Keep automatic suspend disabled until repeated tests pass.
