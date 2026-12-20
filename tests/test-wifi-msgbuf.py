#!/usr/bin/python3
"""Test BCM4389 message helpers from the patched driver source."""
import argparse
import pathlib
import re
import subprocess
import tempfile


PREFIX = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
typedef uint8_t u8;
typedef uint32_t u32;
#define BRCM_CC_4389_CHIP_ID 0x4389
#define min_t(t, a, b) ((t)(a) < (t)(b) ? (t)(a) : (t)(b))
struct brcmf_bus { u32 chip, chiprev; };
struct brcmf_chip { u32 chip, chiprev; };
struct brcmf_pciedev_info { u32 coreid; struct brcmf_chip *ci; };
struct brcmf_pub { struct brcmf_bus *bus_if; bool msgbuf_flow_phase_nibble; };
struct brcmf_msgbuf { struct brcmf_pub *drvr; };
struct brcmf_commonring { u8 h2d_epoch, h2d_phase; void *buf_addr; };
struct msgbuf_common_hdr { u8 msgtype, ifidx, flags, rsvd0; u32 request_id; };
'''

SUFFIX = r'''
int main(void)
{
    struct brcmf_bus bus = {0};
    struct brcmf_chip chip = {.chip = BRCM_CC_4389_CHIP_ID, .chiprev = 3};
    struct brcmf_pciedev_info devinfo = {.ci = &chip};
    struct brcmf_pub pub = {.bus_if = &bus};
    struct brcmf_msgbuf msgbuf = {.drvr = &pub};
    struct brcmf_commonring rx = {.h2d_epoch = 1};
    struct brcmf_commonring control = {.h2d_epoch = 1};
    struct msgbuf_common_hdr packet = {
        .msgtype = 0x11, .ifidx = 7, .flags = 0x80, .request_id = 0x12345678,
    };

    assert(brcmf_pcie_hostready_value(BRCM_CC_4389_CHIP_ID) == 0x12345678);
    assert(brcmf_pcie_hostready_value(0x4356) == 1);
    assert(brcmf_pcie_hostready_value(0) == 1);
    assert(brcmf_pcie_bcm4389_doorbell(BRCM_CC_4389_CHIP_ID, false, 0xa20) == 0xa20);
    assert(brcmf_pcie_bcm4389_doorbell(BRCM_CC_4389_CHIP_ID, true, 0xa24) == 0x144);
    assert(brcmf_pcie_bcm4389_doorbell(0x4356, false, 0xa20) == 0xa20);
    assert(brcmf_pcie_bcm4389_doorbell(0x4356, true, 0xa24) == 0xa24);
    assert(brcmf_pcie_bcm4389_doorbell(0x4356, false, 0x140) == 0x140);
    assert(brcmf_pcie_bcm4389_doorbell(0x4356, true, 0x144) == 0x144);
    assert(BRCMF_SHARED_HOST_CAP_OFFSET == 84);
    assert(BRCMF_SHARED_HOST_TRAP_ADDR_OFFSET == 88);
    assert(BRCMF_DMA_HOST_TRAP_BUF_LEN == 4096);
    assert(brcmf_pcie_bcm4389_hostcap(BRCM_CC_4389_CHIP_ID, 7,
           BRCMF_PCIE_SHARED_HOSTRDY_DB1) == 0x1507);
    assert(brcmf_pcie_bcm4389_hostcap(BRCM_CC_4389_CHIP_ID, 7, 0) == 0);
    assert(brcmf_pcie_bcm4389_hostcap(0x4356, 7, UINT32_MAX) == 0);
    for (unsigned version = 0; version <= 255; version++) {
        u32 cap = brcmf_pcie_bcm4389_hostcap(BRCM_CC_4389_CHIP_ID,
                                           version, UINT32_MAX);
        assert(cap == (version == 7 ? 0x1507 : 0));
        assert(brcmf_pcie_bcm4389_hostcap(BRCM_CC_4389_CHIP_ID,
                                         version, 0) == 0);
    }
    for (unsigned version = 0; version <= 255; version++) {
        assert(brcmf_pcie_bcm4389_ready_early(BRCM_CC_4389_CHIP_ID, version) ==
               (version == 7));
        assert(!brcmf_pcie_bcm4389_ready_early(0x4356, version));
    }
    test_init_chip(&bus, &devinfo);
    assert(bus.chip == BRCM_CC_4389_CHIP_ID && bus.chiprev == 3);
    brcmf_msgbuf_set_h2d_epoch(&msgbuf, &rx, &packet);
    assert(packet.rsvd0 == 1 && rx.h2d_epoch == 2);
    assert(packet.msgtype == 0x11 && packet.ifidx == 7);
    assert(packet.flags == 0x80 && packet.request_id == 0x12345678);
    brcmf_msgbuf_set_h2d_epoch(&msgbuf, &control, &packet);
    assert(packet.rsvd0 == 1 && control.h2d_epoch == 2 && rx.h2d_epoch == 2);
    for (unsigned index = 2; index <= 253; index++) {
        brcmf_msgbuf_set_h2d_epoch(&msgbuf, &rx, &packet);
        assert(packet.rsvd0 == index % 253);
    }
    brcmf_msgbuf_set_h2d_epoch(&msgbuf, &rx, &packet);
    assert(packet.rsvd0 == 1 && rx.h2d_epoch == 2);
    assert(control.h2d_epoch == 2);

    assert(brcmf_msgbuf_rx_data_limit(bus.chip, 2048) == 992);
    assert(brcmf_msgbuf_rx_data_limit(bus.chip, 1024) == 992);
    assert(brcmf_msgbuf_rx_data_limit(bus.chip, 1008) == 992);
    assert(brcmf_msgbuf_rx_data_limit(bus.chip, 992) == 992);
    assert(brcmf_msgbuf_rx_data_limit(bus.chip, 255) == 255);
    assert(brcmf_msgbuf_rx_data_limit(bus.chip, 0) == 0);
    assert(brcmf_msgbuf_rx_data_limit(bus.chip, 65535) +
           2 * (BRCMF_MSGBUF_MAX_EVENTBUF_POST + BRCMF_MSGBUF_MAX_IOCTLRESPBUF_POST)
           == NR_RX_PKTIDS);

    struct msgbuf_common_hdr slots[512] = {0};
    struct msgbuf_common_hdr control_slots[4] = {0};
    struct brcmf_commonring tx_ring = {.buf_addr = slots};
    struct brcmf_commonring ctl_ring = {.buf_addr = control_slots};
    for (unsigned pass = 0; pass < 3; pass++) {
        for (unsigned slot = 0; slot < 512; slot++) {
            slots[slot].flags = 0x23;
            slots[slot].request_id = slot + 1;
            brcmf_msgbuf_set_h2d_phase(&msgbuf, &tx_ring, &slots[slot]);
            assert(slots[slot].flags == (0x23 | (pass % 2 ? 0 : 0x80)));
            assert(slots[slot].request_id == slot + 1);
        }
    }
    brcmf_msgbuf_set_h2d_phase(&msgbuf, &ctl_ring, &control_slots[0]);
    assert(control_slots[0].flags == 0x80 && tx_ring.h2d_phase == 0x80);
    brcmf_msgbuf_set_h2d_phase(&msgbuf, &ctl_ring, &control_slots[1]);
    assert(control_slots[1].flags == 0x80);

    pub.msgbuf_flow_phase_nibble = true;
    tx_ring.h2d_phase = 0;
    for (unsigned pass = 0; pass < 3; pass++) {
        for (unsigned slot = 0; slot < 512; slot++) {
            slots[slot].msgtype = MSGBUF_TYPE_TX_POST;
            slots[slot].rsvd0 = 0xff;
            slots[slot].flags = 0xff;
            brcmf_msgbuf_set_h2d_epoch(&msgbuf, &tx_ring, &slots[slot]);
            brcmf_msgbuf_set_h2d_phase(&msgbuf, &tx_ring, &slots[slot]);
            assert(slots[slot].rsvd0 == 0 && tx_ring.h2d_epoch == 0);
            assert(slots[slot].flags == (pass % 2 ? 0x50 : 0xa0));
            assert(slots[slot].request_id == slot + 1);
        }
    }
    control_slots[0].msgtype = 0x09;
    brcmf_msgbuf_set_h2d_phase(&msgbuf, &ctl_ring, &control_slots[0]);
    assert(control_slots[0].flags == 0);
    pub.msgbuf_flow_phase_nibble = false;
    tx_ring.h2d_phase = 0;
    slots[0].flags = 0;
    brcmf_msgbuf_set_h2d_phase(&msgbuf, &tx_ring, &slots[0]);
    assert(slots[0].flags == 0x80);

    bus.chip = 0x4356;
    slots[0].flags = 0x6a;
    brcmf_msgbuf_set_h2d_phase(&msgbuf, &tx_ring, &slots[0]);
    assert(slots[0].flags == 0x6a && tx_ring.h2d_phase == 0x80);
    packet.rsvd0 = 0xa5;
    brcmf_msgbuf_set_h2d_epoch(&msgbuf, &rx, &packet);
    assert(packet.rsvd0 == 0xa5 && rx.h2d_epoch == 2);
    assert(brcmf_msgbuf_rx_data_limit(bus.chip, 2048) == 2048);
    puts("BCM4389 message epoch and control buffer tests passed.");
    return 0;
}
'''


def function(source, name):
    """Read one complete production function."""
    match = re.search(r"static (?:void|u8|u32|bool) " + name + r"\(", source)
    if match is None:
        raise ValueError("Missing production helper: " + name)
    start = match.start()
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
    parser.add_argument("--pcie-source", type=pathlib.Path, required=True)
    parser.add_argument("--cc", default="clang")
    args = parser.parse_args()
    source = args.source.read_text()
    pcie = args.pcie_source.read_text()
    setup = pcie[pcie.rindex("static void brcmf_pcie_setup("): ]
    setup = setup[:setup.index("fail:")]
    assert setup.index("brcmf_pcie_init_ringbuffers(devinfo)") < setup.index("brcmf_pcie_init_scratchbuffers(devinfo)")
    assert setup.index("brcmf_pcie_request_irq(devinfo)") < setup.index("brcmf_pcie_hostready(devinfo)") < setup.index("brcmf_attach(&devinfo->pdev->dev)")
    irq = pcie[pcie.index("static int brcmf_pcie_request_irq("):]
    irq = irq[:irq.index("static void brcmf_pcie_release_irq(")]
    assert "brcmf_pcie_intr_disable(devinfo)" in irq and "brcmf_pcie_intr_enable(" not in irq
    probe = pcie[pcie.index("brcmf_pcie_probe(struct pci_dev *pdev"):]
    probe = probe[:probe.index("ret = brcmf_alloc(")]
    assignments = re.findall(r"bus->chip(?:rev)?\s*=[^;]+;", probe)
    if not assignments:
        raise ValueError("Missing PCIe chip identity initialization.")
    initialization = (
        "static void test_init_chip(struct brcmf_bus *bus, "
        "struct brcmf_pciedev_info *devinfo) {\n" +
        "\n".join(assignments) + "\n}\n"
    )
    constants = ""
    for name in ("NR_RX_PKTIDS", "BRCMF_MSGBUF_MAX_EVENTBUF_POST",
                 "BRCMF_MSGBUF_MAX_IOCTLRESPBUF_POST"):
        match = re.search(r"^#define " + name + r"\s+\d+$", source, re.MULTILINE)
        if match is None:
            raise ValueError("Missing production constant: " + name)
        constants += match.group() + "\n"
    helpers = function(pcie, "brcmf_pcie_hostready_value")
    helpers += function(pcie, "brcmf_pcie_bcm4389_doorbell")
    helpers += function(pcie, "brcmf_pcie_bcm4389_ready_early")
    helpers += function(pcie, "brcmf_pcie_bcm4389_hostcap")
    helpers += function(source, "brcmf_msgbuf_set_h2d_epoch")
    helpers += function(source, "brcmf_msgbuf_set_h2d_phase")
    helpers += function(source, "brcmf_msgbuf_rx_data_limit")
    match = re.search(r"^#define MSGBUF_TYPE_TX_POST\s+0xF$", source, re.MULTILINE)
    if match is None:
        raise ValueError("Missing production transmit message type.")
    constants += match.group() + "\n"
    for name in ("BRCMF_SHARED_HOST_CAP_OFFSET", "BRCMF_SHARED_HOST_TRAP_ADDR_OFFSET",
                 "BRCMF_DMA_HOST_TRAP_BUF_LEN", "BRCMF_PCIE_SHARED_VERSION_7",
                 "BRCMF_PCIE_SHARED_HOSTRDY_DB1", "BRCMF_BCM4389_HOSTCAP_PHASE",
                 "BRCMF_BCM4389_HOSTCAP_HOSTREADY", "BRCMF_BCM4389_HOSTCAP_NO_OOB_WAKE",
                 "BRCMF_PCIE_PCIE2REG_H2D_MAILBOX_0", "BRCMF_PCIE_PCIE2REG_H2D_MAILBOX_1"):
        match = re.search(r"^#define " + name + r"\s+(?:0x[0-9a-fA-F]+|[0-9]+)$",
                          pcie, re.MULTILINE)
        if match is None:
            raise ValueError("Missing production constant: " + name)
        constants += match.group() + "\n"
    with tempfile.TemporaryDirectory(prefix="pixel6a-msgbuf-") as directory:
        path = pathlib.Path(directory)
        (path / "test.c").write_text(
            PREFIX + constants + initialization + helpers + SUFFIX
        )
        subprocess.run([args.cc, "-std=c11", "-Wall", "-Wextra", "-Werror",
                        str(path / "test.c"),
                        "-o", str(path / "test")], check=True)
        subprocess.run([str(path / "test")], check=True)


if __name__ == "__main__":
    main()
