// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/of.h>
#include <linux/spi/spi.h>
#include <sound/soc.h>

static bool enable;
module_param(enable, bool, 0400);
static struct device *amp_devices[2];
static struct snd_soc_component *amp_components[2];

static void pixel6a_speaker_dsp_stop(void)
{
    int i;

    for (i = 1; i >= 0; i--) {
        if (amp_components[i]) {
            struct snd_soc_dapm_context *dapm =
                snd_soc_component_to_dapm(amp_components[i]);
            snd_soc_dapm_disable_pin(dapm, "DSP1");
            snd_soc_dapm_enable_pin(dapm, "DSP1");
            snd_soc_dapm_sync(dapm);
            amp_components[i] = NULL;
        }
        if (amp_devices[i]) {
            put_device(amp_devices[i]);
            amp_devices[i] = NULL;
        }
    }
}

static int __init pixel6a_speaker_dsp_init(void)
{
    int i, ret;

    if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
        return -ENODEV;
    for (i = 0; i < 2; i++) {
        struct device_node *node;
        struct snd_soc_dapm_context *dapm;
        char path[96];

        snprintf(path, sizeof(path),
                 "/soc@0/usi@10d600c0/spi@10d60000/amplifier@%d", i);
        node = of_find_node_by_path(path);
        if (!node) { ret = -ENODEV; goto err; }
        amp_devices[i] = bus_find_device_by_of_node(&spi_bus_type, node);
        of_node_put(node);
        if (!amp_devices[i]) { ret = -ENODEV; goto err; }
        amp_components[i] = snd_soc_lookup_component(amp_devices[i], NULL);
        if (!amp_components[i]) { ret = -EPROBE_DEFER; goto err; }
        dapm = snd_soc_component_to_dapm(amp_components[i]);
        ret = snd_soc_dapm_force_enable_pin(dapm, "DSP1");
        if (ret) goto err;
        ret = snd_soc_dapm_sync(dapm);
        if (ret) goto err;
    }
    return 0;
err:
    pixel6a_speaker_dsp_stop();
    return ret;
}

module_init(pixel6a_speaker_dsp_init);
module_exit(pixel6a_speaker_dsp_stop);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Bluejay protected DSP test without amplifier output");
