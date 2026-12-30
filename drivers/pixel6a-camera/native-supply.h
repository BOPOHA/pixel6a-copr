/* SPDX-License-Identifier: GPL-2.0-only */
/* Use factory voltages and the selected sensor output order. */
static DEFINE_MUTEX(native_power_lock);
static struct i2c_client *native_pmic;
static struct gpio_desc *native_lines[3];
static unsigned int native_requested, native_matrix, native_gpio_count;
static unsigned int native_on_count, native_off_count;
static unsigned int native_owner = 3;
module_param(native_owner, uint, 0400);

static const struct camera_config *native_config(void)
{
	return &cameras[native_owner < ARRAY_SIZE(cameras) ? native_owner : sensor_index];
}
static int native_fault;
module_param(native_requested, uint, 0400);
module_param(native_matrix, uint, 0400);
module_param(native_gpio_count, uint, 0400);
module_param(native_on_count, uint, 0400);
module_param(native_off_count, uint, 0400);
module_param(native_fault, int, 0400);

static unsigned int native_target(unsigned int requested)
{
	const struct camera_config *cfg = native_config();
	return requested & BIT(1) ? cfg->masks[cfg->num_masks - 1] :
	       requested & BIT(0) ? cfg->masks[0] : 0;
}

static int native_gpio_off(void)
{
	unsigned int index;
	int ret = 0, error;

	for (index = native_gpio_count; index-- > 0;) {
		error = gpiod_set_value_cansleep(native_lines[index], 0);
		if (error && !ret)
			ret = error;
		usleep_range(index == 2 ? 10000 : 1000,
			     index == 2 ? 11000 : 2000);
	}
	if (!ret) {
		native_gpio_count = 0;
		native_off_count++;
	} else {
		native_fault = ret;
	}
	return ret;
}

static int native_gpio_on(void)
{
	const struct camera_config *cfg = native_config();
	const u16 bases[] = { 0x2000, 0x2200, 0x2300, 0x2500, 0x2700, 0x2900, 0x3100 };
	const u8 expected[] = { 130, 130, 165, 60, 140, 140, 60 };
	unsigned int index;
	u8 value;
	int ret;

	for (index = 0; index < ARRAY_SIZE(native_lines); index++) {
		/* Include a failed write in reverse cleanup. */
		native_gpio_count = index + 1;
		ret = gpiod_set_value_cansleep(native_lines[index], 1);
		if (ret)
			goto fail;
		usleep_range(index == 2 ? 10000 : 2000,
			     index == 2 ? 11000 : 3000);
	}
	ret = read_byte(native_pmic, 0x110d, &value);
	if (ret || value) {
		ret = ret ? ret : -EBUSY;
		goto fail;
	}
	for (index = 0; index < ARRAY_SIZE(bases); index++) {
		if (!(cfg->masks[cfg->num_masks - 1] & BIT(index)))
			continue;
		ret = read_byte(native_pmic, bases[index], &value);
		if (ret || value != expected[index]) {
			ret = ret ? ret : -EINVAL;
			goto fail;
		}
		if (index < 2 || index == 4 || index == 5) {
			ret = read_byte(native_pmic, bases[index] + (index < 2 ? 0x64 : 0x63), &value);
			if (ret || (value & 1) != (index < 2 ? 1 : 0)) {
				ret = ret ? ret : -EINVAL;
				goto fail;
			}
		}
	}
	native_on_count++;
	return 0;
fail:
	native_gpio_off();
	return ret;
}

static int native_write(unsigned int value)
{
	int ret = write_matrix(native_pmic, native_config(), value);

	if (!ret)
		native_matrix = value;
	return ret;
}

static int native_step(unsigned int state, unsigned int target)
{
	const struct camera_config *cfg = native_config();
	unsigned int from = 0, to = 0;

	while (from < cfg->num_masks && cfg->masks[from] != state)
		from++;
	while (to < cfg->num_masks && cfg->masks[to] != target)
		to++;
	if ((state && from == cfg->num_masks) || (target && to == cfg->num_masks))
		return -EINVAL;
	if (state == target)
		return target;
	if (!state)
		return cfg->masks[0];
	if (!target || from > to)
		return from ? cfg->masks[from - 1] : 0;
	return cfg->masks[from + 1];
}

static int native_move(unsigned int target)
{
	const u16 bases[] = { 0x2000, 0x2200, 0x2300, 0x2500, 0x2700, 0x2900, 0x3100 };
	unsigned int old = native_matrix, value, bit;
	u8 status;
	int ret, rollback, next;

	while (native_matrix != target) {
		next = native_step(native_matrix, target);
		if (next < 0)
			return next;
		value = next;
		ret = native_write(value);
		if (!ret) {
			usleep_range(1000, 2000);
			for (bit = 0; bit < ARRAY_SIZE(bases); bit++) {
				if (!(value & BIT(bit)))
					continue;
				ret = read_byte(native_pmic, bases[bit] + 0xc1, &status);
				if (ret || !(status & BIT(1))) {
					ret = ret ? ret : -EIO;
					break;
				}
			}
			if (!ret)
				continue;
		}
		/* A failed write can change the output. Reverse the checked sequence. */
		while (value != old) {
			next = native_step(value, old);
			if (next < 0) {
				native_fault = next;
				return ret;
			}
			rollback = native_write(next);
			if (rollback) {
				native_fault = rollback;
				return ret;
			}
			value = next;
			usleep_range(1000, 2000);
		}
		return ret;
	}
	return 0;
}


static int native_request(unsigned int sensor, unsigned int index, bool enabled)
{
	unsigned int next, target;
	int ret;

	if (index > 1 || sensor >= ARRAY_SIZE(cameras))
		return -EINVAL;
	mutex_lock(&native_power_lock);
	if (native_fault) {
		ret = native_fault;
		goto out;
	}
	if (native_owner != sensor) {
		if (!enabled) {
			ret = 0;
			goto out;
		}
		if (native_owner != 3) {
			ret = -EBUSY;
			goto out;
		}
		native_owner = sensor;
	}
	next = enabled ? native_requested | BIT(index) : native_requested & ~BIT(index);
	target = native_target(next);
	if (target && !native_gpio_count) {
		ret = native_gpio_on();
		if (ret)
			goto out;
	}
	ret = native_move(target);
	if (ret) {
		if (!native_requested && !native_fault && !native_matrix)
			native_gpio_off();
		goto out;
	}
	if (!target && native_gpio_count) {
		ret = native_gpio_off();
		if (ret)
			goto out;
	}
	native_requested = next;
out:
	if (!native_requested && !native_matrix && !native_gpio_count && !native_fault)
		native_owner = 3;
	mutex_unlock(&native_power_lock);
	return ret;
}

static int native_finish(void)
{
	int ret = native_fault, error;

	mutex_lock(&native_power_lock);
	if (native_gpio_count) {
		error = native_matrix ? native_move(0) : 0;
		if (!error) {
			native_requested = 0;
			error = native_gpio_off();
		}
		if (error && !ret)
			ret = error;
	}
	mutex_unlock(&native_power_lock);
	return ret;
}
