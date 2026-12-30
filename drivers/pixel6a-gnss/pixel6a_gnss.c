// SPDX-License-Identifier: GPL-2.0-only
/* Test the Broadcom handshake and read one bounded SSI frame. */
/* Wake retry sequence: Copyright 2015 Broadcom Corporation. */
#include <linux/delay.h>
#include <linux/gpio/consumer.h>
#include <linux/ktime.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/regulator/consumer.h>
#include <linux/slab.h>
#include <linux/spi/spi.h>

static bool enable, wake, receive, synchronize, sync_response, query_version;
module_param(query_version, bool, 0400);
static bool handshake, transport, restored;
module_param(enable, bool, 0400);
module_param(wake, bool, 0400);
module_param(receive, bool, 0400);
module_param(synchronize, bool, 0400);
module_param(sync_response, bool, 0400);
static unsigned int tx_bytes, sync_polls, next_sequence, next_reliable;
static bool version_response;
static unsigned int asic_version, rom_version, patch_version;
module_param(version_response, bool, 0400);
module_param(asic_version, uint, 0400);
module_param(rom_version, uint, 0400);
module_param(patch_version, uint, 0400);
module_param(tx_bytes, uint, 0400);
module_param(sync_polls, uint, 0400);
module_param(handshake, bool, 0400);
module_param(transport, bool, 0400);
module_param(restored, bool, 0400);
static unsigned int gpio_state[4], gpio_direction[4], status, announced, received, payload[32];
static unsigned int wake_polls, wake_pulses;
module_param_array(gpio_state, uint, NULL, 0400);
module_param_array(gpio_direction, uint, NULL, 0400);
module_param(wake_polls, uint, 0400);
module_param(wake_pulses, uint, 0400);
module_param(status, uint, 0400);
module_param(announced, uint, 0400);
module_param(received, uint, 0400);
module_param_array(payload, uint, NULL, 0400);

struct gnss_supplies {
	struct regulator *lines[3];
	int state[3];
	bool enabled[3];
};

static int enable_supplies(struct device *device, struct gnss_supplies *supplies)
{
	const char * const names[] = { "vdd_gnss", "vdd_gnss_rf", "vdd_gnss_aux" };
	const int voltage[] = { 1200000, 1800000, 1800000 };
	unsigned int index;
	int ret;

	/* Use the checked Bluejay regulator names. Never use a dummy supply. */
	for (index = 0; index < ARRAY_SIZE(names); index++) {
		supplies->lines[index] = regulator_get_optional(device, names[index]);
		if (IS_ERR(supplies->lines[index])) {
			ret = PTR_ERR(supplies->lines[index]);
			supplies->lines[index] = NULL;
			return ret;
		}
		supplies->state[index] = regulator_is_enabled(supplies->lines[index]);
		ret = regulator_get_voltage(supplies->lines[index]);
		pr_info("pixel6a-gnss: supply %s enabled=%d voltage=%d\n",
			names[index], supplies->state[index], ret);
		if (supplies->state[index] < 0 || ret != voltage[index])
			return supplies->state[index] < 0 ? supplies->state[index] :
				ret < 0 ? ret : -EINVAL;
	}
	for (index = 0; index < ARRAY_SIZE(names); index++) {
		ret = regulator_enable(supplies->lines[index]);
		if (ret)
			return ret;
		supplies->enabled[index] = true;
		ret = regulator_is_enabled(supplies->lines[index]);
		pr_info("pixel6a-gnss: armed supply %s enabled=%d\n", names[index], ret);
		if (ret != 1)
			return ret < 0 ? ret : -EIO;
	}
	return 0;
}

static int restore_supplies(struct gnss_supplies *supplies)
{
	int index, ret = 0, error;

	for (index = ARRAY_SIZE(supplies->lines) - 1; index >= 0; index--) {
		if (!supplies->lines[index])
			continue;
		if (supplies->enabled[index]) {
			error = regulator_disable(supplies->lines[index]);
			if (error && !ret)
				ret = error;
			if (regulator_is_enabled(supplies->lines[index]) != supplies->state[index] && !ret)
				ret = -EIO;
		}
		regulator_put(supplies->lines[index]);
		supplies->lines[index] = NULL;
	}
	pr_info("pixel6a-gnss: supply restoration result=%d\n", ret);
	return ret;
}

static int read_frame(struct spi_device *spi)
{
	struct spi_transfer transfer = { .len = 3, .bits_per_word = 8, .speed_hz = 1000000 };
	u8 *tx, *rx;
	unsigned int index;
	int ret;

	tx = kzalloc(35, GFP_KERNEL);
	rx = kzalloc(35, GFP_KERNEL);
	if (!tx || !rx) {
		ret = -ENOMEM;
		goto free_buffers;
	}
	/* Google uses full-duplex SSI READ with a two-byte length: 0x70. */
	tx[0] = 0x70;
	transfer.tx_buf = tx;
	transfer.rx_buf = rx;
	ret = spi_sync_transfer(spi, &transfer, 1);
	if (ret)
		goto free_buffers;
	status = rx[0];
	announced = rx[1] | (rx[2] << 8);
	if ((status & BIT(6)) || announced > 8192 - 3) {
		ret = -EPROTO;
		goto free_buffers;
	}
	transport = true;
	if (!announced)
		goto free_buffers;
	transfer.len = 3 + min(announced, 32U);
	memset(rx, 0, 35);
	ret = spi_sync_transfer(spi, &transfer, 1);
	if (ret) {
		transport = false;
		goto free_buffers;
	}
	status = rx[0];
	if ((status & BIT(6)) || (rx[1] | (rx[2] << 8)) > 8192 - 3) {
		transport = false;
		ret = -EPROTO;
		goto free_buffers;
	}
	received = min_t(unsigned int, rx[1] | (rx[2] << 8), transfer.len - 3);
	for (index = 0; index < received; index++)
		payload[index] = rx[index + 3];
free_buffers:
	kfree(rx);
	kfree(tx);
	return ret;
}


/* Preserve BBD frame state across SSI transfers. */
struct bbd_decoder {
	u8 frame[64];
	unsigned int count;
	bool escaped, started;
};
static struct bbd_decoder decoder;

static u8 bbd_crc(const u8 *data, unsigned int length)
{
	u8 crc = 0;
	unsigned int index, bit;

	for (index = 0; index < length; index++) {
		crc ^= data[index];
		for (bit = 0; bit < 8; bit++)
			crc = (crc << 1) ^ ((crc & 0x80) ? 0x4d : 0);
	}
	return (crc >> 4) | (crc << 4);
}

static void decode_reply(void)
{
	const u8 *frame = decoder.frame;
	unsigned int count = decoder.count, size, flags, pos = 3, bit;

	if (count < 4 || bbd_crc(frame + 1, count - 2) != frame[count - 1])
		return;
	size = frame[1];
	flags = frame[2];
	for (bit = 0; bit < 16; bit++) {
		if (!(flags & BIT(bit)))
			continue;
		if (pos >= count - 1)
			return;
		if (bit == 6)
			size |= frame[pos] << 8;
		else if (bit == 7)
			flags |= frame[pos] << 8;
		pos++;
	}
	if (size != count - pos - 1)
		return;
	if ((flags & BIT(8)) && size >= 8 &&
		frame[pos] == 1 && frame[pos + 1] == 1) {
		next_sequence = (frame[pos + 2] + 1) & 0xff;
		next_reliable = (frame[pos + 4] + 1) & 0xff;
		sync_response = true;
	} else if (!(flags & BIT(8)) && size >= 14 &&
               frame[pos] == 3 && frame[pos + 1] >= 12) {
		unsigned int field, byte;
		u32 values[3] = {};

		for (field = 0; field < 3; field++)
			for (byte = 0; byte < 4; byte++)
				values[field] |= (u32)frame[pos + 2 + field * 4 + byte] << (8 * byte);
		asic_version = values[0];
		rom_version = values[1];
		patch_version = values[2];
		version_response = true;
	}
}

static void consume_reply(void)
{
	unsigned int index;

	for (index = 0; index < received; index++) {
		u8 byte = payload[index];

		if (byte == 0x11 || byte == 0x13)
			continue;
		if (!decoder.escaped) {
			if (byte == 0xb0) {
				decoder.escaped = true;
    			continue;
			}
			if (!decoder.started)
    			continue;
		} else {
			decoder.escaped = false;
			if (!byte) {
				decoder.started = true;
				decoder.count = 0;
    			continue;
			}
			if (byte == 1) {
				if (decoder.started)
					decode_reply();
				decoder.started = false;
				decoder.count = 0;
    			continue;
			}
			if (!decoder.started)
    			continue;
			if (byte == 3)
				byte = 0xb0;
			else if (byte == 4)
				byte = 0x11;
			else if (byte == 5)
				byte = 0x13;
			else {
				decoder.started = false;
				decoder.count = 0;
    			continue;
			}
    	}
		if (decoder.count >= sizeof(decoder.frame)) {
			decoder.started = false;
			decoder.count = 0;
			continue;
    	}
		decoder.frame[decoder.count++] = byte;
	}
}

static bool sync_reply(void)
{
	consume_reply();
	return sync_response;
}

static bool version_reply(void)
{
	consume_reply();
	return version_response;
}

static int write_frame(struct spi_device *spi, const u8 *data, unsigned int length)
{
	struct spi_transfer transfer = { .bits_per_word = 8, .speed_hz = 1000000 };
	u8 *tx, *rx;
	unsigned int index, available;
	int ret;

	if (!length || length > 32)
		return -EINVAL;
	tx = kzalloc(35, GFP_KERNEL);
	rx = kzalloc(35, GFP_KERNEL);
	if (!tx || !rx) {
		ret = -ENOMEM;
		goto free_buffers;
	}
	/* Google uses full-duplex SSI WRITE with a two-byte length: 0x50. */
	tx[0] = 0x50;
	tx[1] = length;
	memcpy(tx + 3, data, length);
	transfer.len = length + 3;
	transfer.tx_buf = tx;
	transfer.rx_buf = rx;
	ret = spi_sync_transfer(spi, &transfer, 1);
	if (ret)
		goto free_buffers;
	status = rx[0];
	available = rx[1] | (rx[2] << 8);
	if ((status & BIT(6)) || available > 8192 - 3) {
		ret = -EPROTO;
		goto free_buffers;
	}
	tx_bytes += length;
	received = min(available, length);
	for (index = 0; index < received; index++)
		payload[index] = rx[index + 3];
free_buffers:
	kfree(rx);
	kfree(tx);
	return ret;
}

static int synchronize_receiver(struct spi_device *spi)
{
	/* Public BBD request: sequence zero, internal packet, sync ID one. */
	const u8 request[] = {
		0xb0, 0, 0, 2, 0x80, 3, 0, 0, 0, 1, 0xb1, 0xb0, 1
	};
	u8 autobaud[32];
	int ret;

	memset(autobaud, 0x80, sizeof(autobaud));
	/* Kernel 19 provides the checked SPI polling path. */
	ret = write_frame(spi, autobaud, sizeof(autobaud));
	if (ret)
		return ret;
	msleep(100);
	ret = write_frame(spi, request, sizeof(request));
	if (ret)
		return ret;
	sync_response = sync_reply();
	for (sync_polls = 0; !sync_response && sync_polls < 100; sync_polls++) {
		msleep(10);
		received = 0;
		ret = read_frame(spi);
		if (ret)
			return ret;
		sync_response = sync_reply();
	}
	pr_info("pixel6a-gnss: sync_response=%u tx_bytes=%u polls=%u\n",
		sync_response, tx_bytes, sync_polls);
	return sync_response ? 0 : -ETIMEDOUT;
}

static int read_version(struct spi_device *spi)
{
	u8 raw[] = { 0, 2, 2, 0, 0, 0, 0 };
	u8 encoded[24] = { 0xb0, 0 }, crc = 0;
	unsigned int index, bit, length = 2;
	int ret;

	raw[0] = next_sequence;
	raw[3] = next_reliable;
	for (index = 1; index < sizeof(raw) - 1; index++) {
		crc ^= raw[index];
		for (bit = 0; bit < 8; bit++)
			crc = (crc << 1) ^ ((crc & 0x80) ? 0x4d : 0);
	}
	raw[6] = (crc >> 4) | (crc << 4);
	for (index = 0; index < sizeof(raw); index++) {
		u8 byte = raw[index];

		if (byte == 0xb0 || byte == 0x11 || byte == 0x13) {
			encoded[length++] = 0xb0;
			encoded[length++] = byte == 0xb0 ? 3 : byte == 0x11 ? 4 : 5;
		} else {
			encoded[length++] = byte;
    	}
	}
	encoded[length++] = 0xb0;
	encoded[length++] = 1;
	ret = write_frame(spi, encoded, length);
	if (ret)
		return ret;
	version_response = version_reply();
	for (index = 0; !version_response && index < 200; index++) {
		msleep(10);
		received = 0;
		ret = read_frame(spi);
    	if (ret)
			return ret;
		version_response = version_reply();
	}
	pr_info("pixel6a-gnss: version_response=%u ASIC=%08x ROM=%08x patch=%u\n",
			version_response, asic_version, rom_version, patch_version);
	return version_response ? 0 : -ETIMEDOUT;
}

static int __init pixel6a_gnss_init(void)
{
	const char * const names[] = { "mcu-req", "nstandby", "mcu-resp", "host-req" };
	struct gpio_desc *lines[4] = { };
	struct gnss_supplies supplies = { };
	struct device_node *node;
	struct device *device;
	struct spi_device *spi;
	int directions[4], values[4], ret = 0, restore_ret = 0;
	ktime_t deadline;
	bool changed = false, output[2] = { };
	bool controller_matches;
	unsigned int index, attempt;

	if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
		return -ENODEV;
	if ((receive || synchronize) && !wake)
		return -EINVAL;
	if (query_version && !synchronize)
		return -EINVAL;
	node = of_find_compatible_node(NULL, NULL, "google,pixel6a-gnss-test");
	if (!node)
		return -ENODEV;
	device = bus_find_device_by_of_node(&spi_bus_type, node);
	of_node_put(node);
	if (!device)
		return -ENODEV;
	device_lock(device);
	spi = to_spi_device(device);
	node = of_find_node_by_path("/soc@0/usi@109400c0/spi@10940000");
	controller_matches = node && (spi->controller->dev.of_node == node ||
		(spi->controller->dev.parent && spi->controller->dev.parent->of_node == node));
	of_node_put(node);
	if (device->driver || (spi->mode & (SPI_CPOL | SPI_CPHA)) != SPI_MODE_3 ||
	    !controller_matches) {
		ret = -EBUSY;
		goto put_device;
	}
	for (index = 0; index < ARRAY_SIZE(lines); index++) {
		lines[index] = gpiod_get(device, names[index], GPIOD_ASIS);
		if (IS_ERR(lines[index])) {
			ret = PTR_ERR(lines[index]);
			lines[index] = NULL;
			goto release_lines;
		}
		directions[index] = gpiod_get_direction(lines[index]);
		values[index] = gpiod_get_value_cansleep(lines[index]);
		pr_info("pixel6a-gnss: %s direction=%d value=%d\n",
			names[index], directions[index], values[index]);
		if (directions[index] < 0 || values[index] < 0) {
			ret = directions[index] < 0 ? directions[index] : values[index];
			goto release_lines;
		}
		gpio_state[index] = values[index];
		gpio_direction[index] = directions[index];
	}
	if (wake) {
		/* Standby is active low. Its logical value must be one. */
		if (values[0] || values[1] != 1 || !directions[2] || !directions[3]) {
			ret = -EBUSY;
			goto release_lines;
		}
		changed = true;
		ret = gpiod_direction_output(lines[0], 0);
		if (ret)
			goto restore_lines;
		output[0] = true;
		ret = gpiod_direction_output(lines[1], 1);
		if (ret)
			goto restore_lines;
		output[1] = true;
		ret = enable_supplies(device, &supplies);
		if (ret)
			goto restore_lines;
		/* Use the stock asserted standby state before release. */
		usleep_range(1000, 2000);
		gpiod_set_value_cansleep(lines[1], 0);
		/* Stock gps.xml sets CustGpioDelayMs to 250. */
		msleep(250);
		gpiod_set_value_cansleep(lines[0], 1);
		for (index = 0; index < 2; index++) {
			int direction = gpiod_get_direction(lines[index]);
			int value = gpiod_get_value_cansleep(lines[index]);

			pr_info("pixel6a-gnss: armed %s direction=%d value=%d\n",
				names[index], direction, value);
			if (direction != 0 || value != (index == 0)) {
				ret = direction < 0 ? direction : value < 0 ? value : -EIO;
				goto restore_lines;
			}
		}
		deadline = ktime_add_ms(ktime_get(), 500);
		for (attempt = 0; attempt < 100; attempt++) {
			if (ktime_compare(ktime_get(), deadline) >= 0)
				break;
			wake_polls++;
			ret = gpiod_get_value_cansleep(lines[2]);
			if (ret < 0)
				goto restore_lines;
			if (ret) {
				handshake = true;
				break;
			}
			usleep_range(1000, 2000);
			/* Google retries MCU request after each 20 failed polls. */
			if ((attempt + 1) % 20 == 0 && attempt + 1 < 100) {
				gpiod_set_value_cansleep(lines[0], 0);
				usleep_range(1000, 2000);
				gpiod_set_value_cansleep(lines[0], 1);
				wake_pulses++;
				usleep_range(1000, 2000);
			}
		}
		ret = handshake ? 0 : -ETIMEDOUT;
		if (!ret && synchronize) {
			int attempt;

			for (attempt = 0; attempt < 3; attempt++) {
				ret = synchronize_receiver(spi);
				if (ret != -ETIMEDOUT)
					break;
			}
			if (!ret && query_version)
				ret = read_version(spi);
		} else if (!ret && receive)
			ret = read_frame(spi);
	}
restore_lines:
	if (changed) {
		if (output[0])
			gpiod_set_value_cansleep(lines[0], 0);
		if (output[1])
			gpiod_set_value_cansleep(lines[1], 1);
		for (index = 0; index < 2; index++) {
			int error = directions[index] ? gpiod_direction_input(lines[index]) :
				gpiod_direction_output(lines[index], values[index]);
			if (error && !restore_ret)
				restore_ret = error;
		}
	}
	for (index = 0; index < ARRAY_SIZE(lines); index++) {
		if (gpiod_get_direction(lines[index]) != directions[index] ||
		    (!directions[index] &&
		     gpiod_get_value_cansleep(lines[index]) != values[index]))
			restore_ret = restore_ret ? restore_ret : -EIO;
	}
	if (wake) {
		int error = restore_supplies(&supplies);

		if (error && !restore_ret)
			restore_ret = error;
	}
	restored = !restore_ret;
	if (!ret && restore_ret)
		ret = restore_ret;
	pr_info("pixel6a-gnss: handshake=%u polls=%u pulses=%u transport=%u received=%u restored=%u result=%d\n",
		handshake, wake_polls, wake_pulses, transport, received, restored, ret);
release_lines:
	for (index = 0; index < ARRAY_SIZE(lines); index++)
		if (lines[index])
			gpiod_put(lines[index]);
put_device:
	device_unlock(device);
	put_device(device);
	return ret;
}

static void __exit pixel6a_gnss_exit(void) { }
module_init(pixel6a_gnss_init);
module_exit(pixel6a_gnss_exit);
MODULE_DESCRIPTION("Manual BCM4775 handshake and bounded SSI receive test");
MODULE_LICENSE("GPL");
