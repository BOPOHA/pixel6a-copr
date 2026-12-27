// SPDX-License-Identifier: GPL-2.0-only
/* Read existing modem PCIe state. Do not power or reset the modem. */
#include <linux/clk.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_address.h>
#include <linux/of_clk.h>
#include <linux/of_platform.h>
#include <linux/of_reserved_mem.h>
#include <linux/pci.h>
#include <linux/platform_device.h>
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

/* Read Device Tree resources. Do not access hardware registers. */
static bool spi_controller_present, spi_controller_active, spi_driver_bound;
static bool hsi1_present, hsi1_active;
static unsigned int spi_clock_mask, memory_region_mask, reserved_memory_mask;
static int spi_clock_error[2];
module_param(spi_controller_present, bool, 0400);
module_param(spi_controller_active, bool, 0400);
module_param(spi_driver_bound, bool, 0400);
module_param(hsi1_present, bool, 0400);
module_param(hsi1_active, bool, 0400);
module_param(spi_clock_mask, uint, 0400);
module_param_array(spi_clock_error, int, NULL, 0400);
module_param(memory_region_mask, uint, 0400);
module_param(reserved_memory_mask, uint, 0400);

static struct device_node *find_modem_controller(void)
{
	const char * const paths[] = {
		"/pcie@11920000", "/soc@0/pcie@11920000"
	};
	struct device_node *node;
	struct resource resource;
	unsigned int index;
	int ret;

	for (index = 0; index < ARRAY_SIZE(paths); index++) {
		node = of_find_node_by_path(paths[index]);
		if (!node)
			continue;
		ret = of_property_match_string(node, "reg-names", "elbi");
		if (ret < 0)
			ret = 0;
		if (!of_address_to_resource(node, ret, &resource) &&
		    resource.start == 0x11920000 && resource_size(&resource) >= 0x2000)
			return node;
		of_node_put(node);
	}
	return NULL;
}

static void check_spi_controller(void)
{
	const char * const names[] = { "spi", "spi_busclk0" };
	struct device_node *node, *parent;
	struct platform_device *device;
	struct resource resource;
	struct clk *clock;
	unsigned int index;

	node = of_find_node_by_path("/soc@0/usi@10d200c0/spi@10d20000");
	if (!node)
		return;
	spi_controller_present = of_device_is_compatible(node, "google,gs101-spi") &&
		!of_address_to_resource(node, 0, &resource) &&
		resource.start == 0x10d20000 && resource_size(&resource) == 0x30;
	if (!spi_controller_present)
		goto put_node;
	parent = of_get_parent(node);
	spi_controller_active = parent && of_device_is_available(parent) &&
		of_device_is_available(node);
	of_node_put(parent);
	device = of_find_device_by_node(node);
	if (device) {
		spi_driver_bound = device_is_bound(&device->dev);
		put_device(&device->dev);
	}
	for (index = 0; index < ARRAY_SIZE(names); index++) {
		/* Resolve clock handles only. Do not read rates or enable clocks. */
		clock = of_clk_get_by_name(node, names[index]);
		if (IS_ERR(clock)) {
			spi_clock_error[index] = PTR_ERR(clock);
			continue;
		}
		spi_clock_mask |= BIT(index);
		clk_put(clock);
	}
put_node:
	of_node_put(node);
}

static void check_shared_memory(void)
{
	const resource_size_t bases[] = {
		0xf0000000, 0xf6200000, 0xe8000000, 0xee000000
	};
	const resource_size_t sizes[] = {
		0x00800000, 0x00001000, 0x01c00000, 0x00400000
	};
	struct device_node *parent, *node;
	struct reserved_mem *reserved;
	struct resource resource;
	unsigned int index;

	parent = of_find_node_by_path("/reserved-memory");
	if (!parent)
		return;
	for_each_available_child_of_node(parent, node) {
		if (!of_device_is_compatible(node, "exynos,modem_if") ||
		    of_address_to_resource(node, 0, &resource))
			continue;
		for (index = 0; index < ARRAY_SIZE(bases); index++) {
			if (resource.start != bases[index] ||
			    resource_size(&resource) != sizes[index])
				continue;
			memory_region_mask |= BIT(index);
			reserved = of_reserved_mem_lookup(node);
			if (reserved && reserved->base == bases[index] &&
			    reserved->size == sizes[index])
				reserved_memory_mask |= BIT(index);
		}
	}
	of_node_put(parent);
}

static void check_resources(void)
{
	struct device_node *node;

	check_spi_controller();
	node = of_find_compatible_node(NULL, NULL, "google,gs101-cmu-hsi1");
	hsi1_present = node != NULL;
	hsi1_active = node && of_device_is_available(node);
	of_node_put(node);
	check_shared_memory();
	pr_info("pixel6a-modem: SPI9 present=%u active=%u bound=%u clock_mask=%#x errors=%d,%d\n",
		spi_controller_present, spi_controller_active, spi_driver_bound,
		spi_clock_mask, spi_clock_error[0], spi_clock_error[1]);
	pr_info("pixel6a-modem: HSI1 present=%u active=%u memory_mask=%#x reserved_mask=%#x\n",
		hsi1_present, hsi1_active, memory_region_mask, reserved_memory_mask);
}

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
	check_resources();
	controller = find_modem_controller();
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
MODULE_DESCRIPTION("Read-only Bluejay modem resources and single-frame SIT codec");
MODULE_LICENSE("GPL");
