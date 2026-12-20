#!/usr/bin/python3
"""Test the patched driver helpers with a simulated PCI memory window."""
import argparse
import pathlib
import subprocess
import tempfile

PREFIX = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef u16 __le16;
typedef u32 __le32;
#define __iomem
#define U8_MAX UINT8_MAX
#define U16_MAX UINT16_MAX
#define U32_MAX UINT32_MAX
#define SZ_4K 4096
#define BRCMF_PCIE_BAR1_WINDOW 0x84
#define min_t(t,a,b) ((t)(a) < (t)(b) ? (t)(a) : (t)(b))
#define cpu_to_le16(v) (v)
#define cpu_to_le32(v) (v)
struct pci_dev { int unused; };
struct brcmf_chip { u32 rambase, chip; };
#define BRCM_CC_4389_CHIP_ID 0x4389
#define READ_ONCE(v) (v)
#define WRITE_ONCE(v, n) ((v) = (n))
#define dma_rmb() ((void)0)
#define dma_mb() ((void)0)
struct brcmf_pciedev_info {
    struct pci_dev *pdev;
    void *tcm, *idxbuf;
    int tcm_lock;
    u32 tcm_size, tcm_window;
    bool tcm_windowed;
    int tcm_error;
    struct brcmf_chip *ci;
};
static u8 *mapping, *memory;
static u32 selected;
static unsigned accesses, selections, locked_bytes;
static bool locked, fail_write, fail_read, wrong_readback;
#define spin_lock_irqsave(lock, flags) do { \
    (void)(lock); (flags) = 0; assert(!locked); locked = true; locked_bytes = 0; \
} while (0)
#define spin_unlock_irqrestore(lock, flags) do { \
    (void)(lock); (void)(flags); assert(locked); \
    assert(locked_bytes <= SZ_4K); locked = false; \
} while (0)
static int pci_write_config_dword(struct pci_dev *p, int reg, u32 value)
{
    (void)p; assert(locked && reg == BRCMF_PCIE_BAR1_WINDOW);
    if (fail_write) return -EIO;
    selected = value; selections++; return 0;
}
static int pci_read_config_dword(struct pci_dev *p, int reg, u32 *value)
{
    (void)p; assert(locked && reg == BRCMF_PCIE_BAR1_WINDOW);
    if (fail_read) return -EIO;
    *value = wrong_readback ? selected + 1 : selected; return 0;
}
static u8 *access_address(const void *address, size_t length)
{
    uintptr_t offset = (uintptr_t)address - (uintptr_t)mapping;
    assert(locked && offset < 0x400000 && length <= 0x400000 - offset);
    assert((u64)selected + offset + length <= 0x800000);
    accesses++; locked_bytes += length;
    return memory + selected + offset;
}
static u8 ioread8(const void *p) { return *access_address(p, 1); }
static u16 ioread16(const void *p) { u16 v; memcpy(&v, access_address(p, 2), 2); return v; }
static u32 ioread32(const void *p) { u32 v; memcpy(&v, access_address(p, 4), 4); return v; }
static void iowrite16(u16 v, void *p) { memcpy(access_address(p, 2), &v, 2); }
static void iowrite32(u32 v, void *p) { memcpy(access_address(p, 4), &v, 4); }
static void memcpy_toio(void *p, const void *src, size_t n) { memcpy(access_address(p, n), src, n); }
'''

SUFFIX = r'''
int main(void)
{
    struct pci_dev pci = {0};
    struct brcmf_chip chip = {.rambase = 0x200000};
    struct brcmf_pciedev_info d = {
        .pdev = &pci, .ci = &chip, .tcm_size = 0x400000,
        .tcm_window = U32_MAX, .tcm_windowed = true,
    };
    u8 src[8193], dst[8193];
    unsigned before;
    mapping = malloc(0x400000); memory = calloc(1, 0x800000);
    assert(mapping && memory); d.tcm = mapping;
    for (unsigned i = 0; i < sizeof(src); i++) src[i] = i * 37;
    assert(!brcmf_pcie_copy_mem_todev(&d, 0x3ffff8, src, 8192));
    assert(selections == 2);
    assert(!memcmp(memory + 0x3ffff8, src, 8192));
    assert(!brcmf_pcie_copy_dev_tomem(&d, 0x3ffff8, dst, 8192));
    assert(!memcmp(src, dst, 8192));
    assert(!brcmf_pcie_copy_mem_todev(&d, 0x400001, src + 1, 8191));
    assert(!brcmf_pcie_copy_dev_tomem(&d, 0x400001, dst + 1, 8191));
    assert(!memcmp(src + 1, dst + 1, 8191));
    brcmf_pcie_write_tcm32(&d, 0x400004, 0x12345678);
    assert(brcmf_pcie_read_tcm32(&d, 0x400004) == 0x12345678);
    brcmf_pcie_write_tcm16(&d, 0x200002, 0x4567);
    assert(brcmf_pcie_read_tcm16(&d, 0x200002) == 0x4567);
    assert(brcmf_pcie_read_tcm8(&d, 0x200002) == 0x67);
    brcmf_pcie_write_ram32(&d, 4, 0xabcdef12);
    assert(brcmf_pcie_read_ram32(&d, 4) == 0xabcdef12);
    d.idxbuf = dst; brcmf_pcie_write_idx(&d, 0, 17);
    assert(brcmf_pcie_read_idx(&d, 0) == 17);
    before = accesses;
    assert(brcmf_pcie_read_tcm32(&d, 0x3fffff) == U32_MAX);
    assert(d.tcm_error == -ERANGE && accesses == before);
    assert(brcmf_pcie_copy_mem_todev(&d, U32_MAX - 3, src, 8) == -ERANGE);
    assert(accesses == before);
    d.tcm_windowed = false;
    assert(brcmf_pcie_read_tcm8(&d, 0x400000) == U8_MAX);
    assert(brcmf_pcie_copy_dev_tomem(&d, 0x400000, dst, 1) == -ERANGE);
    assert(accesses == before);
    d.tcm_windowed = true; d.tcm_window = U32_MAX;
    fail_write = true;
    assert(brcmf_pcie_read_tcm32(&d, 0) == U32_MAX);
    assert(d.tcm_error == -EIO && accesses == before);
    fail_write = false; fail_read = true;
    assert(brcmf_pcie_copy_mem_todev(&d, 0, src, 4) == -EIO);
    assert(accesses == before);
    fail_read = false; wrong_readback = true;
    assert(brcmf_pcie_read_tcm16(&d, 0) == U16_MAX);
    assert(accesses == before && d.tcm_window == U32_MAX);
    wrong_readback = false;
    assert(!brcmf_pcie_copy_mem_todev(&d, 0, src, 4));
    assert(!locked);
    free(mapping); free(memory);
    puts("PCI memory window tests passed.");
    return 0;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=pathlib.Path)
    parser.add_argument("--cc", default="clang")
    args = parser.parse_args()
    source = args.source.read_text()
    start = source.index("/* Hold tcm_lock from window selection")
    end = source.index("#define READCC32", start)
    with tempfile.TemporaryDirectory(prefix="pixel6a-wifi-window-") as directory:
        root = pathlib.Path(directory)
        test = root / "test.c"
        test.write_text(PREFIX + source[start:end] + SUFFIX)
        executable = root / "test"
        subprocess.run([args.cc, "-std=gnu11", "-Wall", "-Wextra", "-Werror",
                        "-O2", str(test), "-o", str(executable)], check=True)
        subprocess.run([str(executable)], check=True)


if __name__ == "__main__":
    main()
