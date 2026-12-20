# Kernel patches

The spec applies the patches in order on upstream Linux v7.3.

- `0001` adds the Bluejay board compatible to the Google binding. [Source](https://github.com/omamobile/linux-omamobile/commit/e1d191f926d5a36dc21b4fc28aa0018fb9438ceb)
- `0002` adds the Bluejay board and the retained framebuffer. It uses the v7.3 Device Tree build list and the shared GS101 boot arguments. [Source](https://github.com/omamobile/linux-omamobile/commit/cc144e3c9393889368f5213d733ed999eebd6516)
- `0003` adds the stock ramoops address and zone sizes to the Fedora DTB. The values match both base DTBs from the test phone.
- `0004` uses the packaged Fedora DTB during Linux setup when the bootloader passes the stock Bluejay DTB. It preserves firmware memory ranges, reserved ranges, initramfs addresses, and EFI properties. The kernel linker includes the DTB and working buffers in the arm64 and EFI images. This patch is local Fedora bring-up work.
