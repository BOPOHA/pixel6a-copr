// SPDX-License-Identifier: GPL-2.0-only
/* Use the native S2MPG10 RTC. Writes require explicit options. */
#include <linux/delay.h>
#include <linux/interrupt.h>
#include <linux/mfd/samsung/s2mpg10.h>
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
#define RTC_ALARM_UPDATE BIT(4)
#define RTC_ALARM0 13
#define RTC_COMPARE BIT(7)
#define RTC_WRITE_UPDATE (RTC_TIME_UPDATE | RTC_ALARM_UPDATE)

static bool enable, latch, advancing, valid, interface, write_time;
static DEFINE_MUTEX(rtc_lock);
module_param(write_time, bool, 0400);
MODULE_PARM_DESC(write_time, "Allow checked calendar writes through the RTC class");
static bool alarm, wake_alarm, registered;
static unsigned long alarm_events;
static int alarm_irq;
module_param(alarm, bool, 0400);
module_param(wake_alarm, bool, 0400);
MODULE_PARM_DESC(wake_alarm, "Allow RTC alarms to wake the system");
module_param(alarm_events, ulong, 0400);
module_param(alarm_irq, int, 0400);
MODULE_PARM_DESC(alarm, "Allow checked alarm writes and the native alarm IRQ");
struct pixel6a_rtc {
	struct regmap *map, *pmic;
	struct rtc_device *rtc;
	int irq;
	bool saved, pending, ready;
	u8 original[7];
};
module_param(enable, bool, 0400);
module_param(interface, bool, 0400);
MODULE_PARM_DESC(interface, "Register the RTC class after valid advancing samples");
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
	struct regmap *map = ((struct pixel6a_rtc *)dev_get_drvdata(device))->map;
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
	struct regmap *map = ((struct pixel6a_rtc *)dev_get_drvdata(device))->map;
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

static int read_alarm_bytes(struct regmap *map, u8 data[7])
{
	unsigned int value;
	int index, ret;

	/* Read hardware without a global cache mode change. */
	for (index = 0; index < 7; index++) {
		ret = regmap_read_bypassed(map, RTC_ALARM0 + index, &value);
		if (ret)
			return ret;
		data[index] = value;
	}
	return 0;
}

static int commit_alarm(struct pixel6a_rtc *ctx, const u8 data[7])
{
	unsigned int update;
	u8 actual[7];
	int ret, attempt;

	ret = regmap_read(ctx->map, RTC_UPDATE, &update);
	if (ret)
		return ret;
	if (update & RTC_WRITE_UPDATE)
		return -EBUSY;
	ret = regmap_bulk_write(ctx->map, RTC_ALARM0, data, 7);
	if (ret)
		return ret;
	ret = regmap_write(ctx->map, RTC_UPDATE, update & ~RTC_ALARM_UPDATE);
	if (ret)
		return ret;
	usleep_range(50, 100);
	ret = regmap_write(ctx->map, RTC_UPDATE, update | RTC_ALARM_UPDATE);
	if (ret)
		return ret;
	for (attempt = 0; attempt < 20; attempt++) {
		usleep_range(1000, 1100);
		ret = regmap_read(ctx->map, RTC_UPDATE, &update);
		if (ret)
			return ret;
		if (!(update & RTC_WRITE_UPDATE))
			break;
	}
	if (attempt == 20)
		return -ETIMEDOUT;
	ret = read_alarm_bytes(ctx->map, actual);
	if (ret)
		return ret;
	return memcmp(actual, data, 7) ? -EIO : 0;
}

static void set_compare(u8 data[7], bool enabled)
{
	int index;

	for (index = 0; index < 7; index++) {
		data[index] &= ~RTC_COMPARE;
		if (enabled && index != 3)
			data[index] |= RTC_COMPARE;
	}
}

static int encode_alarm(const struct rtc_time *time, u8 data[7])
{
	struct rtc_time checked = *time;

	if (rtc_valid_tm(&checked) ||
	    time->tm_year < 100 || time->tm_year > 227)
		return -EINVAL;
	rtc_time64_to_tm(rtc_tm_to_time64(&checked), &checked);
	data[0] = checked.tm_sec;
	data[1] = checked.tm_min;
	data[2] = checked.tm_hour | (checked.tm_hour >= 12 ? BIT(6) : 0);
	data[3] = BIT(checked.tm_wday);
	data[4] = checked.tm_mday;
	data[5] = checked.tm_mon + 1;
	data[6] = checked.tm_year - 100;
	return 0;
}

static int pixel6a_read_alarm(struct device *device, struct rtc_wkalrm *value)
{
	struct pixel6a_rtc *ctx = dev_get_drvdata(device);
	unsigned int ctrl, status;
	u8 data[7], sample[7];
	int ret, index;

	mutex_lock(&rtc_lock);
	ret = regmap_read(ctx->map, RTC_CTRL, &ctrl);
	if (ret)
		goto out;
	ret = read_sample(ctx->map, sample);
	if (ret)
		goto out;
	ret = read_alarm_bytes(ctx->map, data);
	if (ret)
		goto out;
	value->enabled = false;
	for (index = 0; index < 7; index++)
		value->enabled |= !!(data[index] & RTC_COMPARE);
	/* Alarm matching does not use the weekday field. */
	data[3] = BIT(0);
	ret = decode_time(ctrl, data, &value->time);
	if (ret && !value->enabled)
		ret = decode_time(ctrl, sample, &value->time);
	if (ret)
		goto out;
	rtc_time64_to_tm(rtc_tm_to_time64(&value->time), &value->time);
	ret = regmap_read(ctx->pmic, S2MPG10_PMIC_STATUS2, &status);
	if (!ret)
		value->pending = ctx->pending || !!(status & BIT(2));
out:
	mutex_unlock(&rtc_lock);
	return ret;
}

static int pixel6a_set_alarm(struct device *device, struct rtc_wkalrm *value)
{
	struct pixel6a_rtc *ctx = dev_get_drvdata(device);
	u8 data[7];
	int ret;

	if (!alarm)
		return -EPERM;
	ret = encode_alarm(&value->time, data);
	if (ret)
		return ret;
	mutex_lock(&rtc_lock);
	set_compare(data, false);
	ret = commit_alarm(ctx, data);
	if (!ret && value->enabled) {
		set_compare(data, true);
		ret = commit_alarm(ctx, data);
		if (ret) {
			int disable_ret;

			set_compare(data, false);
			disable_ret = commit_alarm(ctx, data);
			if (disable_ret)
				dev_err(device, "Cannot disable the failed RTC alarm: %d.\n", disable_ret);
		}
	}
	if (!ret)
		ctx->pending = false;
	mutex_unlock(&rtc_lock);
	return ret;
}

static int pixel6a_alarm_irq_enable(struct device *device, unsigned int enabled)
{
	struct pixel6a_rtc *ctx = dev_get_drvdata(device);
	u8 data[7];
	int ret;

	if (!alarm)
		return -EPERM;
	mutex_lock(&rtc_lock);
	ret = read_alarm_bytes(ctx->map, data);
	if (!ret) {
		set_compare(data, enabled);
		ret = commit_alarm(ctx, data);
	}
	mutex_unlock(&rtc_lock);
	return ret;
}

static irqreturn_t pixel6a_alarm_interrupt(int irq, void *data)
{
	struct pixel6a_rtc *ctx = data;

	mutex_lock(&rtc_lock);
	ctx->pending = true;
	WRITE_ONCE(alarm_events, READ_ONCE(alarm_events) + 1);
	mutex_unlock(&rtc_lock);
	if (READ_ONCE(ctx->ready))
		rtc_update_irq(ctx->rtc, 1, RTC_IRQF | RTC_AF);
	return IRQ_HANDLED;
}

static const struct rtc_class_ops pixel6a_rtc_ops = {
	.read_time = pixel6a_read_time,
	.set_time = pixel6a_set_time,
	.read_alarm = pixel6a_read_alarm,
	.set_alarm = pixel6a_set_alarm,
	.alarm_irq_enable = pixel6a_alarm_irq_enable,
};

static void restore_alarm(struct device *device, struct pixel6a_rtc *ctx)
{
	int ret;

	if (!ctx->saved)
		return;
	mutex_lock(&rtc_lock);
	ret = commit_alarm(ctx, ctx->original);
	mutex_unlock(&rtc_lock);
	if (ret)
		dev_err(device, "Cannot restore the saved RTC alarm: %d.\n", ret);
}

static int pixel6a_rtc_probe(struct platform_device *device)
{
	struct pixel6a_rtc *ctx;
	u8 disabled[7];
	int ret;

	ctx = devm_kzalloc(&device->dev, sizeof(*ctx), GFP_KERNEL);
	if (!ctx)
		return -ENOMEM;
	ctx->map = dev_get_regmap(device->dev.parent, "rtc");
	ctx->pmic = dev_get_regmap(device->dev.parent, "pmic");
	if (!ctx->map || !ctx->pmic)
		return -ENODEV;
	ctx->rtc = devm_rtc_allocate_device(&device->dev);
	if (IS_ERR(ctx->rtc))
		return PTR_ERR(ctx->rtc);
	platform_set_drvdata(device, ctx);
	ctx->rtc->ops = &pixel6a_rtc_ops;
	ctx->rtc->range_min = mktime64(2000, 1, 1, 0, 0, 0);
	ctx->rtc->range_max = mktime64(2127, 12, 31, 23, 59, 59);
	if (!alarm) {
		clear_bit(RTC_FEATURE_ALARM, ctx->rtc->features);
	} else {
		ctx->irq = platform_get_irq_byname(device, "alarm");
		if (ctx->irq < 0)
			return ctx->irq;
		alarm_irq = ctx->irq;
		ret = read_alarm_bytes(ctx->map, ctx->original);
		if (ret)
			return ret;
		ctx->saved = true;
		memcpy(disabled, ctx->original, 7);
		set_compare(disabled, false);
		ret = commit_alarm(ctx, disabled);
		if (ret)
			goto restore;
		ret = devm_request_threaded_irq(&device->dev, ctx->irq, NULL,
				pixel6a_alarm_interrupt, 0, "pixel6a-rtc-alarm", ctx);
		if (ret)
			goto restore;
		if (wake_alarm) {
			ret = devm_device_init_wakeup(&device->dev);
			if (ret)
				goto free_irq;
		}
	}
	ret = devm_rtc_register_device(ctx->rtc);
	if (ret)
		goto free_irq;
	WRITE_ONCE(ctx->ready, true);
	return 0;
free_irq:
	if (alarm)
		devm_free_irq(&device->dev, ctx->irq, ctx);
restore:
	restore_alarm(&device->dev, ctx);
	return ret;
}

static void pixel6a_rtc_remove(struct platform_device *device)
{
	struct pixel6a_rtc *ctx = platform_get_drvdata(device);

	WRITE_ONCE(ctx->ready, false);
	if (alarm)
		devm_free_irq(&device->dev, ctx->irq, ctx);
	restore_alarm(&device->dev, ctx);
}

static int pixel6a_rtc_suspend(struct device *device)
{
	struct pixel6a_rtc *ctx = dev_get_drvdata(device);

	return alarm && device_may_wakeup(device) ? enable_irq_wake(ctx->irq) : 0;
}

static int pixel6a_rtc_resume(struct device *device)
{
	struct pixel6a_rtc *ctx = dev_get_drvdata(device);

	return alarm && device_may_wakeup(device) ? disable_irq_wake(ctx->irq) : 0;
}

static DEFINE_SIMPLE_DEV_PM_OPS(pixel6a_rtc_pm, pixel6a_rtc_suspend, pixel6a_rtc_resume);
static const struct platform_device_id pixel6a_rtc_ids[] = {
	{ "s2mpg10-rtc" },
	{ }
};

static struct platform_driver pixel6a_rtc_driver = {
	.probe = pixel6a_rtc_probe,
	.remove = pixel6a_rtc_remove,
	.id_table = pixel6a_rtc_ids,
	.driver = {
		.name = "pixel6a-rtc",
		.probe_type = PROBE_FORCE_SYNCHRONOUS,
		.pm = pm_sleep_ptr(&pixel6a_rtc_pm),
	},
};

static int match_native_rtc(struct device *device, const void *unused)
{
	return device->bus == &platform_bus_type &&
		!strcmp(to_platform_device(device)->name, "s2mpg10-rtc");
}

static int register_interface(struct device *parent)
{
	struct device *child;
	int ret;

	child = device_find_child(parent, NULL, match_native_rtc);
	if (!child)
		return -ENODEV;
	ret = platform_driver_register(&pixel6a_rtc_driver);
	if (!ret && child->driver != &pixel6a_rtc_driver.driver) {
		platform_driver_unregister(&pixel6a_rtc_driver);
		ret = -ENODEV;
	}
	registered = !ret;
	put_device(child);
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
	if ((interface && !latch) || ((write_time || alarm) && !interface) ||
	    (wake_alarm && !alarm))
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
	if (registered)
		platform_driver_unregister(&pixel6a_rtc_driver);
}
module_init(pixel6a_rtc_init);
module_exit(pixel6a_rtc_exit);
MODULE_DESCRIPTION("S2MPG10 RTC time and checked alarms on the native PMIC child");
MODULE_LICENSE("GPL");
