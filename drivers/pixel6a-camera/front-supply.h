/* SPDX-License-Identifier: GPL-2.0-only */
/* Use fixed front-camera voltages and the checked output order. */
static DEFINE_MUTEX(front_power_lock);
static struct i2c_client *front_pmic;
static struct gpio_desc *front_lines[3];
static unsigned int front_requested, front_matrix, front_gpio_count;
static unsigned int front_on_count, front_off_count;
static int front_fault;
module_param(front_requested, uint, 0400);
module_param(front_matrix, uint, 0400);
module_param(front_gpio_count, uint, 0400);
module_param(front_on_count, uint, 0400);
module_param(front_off_count, uint, 0400);
module_param(front_fault, int, 0400);

static unsigned int front_target(unsigned int requested)
{
	return requested & BIT(1) ? 0x12 : requested & BIT(0) ? 2 : 0;
}

static int front_gpio_off(void)
{
	unsigned int index;
	int ret = 0, error;

	for (index = front_gpio_count; index-- > 0;) {
		error = gpiod_set_value_cansleep(front_lines[index], 0);
		if (error && !ret)
			ret = error;
		usleep_range(index == 2 ? 10000 : 1000,
			     index == 2 ? 11000 : 2000);
	}
	if (!ret) {
		front_gpio_count = 0;
		front_off_count++;
	} else {
		front_fault = ret;
	}
	return ret;
}

static int front_gpio_on(void)
{
	const u16 registers[] = { 0x110d, 0x2200, 0x2264, 0x2700, 0x2763 };
	const u8 expected[] = { 0, 130, 1, 140, 0 };
	unsigned int index;
	u8 value;
	int ret;

	for (index = 0; index < ARRAY_SIZE(front_lines); index++) {
		/* Include a failed write in reverse cleanup. */
		front_gpio_count = index + 1;
		ret = gpiod_set_value_cansleep(front_lines[index], 1);
		if (ret)
			goto fail;
		usleep_range(index == 2 ? 10000 : 2000,
			     index == 2 ? 11000 : 3000);
	}
	for (index = 0; index < ARRAY_SIZE(registers); index++) {
		ret = read_byte(front_pmic, registers[index], &value);
		if (ret)
			goto fail;
		if (index == 2 || index == 4)
			value &= 1;
		if (value != expected[index]) {
			ret = -EINVAL;
			goto fail;
		}
	}
	front_on_count++;
	return 0;
fail:
	front_gpio_off();
	return ret;
}

static int front_write(unsigned int value)
{
	int ret = write_matrix(front_pmic, &cameras[0], value);

	if (!ret)
		front_matrix = value;
	return ret;
}

static int front_move(unsigned int target)
{
	unsigned int old = front_matrix, value;
	u8 status;
	int ret, rollback;

	while (front_matrix != target) {
		if (front_matrix < target)
			value = front_matrix ? 0x12 : 2;
		else
			value = front_matrix == 0x12 ? 2 : 0;
		ret = front_write(value);
		if (!ret) {
			usleep_range(1000, 2000);
			if (value) {
				ret = read_byte(front_pmic, value == 2 ? 0x22c1 : 0x27c1, &status);
				if (!ret && !(status & BIT(1)))
					ret = -EIO;
			}
			if (!ret)
				continue;
		}
		/* A failed transfer can still change the output. Restore the old state. */
		rollback = front_write(old);
		if (rollback)
			front_fault = rollback;
		return ret;
	}
	return 0;
}

static int front_request(unsigned int index, bool enabled)
{
	unsigned int next, target;
	int ret;

	if (index > 1)
		return -EINVAL;
	mutex_lock(&front_power_lock);
	if (front_fault) {
		ret = front_fault;
		goto out;
	}
	next = enabled ? front_requested | BIT(index) : front_requested & ~BIT(index);
	target = front_target(next);
	if (target && !front_gpio_count) {
		ret = front_gpio_on();
		if (ret)
			goto out;
	}
	ret = front_move(target);
	if (ret) {
		if (!front_requested && !front_fault && !front_matrix)
			front_gpio_off();
		goto out;
	}
	if (!target && front_gpio_count) {
		ret = front_gpio_off();
		if (ret)
			goto out;
	}
	front_requested = next;
out:
	mutex_unlock(&front_power_lock);
	return ret;
}

static int front_finish(void)
{
	int ret = front_fault, error;

	mutex_lock(&front_power_lock);
	if (front_gpio_count) {
		error = front_matrix ? front_write(0) : 0;
		if (!error) {
			front_requested = 0;
			error = front_gpio_off();
		}
		if (error && !ret)
			ret = error;
	}
	mutex_unlock(&front_power_lock);
	return ret;
}
