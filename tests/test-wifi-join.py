#!/usr/bin/python3
"""Check the production BCM4389 join message layout."""
import argparse
import pathlib
import subprocess
import tempfile


def block(source, start):
    opening = source.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (source[end] == "{") - (source[end] == "}")
        end += 1
    return source[start:end]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=pathlib.Path)
    parser.add_argument("header", type=pathlib.Path)
    parser.add_argument("--cc", default="cc")
    args = parser.parse_args()
    source = args.source.read_text()
    header = args.header.read_text()
    preamble = r'''
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
typedef uint8_t u8;
typedef uint32_t u32;
typedef int32_t s32;
typedef uint16_t __le16;
typedef uint32_t __le32;
#define ETH_ALEN 6
#define IEEE80211_MAX_SSID_LEN 32
#define BRCM_CC_4389_CHIP_ID 0x4389
#define GFP_KERNEL 0
#define le32_to_cpu(x) (x)
struct bus {u32 chip;};
struct pub {struct bus *bus_if;};
struct brcmf_if {struct pub *drvr;};
static unsigned calls, allocations;
static int fail_alloc, firmware_status;
static size_t received_length;
static unsigned char received[256];
static void *kzalloc(size_t size, int flags) {
    (void)flags;
    if (fail_alloc) return NULL;
    allocations++;
    return calloc(1, size);
}
static void kfree(void *buffer) {allocations--; free(buffer);}
static s32 brcmf_fil_bsscfg_data_set(struct brcmf_if *ifp,
                                    const char *name, void *data, size_t len) {
    (void)ifp;
    assert(strcmp(name, "join") == 0 && len <= sizeof(received));
    calls++;
    received_length = len;
    memcpy(received, data, len);
    return firmware_status;
}
'''
    structs = []
    for name in ("brcmf_ssid_le", "brcmf_assoc_params_le",
                 "brcmf_join_scan_params_le", "brcmf_ext_join_params_le",
                 "brcmf_assoc_params_v1_le", "brcmf_ext_join_params_v1_le"):
        structs.append(block(header, header.index("struct " + name + " {")) + ";")
    helper = block(source, source.index("static s32 brcmf_cfg80211_send_join("))
    tests = r'''
int main(void) {
    struct bus bus = {.chip = BRCM_CC_4389_CHIP_ID};
    struct pub pub = {.bus_if = &bus};
    struct brcmf_if ifp = {.drvr = &pub};
    struct brcmf_ext_join_params_le join = {0};
    struct brcmf_ext_join_params_v1_le *v1 = (void *)received;
    join.ssid_le.SSID_len = 32;
    memset(join.ssid_le.SSID, 'A', 32);
    memcpy(join.assoc_le.bssid, "abcdef", ETH_ALEN);
    join.scan_le.active_time = UINT32_MAX;
    assert(offsetof(struct brcmf_ext_join_params_v1_le, ssid_le) == 4);
    assert(offsetof(struct brcmf_ext_join_params_v1_le, assoc_le) == 60);
    assert(offsetof(struct brcmf_assoc_params_v1_le, chanspec_list) == 16);
    assert(brcmf_cfg80211_send_join(&ifp, &join, 68) == 0);
    assert(calls == 1 && allocations == 0 && received_length == 76);
    assert(v1->version == 0 && v1->reserved == 0);
    assert(v1->assoc_le.version == 0 && v1->assoc_le.flags == 0);
    assert(v1->assoc_le.bssid_count == 0 && v1->ssid_le.SSID_len == 32);
    assert(memcmp(v1->ssid_le.SSID, join.ssid_le.SSID, 32) == 0);
    assert(memcmp(v1->assoc_le.bssid, "abcdef", ETH_ALEN) == 0);
    assert(v1->scan_le.active_time == UINT32_MAX);
    join.assoc_le.chanspec_num = 1;
    join.assoc_le.chanspec_list[0] = 0xd024;
    assert(brcmf_cfg80211_send_join(&ifp, &join, 70) == 0);
    assert(received_length == 78 && v1->assoc_le.chanspec_num == 1);
    assert(v1->assoc_le.chanspec_list[0] == 0xd024 && allocations == 0);
    join.assoc_le.chanspec_num = 2;
    assert(brcmf_cfg80211_send_join(&ifp, &join, 70) == -EINVAL);
    assert(calls == 2 && allocations == 0);
    join.assoc_le.chanspec_num = 0;
    fail_alloc = 1;
    assert(brcmf_cfg80211_send_join(&ifp, &join, 68) == -ENOMEM);
    assert(calls == 2 && allocations == 0);
    fail_alloc = 0;
    firmware_status = -52;
    assert(brcmf_cfg80211_send_join(&ifp, &join, 68) == -52);
    assert(allocations == 0);
    bus.chip = 0x4356;
    assert(brcmf_cfg80211_send_join(&ifp, &join, 68) == -52);
    assert(received_length == 68 && memcmp(received, &join, 68) == 0);
    assert(allocations == 0);
    puts("BCM4389 join layout tests passed.");
    return 0;
}
'''
    with tempfile.TemporaryDirectory(prefix="pixel6a-join-") as name:
        work = pathlib.Path(name)
        unit = work / "join.c"
        unit.write_text(preamble + "\n".join(structs) + helper + tests)
        subprocess.run([args.cc, "-std=c11", "-Wall", "-Wextra", "-Werror",
                        str(unit), "-o", str(work / "join")], check=True)
        subprocess.run([str(work / "join")], check=True)


if __name__ == "__main__":
    main()
