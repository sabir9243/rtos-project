#include "rp2350_pinctrl.h"

#include "pinctrl.h"
#include "devicetree_generated.h"

#define RP2350_PADS_GPIO_OFFSET 4U
#define RP2350_GPIO_CTRL_OFFSET(pin) ((pin) * 8U + 4U)

#define RP2350_PAD_OD       (1U << 7)
#define RP2350_PAD_IE       (1U << 6)
#define RP2350_PAD_DRIVE_SHIFT 4U
#define RP2350_PAD_DRIVE_MASK  (3U << RP2350_PAD_DRIVE_SHIFT)
#define RP2350_PAD_PUE      (1U << 3)
#define RP2350_PAD_PDE      (1U << 2)
#define RP2350_PAD_SCHMITT  (1U << 1)
#define RP2350_PAD_SLEWFAST (1U << 0)

#define RP2350_GPIO_CTRL_FUNC_MASK 0x1FU
#define RP2350_GPIO_CTRL_OEOVER_SHIFT 12U
#define RP2350_GPIO_CTRL_OUTOVER_SHIFT 8U

static struct rp2350_pinctrl rp2350_pinctrl_device;

static int validate_pin(uint32_t pin)
{
    return pin < RP2350_PINCTRL_MAX_PINS ? 0 : -1;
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
    if (validate_pin(pin) != 0 || function > RP2350_GPIO_CTRL_FUNC_MASK) {
        return -1;
    }
    if (!rp2350_pinctrl_device.io_bank &&
        rp2350_pinctrl_init(&rp2350_pinctrl_device) != 0) {
        return -1;
    }

    volatile uint32_t *ctrl =
        rp2350_pinctrl_device.io_bank + RP2350_GPIO_CTRL_OFFSET(pin) / 4U;
    *ctrl = (*ctrl & ~RP2350_GPIO_CTRL_FUNC_MASK) | function;
    return 0;
}

int pinctrl_get_function(uint32_t pin, uint32_t *function)
{
    if (!function || validate_pin(pin) != 0) {
        return -1;
    }
    if (!rp2350_pinctrl_device.io_bank &&
        rp2350_pinctrl_init(&rp2350_pinctrl_device) != 0) {
        return -1;
    }

    volatile uint32_t *ctrl =
        rp2350_pinctrl_device.io_bank + RP2350_GPIO_CTRL_OFFSET(pin) / 4U;
    *function = *ctrl & RP2350_GPIO_CTRL_FUNC_MASK;
    return 0;
}

int pinctrl_configure(const struct pinctrl_config *config)
{
    if (!config || validate_pin(config->pin) != 0) {
        return -1;
    }
    if (!rp2350_pinctrl_device.io_bank &&
        rp2350_pinctrl_init(&rp2350_pinctrl_device) != 0) {
        return -1;
    }

    if (pinctrl_set_function(config->pin, config->function) != 0) {
        return -1;
    }

    volatile uint32_t *pad =
        rp2350_pinctrl_device.pads_bank
        + (RP2350_PADS_GPIO_OFFSET + config->pin * 4U) / 4U;

    uint32_t value = *pad;
    value &= ~(RP2350_PAD_OD
               | RP2350_PAD_IE
               | RP2350_PAD_DRIVE_MASK
               | RP2350_PAD_PUE
               | RP2350_PAD_PDE
               | RP2350_PAD_SCHMITT
               | RP2350_PAD_SLEWFAST);

    value |= RP2350_PAD_IE;

    if (config->drive_strength <= PINCTRL_DRIVE_12MA) {
        value |= (uint32_t)config->drive_strength
                 << RP2350_PAD_DRIVE_SHIFT;
    }
    if (config->bias & PINCTRL_BIAS_PULL_UP) {
        value |= RP2350_PAD_PUE;
    }
    if (config->bias & PINCTRL_BIAS_PULL_DOWN) {
        value |= RP2350_PAD_PDE;
    }
    if (config->flags & PINCTRL_SLEW_FAST) {
        value |= RP2350_PAD_SLEWFAST;
    }
    if (config->flags & PINCTRL_SCHMITT_ENABLE) {
        value |= RP2350_PAD_SCHMITT;
    }
    if (config->flags & PINCTRL_OUTPUT_DISABLE) {
        value |= RP2350_PAD_OD;
    }
    if (config->flags & PINCTRL_INPUT_ENABLE) {
        value |= RP2350_PAD_IE;
    }

    *pad = value;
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