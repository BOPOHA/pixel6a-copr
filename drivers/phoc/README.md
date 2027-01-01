# Phoc output shield correction

Phoc 0.57.0 can abort when wlroots removes an output during the shield
animation. The shield releases its rectangle before animation disposal
emits the done signal. The callback then uses the released rectangle.

Stop the animation before releasing the output and render objects.
An output that has already been released has also released its frame
callbacks. Do not remove a frame callback through a cleared weak pointer.

The headless test removes an output with a ten-second shield animation.
The original source fails. The corrected source passes on Pixel 6a.
Timed-animation and property-easer tests also pass. Keep the Fedora
Xwayland test corrections and the upstream license files.

A local binary runs on the phone. A thirty-second RTC sleep test passes. Phoc stays active, Wi-Fi returns,
and all six local domains restore. Front and main cameras each return
three buffers after wake. Signed COPR build remains pending. No power saving is assigned to this fix.
