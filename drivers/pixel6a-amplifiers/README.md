# Google CS35L41 amplifier RPM

Build for exact kernel `7.3.0-pixel6a.33.fc45.aarch64`.

| Patch | Source or change |
| --- | --- |
| 76 | Google amplifiers `33976d763bc0ace11603e7ecb207fc2b6e3f2608`. |
| 77 | Linux 7.3 ASoC APIs and guards for unavailable compressed buffers. |

Native and signed tests bind both CS35L41 revision B2 amplifiers. Both protection
firmware loads and factory calibration readback checks pass. Both speaker
DAPM paths power on during a digital silence test. The 250 ms PCM test
uses volume 1, amplifier gain 0, and digital volume 1. Sound quality needs
an awake user check. Higher volume and suspend remain untested.

Do not include firmware or factory calibration in Git or this RPM.
Use retained stock inputs. Do not bypass speaker protection.

Source:
https://android.googlesource.com/kernel/google-modules/amplifiers/+/33976d763bc0ace11603e7ecb207fc2b6e3f2608/

Night tests must block stored ALSA volume restore. Masking alsa-state
alone is insufficient. The direct udev restore rule can restore volume
750 after card registration. Disable that rule for the test boot, mask
the restore services, wait for udev, and verify PCM volume 1 and both
outputs off. A real signed module reload passes these checks.
