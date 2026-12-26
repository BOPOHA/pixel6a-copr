// SPDX-License-Identifier: GPL-2.0-only
/* Read existing modem PCIe state. Do not power or reset the modem. */
#include <linux/module.h>
#include <linux/of.h>
#include <linux/pci.h>
#include "sit-frame.h"

static bool enable, controller_present, controller_active, cpif_present;
static bool found, codec_valid;
module_param(enable, bool, 0400);
module_param(controller_present, bool, 0400);
module_param(controller_active, bool, 0400);
module_param(cpif_present, bool, 0400);
module_param(found, bool, 0400);
module_param(codec_valid, bool, 0400);
static unsigned int device_id, revision, command, msi_capability, msix_capability;
static unsigned long bar_lengths[6];
module_param(device_id, uint, 0400);
module_param(revision, uint, 0400);
module_param(command, uint, 0400);
module_param(msi_capability, uint, 0400);
module_param(msix_capability, uint, 0400);
module_param_array(bar_lengths, ulong, NULL, 0400);

static bool on_modem_controller(struct pci_dev *pci, struct device_node *node)
{
	struct device *dev;

	for (dev = &pci->dev; dev; dev = dev->parent)
		if (dev->of_node == node)
			return true;
	return false;
}

static int check_endpoint(struct pci_dev *pci)
{
	u32 identity, class_revision;
	u16 value;
	unsigned int index;
	int ret;

	ret = pci_read_config_dword(pci, PCI_VENDOR_ID, &identity);
	if (ret)
		return pcibios_err_to_errno(ret);
	if ((identity & 0xffff) != PCI_VENDOR_ID_SAMSUNG || identity == 0xffffffff)
		return -ENODEV;
	ret = pci_read_config_dword(pci, PCI_CLASS_REVISION, &class_revision);
	if (ret)
		return pcibios_err_to_errno(ret);
	ret = pci_read_config_word(pci, PCI_COMMAND, &value);
	if (ret)
		return pcibios_err_to_errno(ret);
	device_id = identity >> 16;
	revision = class_revision & 0xff;
	command = value;
	msi_capability = pci_find_capability(pci, PCI_CAP_ID_MSI);
	msix_capability = pci_find_capability(pci, PCI_CAP_ID_MSIX);
	for (index = 0; index < ARRAY_SIZE(bar_lengths); index++)
		bar_lengths[index] = pci_resource_len(pci, index);
	found = true;
	pr_info("pixel6a-modem: Samsung endpoint=%#x revision=%u command=%#x\n",
		device_id, revision, command);
	return 0;
}

static int __init pixel6a_modem_init(void)
{
	const sit_u8 payload[] = { 1, 2, 3 };
	struct sit_frame frame;
	sit_u8 data[16];
	size_t total;
	struct device_node *controller, *node;
	struct pci_dev *pci = NULL;
	int ret;

	if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
		return -ENODEV;
	ret = sit_encode(data, sizeof(data), payload, sizeof(payload), 1, 7, 2, &total);
	if (!ret)
		ret = sit_decode(data, total, &frame);
	if (ret)
		return ret;
	codec_valid = frame.sequence == 7 && frame.channel == 1 &&
		      frame.channel_sequence == 2 && frame.payload_length == 3;
	if (!codec_valid)
		return -EINVAL;
	controller = of_find_compatible_node(NULL, NULL, "google,gs101-pcie-modem");
	controller_present = controller != NULL;
	controller_active = controller && of_device_is_available(controller);
	node = of_find_compatible_node(NULL, NULL, "samsung,exynos-cp");
	cpif_present = node != NULL;
	of_node_put(node);
	if (controller_active) {
		/* Google matches Samsung endpoints on the modem PCIe controller. */
		while ((pci = pci_get_device(PCI_VENDOR_ID_SAMSUNG, PCI_ANY_ID, pci))) {
			if (pci_is_bridge(pci) || !on_modem_controller(pci, controller))
				continue;
			ret = check_endpoint(pci);
			pci_dev_put(pci);
			break;
		}
	}
	of_node_put(controller);
	pr_info("pixel6a-modem: controller=%u active=%u cpif=%u endpoint=%u codec=%u\n",
		controller_present, controller_active, cpif_present, found, codec_valid);
	return ret;
}

static void __exit pixel6a_modem_exit(void) { }
module_init(pixel6a_modem_init);
module_exit(pixel6a_modem_exit);
MODULE_DESCRIPTION("Manual S5100 PCIe check and single-frame SIT codec");
MODULE_LICENSE("GPL");
