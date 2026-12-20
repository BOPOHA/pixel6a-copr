#!/usr/bin/python3
"""Test production DMA index access with recorded memory operations."""
import argparse
import pathlib
import subprocess
import tempfile

PREFIX = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef uint16_t u16;
typedef uint32_t u32;
#define BRCM_CC_4389_CHIP_ID 0x4389
struct brcmf_chip { u32 chip; };
struct brcmf_pciedev_info { void *idxbuf; struct brcmf_chip *ci; };
static unsigned step, read_step, write_step, rmb_step, mb_step;
static bool ordered;
static u16 read_once(const u16 *address)
{
    read_step = ++step;
    return *address;
}
static void write_once(u16 *address, u16 value)
{
    write_step = ++step;
    if (ordered) assert(mb_step && mb_step < write_step);
    *address = value;
}
#define READ_ONCE(v) read_once(&(v))
#define WRITE_ONCE(v, n) write_once(&(v), (n))
#define dma_rmb() do { rmb_step = ++step; assert(read_step < rmb_step); } while (0)
#define dma_mb() do { mb_step = ++step; assert(!write_step); } while (0)
'''

SUFFIX = r'''
int main(void)
{
    u16 indices[64];
    struct brcmf_chip chip = {0};
    struct brcmf_pciedev_info devinfo = {.idxbuf = indices, .ci = &chip};
    for (unsigned mode = 0; mode < 2; mode++) {
        ordered = mode == 1;
        chip.chip = ordered ? BRCM_CC_4389_CHIP_ID : 0x4356;
        for (unsigned offset = 0; offset < sizeof(indices); offset += 2) {
            memset(indices, 0xff, sizeof(indices));
            step = read_step = write_step = rmb_step = mb_step = 0;
            brcmf_pcie_write_idx(&devinfo, offset, offset + 17);
            assert(write_step && !read_step && !rmb_step);
            assert((mb_step != 0) == ordered);
            for (unsigned i = 0; i < 64; i++)
                assert(indices[i] == (i == offset / 2 ? offset + 17 : UINT16_MAX));
            step = read_step = write_step = rmb_step = mb_step = 0;
            assert(brcmf_pcie_read_idx(&devinfo, offset) == offset + 17);
            assert(read_step && !write_step && !mb_step);
            assert((rmb_step != 0) == ordered);
        }
    }
    puts("BCM4389 DMA index access tests passed.");
    return 0;
}
'''


def function(source, name):
    """Read one complete production function."""
    start = source.rindex("static ", 0, source.index(name + "("))
    brace = source.index("{", start)
    depth = 1
    end = brace + 1
    while depth:
        depth += (source[end] == "{") - (source[end] == "}")
        end += 1
    return source[start:end] + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=pathlib.Path)
    parser.add_argument("--cc", default="clang")
    args = parser.parse_args()
    source = args.source.read_text()
    helpers = function(source, "brcmf_pcie_read_idx")
    helpers += function(source, "brcmf_pcie_write_idx")
    with tempfile.TemporaryDirectory(prefix="pixel6a-wifi-dma-") as directory:
        root = pathlib.Path(directory)
        (root / "test.c").write_text(PREFIX + helpers + SUFFIX)
        subprocess.run([args.cc, "-std=gnu11", "-Wall", "-Wextra", "-Werror",
                        "-O2", str(root / "test.c"), "-o", str(root / "test")],
                       check=True)
        subprocess.run([str(root / "test")], check=True)


if __name__ == "__main__":
    main()
