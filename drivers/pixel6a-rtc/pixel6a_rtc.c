// SPDX-License-Identifier: GPL-2.0-only
/* Read the S2MPG10 RTC. Allow checked calendar writes only by request. */
#include <linux/delay.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/mutex.h>
#include <linux/of_platform.h>
#include <linux/platform_device.h>
#include <linux/regmap.h>
#include <linux/rtc.h>

#define RTC_CTRL 0
#define RTC_UPDATE 1
#define RTC_SECONDS 6
#define RTC_READ_UPDATE BIT(0)
#define RTC_TIME_UPDATE BIT(1)
#define RTC_WRITE_UPDATE (RTC_TIME_UPDATE | BIT(4))

static bool enable, latch, advancing, valid, interface, write_time;
static DEFINE_MUTEX(rtc_lock);
module_param(write_time, bool, 0400);
MODULE_PARM_DESC(write_time, "Allow checked calendar writes through the RTC class");
static struct platform_device *rtc_device;
module_param(enable, bool, 0400);
module_param(interface, bool, 0400);
MODULE_PARM_DESC(interface, "Register a read-only RTC class device after valid advancing samples");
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

static int decode_time(unsigned int ctrl, const u8 data[7], struct rtc_time *time)
{
	/* Decode only the checked binary 24-hour mode and one weekday bit. */
	if ((ctrl & 3) != 2 || !data[3] || (data[3] & ~0x7f) ||
	    (data[3] & (data[3] - 1)))
		return -EINVAL;
	memset(time, 0, sizeof(*time));
	time->tm_sec = data[0] & 0x7f;
	time->tm_min = data[1] & 0x7f;
	time->tm_hour = data[2] & 0x1f;
	time->tm_wday = __ffs(data[3]);
	time->tm_mday = data[4] & 0x1f;
	time->tm_mon = (data[5] & 0x0f) - 1;
	time->tm_year = 100 + (data[6] & 0x7f);
	if (rtc_valid_tm(time))
		return -EINVAL;
	time->tm_yday = rtc_year_days(time->tm_mday, time->tm_mon, time->tm_year + 1900);
	return 0;
}

static int pixel6a_read_time(struct device *device, struct rtc_time *time)
{
	struct regmap *map = dev_get_drvdata(device);
	unsigned int ctrl;
	u8 sample[7];
	int ret;

	mutex_lock(&rtc_lock);
	ret = regmap_read(map, RTC_CTRL, &ctrl);
	if (!ret)
		ret = read_sample(map, sample);
	if (!ret)
		ret = decode_time(ctrl, sample, time);
	mutex_unlock(&rtc_lock);
	return ret;
}

static int pixel6a_set_time(struct device *device, struct rtc_time *time)
{
	struct regmap *map = dev_get_drvdata(device);
	struct rtc_time checked;
	unsigned int ctrl, update;
	u8 sample[7];
	int ret;

	if (!write_time)
		return -EPERM;
	if (rtc_valid_tm(time) || time->tm_year < 100 || time->tm_year > 227)
		return -EINVAL;
	/* Calculate the weekday from the checked date. */
	rtc_time64_to_tm(rtc_tm_to_time64(time), &checked);
	sample[0] = checked.tm_sec;
	sample[1] = checked.tm_min;
	sample[2] = checked.tm_hour | (checked.tm_hour >= 12 ? BIT(6) : 0);
	sample[3] = BIT(checked.tm_wday);
	sample[4] = checked.tm_mday;
	sample[5] = checked.tm_mon + 1;
	sample[6] = checked.tm_year - 100;

	mutex_lock(&rtc_lock);
	ret = regmap_read(map, RTC_CTRL, &ctrl);
	if (ret)
		goto out;
	if ((ctrl & 3) != 2) {
		ret = -EINVAL;
		goto out;
	}
	ret = regmap_read(map, RTC_UPDATE, &update);
	if (ret)
		goto out;
	if (update & RTC_WRITE_UPDATE) {
		ret = -EBUSY;
		goto out;
	}
	/* Write only the seven calendar bytes and the stock time-update bit. */
	ret = regmap_bulk_write(map, RTC_SECONDS, sample, sizeof(sample));
	if (ret)
		goto out;
	ret = regmap_write(map, RTC_UPDATE, update & ~RTC_TIME_UPDATE);
	if (ret)
		goto out;
	usleep_range(50, 100);
	ret = regmap_write(map, RTC_UPDATE, update | RTC_TIME_UPDATE);
	if (!ret)
		usleep_range(1000, 1100);
out:
	mutex_unlock(&rtc_lock);
	return ret;
}

static const struct rtc_class_ops pixel6a_rtc_ops = {
	.read_time = pixel6a_read_time,
	.set_time = pixel6a_set_time,
};

static int pixel6a_rtc_probe(struct platform_device *device)
{
	struct regmap *map = dev_get_regmap(device->dev.parent, "rtc");
	struct rtc_device *rtc;

	if (!map)
		return -ENODEV;
	rtc = devm_rtc_allocate_device(&device->dev);
	if (IS_ERR(rtc))
		return PTR_ERR(rtc);
	platform_set_drvdata(device, map);
	rtc->ops = &pixel6a_rtc_ops;
	rtc->range_min = mktime64(2000, 1, 1, 0, 0, 0);
	rtc->range_max = mktime64(2127, 12, 31, 23, 59, 59);
	clear_bit(RTC_FEATURE_ALARM, rtc->features);
	return devm_rtc_register_device(rtc);
}

static struct platform_driver pixel6a_rtc_driver = {
	.probe = pixel6a_rtc_probe,
	.driver = {
		.name = "pixel6a-rtc-readonly",
		.probe_type = PROBE_FORCE_SYNCHRONOUS,
	},
};

static int register_interface(struct device *parent)
{
	int ret;

	ret = platform_driver_register(&pixel6a_rtc_driver);
	if (ret)
		return ret;
	rtc_device = platform_device_alloc("pixel6a-rtc-readonly", PLATFORM_DEVID_NONE);
	if (!rtc_device) {
		ret = -ENOMEM;
		goto unregister_driver;
	}
	rtc_device->dev.parent = parent;
	ret = platform_device_add(rtc_device);
	if (ret) {
		platform_device_put(rtc_device);
		goto unregister_driver;
	}
	if (!rtc_device->dev.driver) {
		platform_device_unregister(rtc_device);
		ret = -ENODEV;
		goto unregister_driver;
	}
	return 0;
unregister_driver:
	rtc_device = NULL;
	platform_driver_unregister(&pixel6a_rtc_driver);
	return ret;
}

static int __init pixel6a_rtc_init(void)
{
	struct platform_device *device;
	struct device_node *node;
	struct regmap *map;
	u8 samples[2][7];
	struct rtc_time time;
	unsigned int index;
	int ret;

	if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
		return -ENODEV;
	if ((interface && !latch) || (write_time && !interface))
		return -EINVAL;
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
	valid = !decode_time(control, samples[1], &time);
	if (valid)
		snprintf(timestamp, sizeof(timestamp), "%04d-%02d-%02d %02d:%02d:%02d",
			 time.tm_year + 1900, time.tm_mon + 1, time.tm_mday,
			 time.tm_hour, time.tm_min, time.tm_sec);
	advancing = valid && (samples[0][0] != samples[1][0]);
	pr_info("pixel6a-rtc: control=%u latch=%u valid=%u advancing=%u time=%s\n",
		control, latch, valid, advancing, timestamp);
	if (interface)
		ret = valid && advancing ? register_interface(&device->dev) : -EINVAL;
put_device:
	put_device(&device->dev);
	return ret;
}

static void __exit pixel6a_rtc_exit(void)
{
	if (rtc_device) {
		platform_device_unregister(rtc_device);
		platform_driver_unregister(&pixel6a_rtc_driver);
	}
}
module_init(pixel6a_rtc_init);
module_exit(pixel6a_rtc_exit);
MODULE_DESCRIPTION("S2MPG10 RTC snapshots and optional checked calendar writes");
MODULE_LICENSE("GPL");
