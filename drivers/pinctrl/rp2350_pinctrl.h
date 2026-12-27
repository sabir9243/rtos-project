#ifndef RP2350_PINCTRL_H
#define RP2350_PINCTRL_H

#include <stdint.h>

#define RP2350_PINCTRL_MAX_PINS 30U

struct rp2350_pinctrl {
    volatile uint32_t *io_bank;
    volatile uint32_t *pads_bank;
};

int rp2350_pinctrl_init(struct rp2350_pinctrl *pinctrl);

#endif /* RP2350_PINCTRL_H */