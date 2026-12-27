#include "rp2350_pinctrl.h"

#include "pinctrl.h"
#include "devicetree_generated.h"

#define RP2350_GPIO_CTRL_OFFSET(pin) ((pin) * 8U + 4U)
#define RP2350_PAD_OFFSET(pin) (4U + (pin) * 4U)

#define RP2350_PAD_OD       (1U << 7)
#define RP2350_PAD_IE       (1U << 6)
#define RP2350_PAD_DRIVE_SHIFT 4U
#define RP2350_PAD_DRIVE_MASK  (3U << RP2350_PAD_DRIVE_SHIFT)
#define RP2350_PAD_PUE      (1U << 3)
#define RP2350_PAD_PDE      (1U << 2)
#define RP2350_PAD_SCHMITT  (1U << 1)
#define RP2350_PAD_SLEWFAST (1U << 0)

#define RP2350_GPIO_CTRL_FUNC_MASK 0x1FU

static struct rp2350_pinctrl rp2350_pinctrl_device;

static int validate_pin(uint32_t pin)
{
    return pin < RP2350_PINCTRL_MAX_PINS ? 0 : -1;
}

static int get_device(struct rp2350_pinctrl **device)
{
    if (!device) {
        return -1;
    }

    if (!rp2350_pinctrl_device.io_bank
        || !rp2350_pinctrl_device.pads_bank) {
        if (rp2350_pinctrl_init(&rp2350_pinctrl_device) != 0) {
            return -1;
        }
    }

    *device = &rp2350_pinctrl_device;
    return 0;
}

int rp2350_pinctrl_init(struct rp2350_pinctrl *pinctrl)
{
    if (!pinctrl) {
        return -1;
    }

#ifdef DT_ALIAS_IO_BANK0
    pinctrl->io_bank =
        (volatile uint32_t *)DT_REG_ADDR(DT_ALIAS_IO_BANK0);
#else
    pinctrl->io_bank = (volatile uint32_t *)0x40028000u;
#endif

#ifdef DT_ALIAS_PADS_BANK0
    pinctrl->pads_bank =
        (volatile uint32_t *)DT_REG_ADDR(DT_ALIAS_PADS_BANK0);
#else
    pinctrl->pads_bank = (volatile uint32_t *)0x40038000u;
#endif

    return 0;
}

int pinctrl_set_function(uint32_t pin, uint32_t function)
{
    struct rp2350_pinctrl *device;

    if (validate_pin(pin) != 0
        || function > RP2350_GPIO_CTRL_FUNC_MASK) {
        return -1;
    }
    if (get_device(&device) != 0) {
        return -1;
    }

    volatile uint32_t *control =
        device->io_bank + RP2350_GPIO_CTRL_OFFSET(pin) / 4U;
    *control = (*control & ~RP2350_GPIO_CTRL_FUNC_MASK) | function;
    return 0;
}

int pinctrl_get_function(uint32_t pin, uint32_t *function)
{
    struct rp2350_pinctrl *device;

    if (!function || validate_pin(pin) != 0) {
        return -1;
    }
    if (get_device(&device) != 0) {
        return -1;
    }

    volatile uint32_t *control =
        device->io_bank + RP2350_GPIO_CTRL_OFFSET(pin) / 4U;
    *function = *control & RP2350_GPIO_CTRL_FUNC_MASK;
    return 0;
}

int pinctrl_configure(const struct pinctrl_config *config)
{
    struct rp2350_pinctrl *device;
    uint32_t pad_value;
    volatile uint32_t *pad;

    if (!config || validate_pin(config->pin) != 0) {
        return -1;
    }
    if (config->drive_strength > PINCTRL_DRIVE_12MA) {
        return -1;
    }
    if (get_device(&device) != 0) {
        return -1;
    }
    if (pinctrl_set_function(config->pin, config->function) != 0) {
        return -1;
    }

    pad = device->pads_bank + RP2350_PAD_OFFSET(config->pin) / 4U;
    pad_value = *pad;
    pad_value &= ~(RP2350_PAD_OD
                   | RP2350_PAD_IE
                   | RP2350_PAD_DRIVE_MASK
                   | RP2350_PAD_PUE
                   | RP2350_PAD_PDE
                   | RP2350_PAD_SCHMITT
                   | RP2350_PAD_SLEWFAST);

    pad_value |= (uint32_t)config->drive_strength
                 << RP2350_PAD_DRIVE_SHIFT;

    if (config->bias & PINCTRL_BIAS_PULL_UP) {
        pad_value |= RP2350_PAD_PUE;
    }
    if (config->bias & PINCTRL_BIAS_PULL_DOWN) {
        pad_value |= RP2350_PAD_PDE;
    }
    if (config->flags & PINCTRL_SLEW_FAST) {
        pad_value |= RP2350_PAD_SLEWFAST;
    }
    if (config->flags & PINCTRL_SCHMITT_ENABLE) {
        pad_value |= RP2350_PAD_SCHMITT;
    }
    if (config->flags & PINCTRL_INPUT_ENABLE) {
        pad_value |= RP2350_PAD_IE;
    }
    if ((config->flags & PINCTRL_OUTPUT_DISABLE)
        || (config->flags & PINCTRL_OPEN_DRAIN)) {
        pad_value |= RP2350_PAD_OD;
    }

    *pad = pad_value;
    return 0;
}

int pinctrl_configure_state(const struct pinctrl_state *state)
{
    if (!state || !state->configs) {
        return -1;
    }

    for (uint32_t index = 0; index < state->count; ++index) {
        if (pinctrl_configure(&state->configs[index]) != 0) {
            return -1;
        }
    }
    return 0;
}
