// SPDX-License-Identifier: GPL-2.0-only
/* Read the S2MPG10 RTC. Do not set time, alarms, or reset controls. */
#include <linux/delay.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_platform.h>
#include <linux/platform_device.h>
#include <linux/regmap.h>

#define RTC_CTRL 0
#define RTC_UPDATE 1
#define RTC_SECONDS 6
#define RTC_READ_UPDATE BIT(0)
#define RTC_WRITE_UPDATE (BIT(1) | BIT(4))

static bool enable, latch, advancing, valid;
module_param(enable, bool, 0400);
module_param(latch, bool, 0400);
module_param(advancing, bool, 0400);
module_param(valid, bool, 0400);
MODULE_PARM_DESC(latch, "Allow the stock read latch operation on RTC_UPDATE only");
static unsigned int control, first[7], second[7];
module_param(control, uint, 0400);
module_param_array(first, uint, NULL, 0400);
module_param_array(second, uint, NULL, 0400);
static char timestamp[32] = "unverified";
module_param_string(timestamp, timestamp, sizeof(timestamp), 0400);

static int read_sample(struct regmap *map, u8 sample[7])
{
	unsigned int update;
	int ret;

	if (latch) {
		ret = regmap_read(map, RTC_UPDATE, &update);
		if (ret)
			return ret;
		if (update & RTC_WRITE_UPDATE)
			return -EBUSY;
		ret = regmap_write(map, RTC_UPDATE, update & ~RTC_READ_UPDATE);
		if (ret)
			return ret;
		usleep_range(50, 100);
		ret = regmap_write(map, RTC_UPDATE, update | RTC_READ_UPDATE);
		if (ret)
			return ret;
		usleep_range(1000, 1100);
	}
	return regmap_bulk_read(map, RTC_SECONDS, sample, 7);
}

static void decode_sample(const u8 data[7])
{
	static const unsigned int month_days[] = {
		31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31
	};
	unsigned int sec = data[0] & 0x7f, min = data[1] & 0x7f;
	unsigned int hour = data[2] & 0x1f, day = data[4] & 0x1f;
	unsigned int month = data[5] & 0x0f, year = 2000 + (data[6] & 0x7f);
	unsigned int days;

	/* Decode only the stock binary 24-hour mode. Keep other modes raw. */
	if ((control & 3) != 2 || sec > 59 || min > 59 || hour > 23 ||
	    !month || month > 12 || !day || !data[3] ||
	    (data[3] & ~0x7f) || (data[3] & (data[3] - 1)))
		return;
	days = month_days[month - 1];
	if (month == 2 && !(year % 4) && (year % 100 || !(year % 400)))
		days++;
	if (day > days)
		return;
	valid = true;
	snprintf(timestamp, sizeof(timestamp), "%04u-%02u-%02u %02u:%02u:%02u",
		 year, month, day, hour, min, sec);
}

static int __init pixel6a_rtc_init(void)
{
	struct platform_device *device;
	struct device_node *node;
	struct regmap *map;
	u8 samples[2][7];
	unsigned int index;
	int ret;

	if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
		return -ENODEV;
	node = of_find_compatible_node(NULL, NULL, "samsung,s2mpg10-pmic");
	if (!node)
		return -ENODEV;
	device = of_find_device_by_node(node);
	of_node_put(node);
	if (!device)
		return -ENODEV;
	/* The native PMIC driver owns IPC routing and register access locks. */
	map = dev_get_regmap(&device->dev, "rtc");
	if (!map) {
		ret = -ENODEV;
		goto put_device;
	}
	ret = regmap_read(map, RTC_CTRL, &control);
	if (ret)
		goto put_device;
	ret = read_sample(map, samples[0]);
	if (ret)
		goto put_device;
	msleep(1100);
	ret = read_sample(map, samples[1]);
	if (ret)
		goto put_device;
	for (index = 0; index < 7; index++) {
		first[index] = samples[0][index];
		second[index] = samples[1][index];
	}
	decode_sample(samples[1]);
	advancing = valid && (samples[0][0] != samples[1][0]);
	pr_info("pixel6a-rtc: control=%u latch=%u valid=%u advancing=%u time=%s\n",
		control, latch, valid, advancing, timestamp);
put_device:
	put_device(&device->dev);
	return ret;
}

static void __exit pixel6a_rtc_exit(void) { }
module_init(pixel6a_rtc_init);
module_exit(pixel6a_rtc_exit);
MODULE_DESCRIPTION("Manual S2MPG10 RTC snapshot and read latch test");
MODULE_LICENSE("GPL");
