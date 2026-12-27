#ifndef PINCTRL_H
#define PINCTRL_H

#include <stdint.h>

struct pinctrl_ops {
    int (*pinctrl_set_pin)(uint32_t pin, uint32_t function);
    int (*pinctrl_get_pin)(uint32_t pin, uint32_t *function);
};

enum pinctrl_function {
    PINCTRL_FUNC_XIP = 0,
    PINCTRL_FUNC_SPI = 1,
    PINCTRL_FUNC_UART = 2,
    PINCTRL_FUNC_I2C = 3,
    PINCTRL_FUNC_PWM = 4,
    PINCTRL_FUNC_SIO = 5,
    PINCTRL_FUNC_PIO0 = 6,
    PINCTRL_FUNC_PIO1 = 7,
    PINCTRL_FUNC_GPCK = 8,
    PINCTRL_FUNC_USB = 9,
    PINCTRL_FUNC_XIP_CS1 = 10,
    PINCTRL_FUNC_USB_MUX = 11,
    PINCTRL_FUNC_NULL = 0x1Fu,
};

enum pinctrl_drive_strength {
    PINCTRL_DRIVE_2MA = 0,
    PINCTRL_DRIVE_4MA = 1,
    PINCTRL_DRIVE_8MA = 2,
    PINCTRL_DRIVE_12MA = 3,
};

struct pinctrl_config {
    uint32_t pin;
    uint32_t function;
    uint32_t bias;
    uint32_t drive_strength;
    uint32_t flags;
};

struct pinctrl_state {
    const struct pinctrl_config *configs;
    uint32_t count;
};

#define PINCTRL_BIAS_NONE       (0U)
#define PINCTRL_BIAS_PULL_UP    (1U << 0)
#define PINCTRL_BIAS_PULL_DOWN  (1U << 1)
#define PINCTRL_BIAS_BUS_KEEPER (PINCTRL_BIAS_PULL_UP | PINCTRL_BIAS_PULL_DOWN)

#define PINCTRL_SLEW_FAST       (1U << 0)
#define PINCTRL_SCHMITT_ENABLE  (1U << 1)
#define PINCTRL_INPUT_ENABLE    (1U << 2)
#define PINCTRL_OUTPUT_DISABLE  (1U << 3)
#define PINCTRL_OPEN_DRAIN      (1U << 4)

#define PINCTRL_CONFIG_INIT(_pin, _function, _bias, _drive_strength, _flags) \
    {                                                                     \
        .pin = (_pin),                                                    \
        .function = (_function),                                          \
        .bias = (_bias),                                                  \
        .drive_strength = (_drive_strength),                              \
        .flags = (_flags),                                                \
    }

#define PINCTRL_CONFIGURE_PIN(_pin, _function) \
    pinctrl_configure(&(struct pinctrl_config)PINCTRL_CONFIG_INIT(       \
        (_pin), (_function), PINCTRL_BIAS_NONE, PINCTRL_DRIVE_4MA,       \
        PINCTRL_INPUT_ENABLE))

int pinctrl_configure(const struct pinctrl_config *config);
int pinctrl_configure_state(const struct pinctrl_state *state);
int pinctrl_set_function(uint32_t pin, uint32_t function);
int pinctrl_get_function(uint32_t pin, uint32_t *function);

#endif /* PINCTRL_H */
