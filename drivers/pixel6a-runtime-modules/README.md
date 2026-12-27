# Pixel 6a runtime modules

Build the missing hardware node modules from source for exact stable kernel.
Use public COPR SCM. Do not copy the private `.ko` files into an image.
The module sources keep their GPL-2.0-only headers. The GPU shader check
keeps its MIT header.

Sources come from `pixel6a-private/device/native/` and `device/modules/`.
The display and GPU Device Tree sources come from the checked stable kernel
integration inputs. Thermal and GSA Device Tree values were recovered
from the checked stable kernel overlay payloads. The new C loaders require
Bluejay and explicit `enable=1`. They refuse duplicate hardware nodes.
Active hardware overlays stay loaded until restart.

| Module | Function |
| --- | --- |
| `pixel6a_thermal_node` | Three CPU zones, stock temperature reads, and CPU cooling maps. |
| `pixel6a_gsa_node` | GSA, authenticated AOC load, and mailbox nodes. |
| `pixel6a_speaker_dsp` | Protected DSP setup before factory calibration. |
| `pixel6a-bt-baud-probe` | Checked Bluetooth UART speed of 921600 baud. |
| `display-dsi-node` | Checked native DECON, DSI, and panel nodes. |
| `display-dsi-read` | Panel power and brightness readback. |
| `gpu-node` | Mali-G78 at the tested fixed 151 MHz rate. |

The runtime must check live display and GPU phandles before it loads these
overlays. The overlays use exported Device Tree symbols. The kernel resolves each
reference when it applies the overlay. Phandle numbers can change between
kernel builds. Do not load the overlays without the runtime checks.

Thermal values retain 90 C BIG and MID passive trips, 95 C LITTLE passive
trip, and 115 C hot and critical trips. The CPU guard must keep the tested
caps and select minimum frequency for invalid data. Full stock limits
remain disabled.

Source records:

- Pixel 6 port: `6128a6d38e88848ea4b3d9ce2ece221c9b46de50`.
- GS101 board: Android tag `android-16.0.0_r0.9`.
- GSA: `204078758737776959ecc85c527a00fd2cabb62f`.
- AOC: `ac69293d11343b47f0b2b758b0df9f936360dbd4`.
- Amplifiers: `33976d763bc0ace11603e7ecb207fc2b6e3f2608`.

Keep authentication, factory calibration, speaker protection, and all
thermal checks. Load AOC firmware only once per boot. Use bounded RAM
tests before enabling each hardware service on a new image.
