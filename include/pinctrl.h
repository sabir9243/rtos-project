#ifndef PINCTRL_H
#define PINCTRL_H

#include <stdint.h>


struct pinctrl_ops {
    int (*pinctrl_set_pin)(uint32_t pin, uint32_t function);
    int (*pinctrl_get_pin)(uint32_t pin, uint32_t *function);
};

#endif /* PINCTRL_H */
