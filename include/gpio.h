#ifndef DRIVERS_GPIO_H
#define DRIVERS_GPIO_H

#include <stdint.h>
#include <stdbool.h>

/* GPIO configuration flags (compatible with Devicetree cells) */
#define GPIO_ACTIVE_HIGH        (0U << 0)
#define GPIO_ACTIVE_LOW         (1U << 0)
#define GPIO_ACTIVE_MASK        (1U << 0)

#define GPIO_INPUT              (1U << 1)
#define GPIO_OUTPUT             (1U << 2)
#define GPIO_DIR_MASK           (GPIO_INPUT | GPIO_OUTPUT)

#define GPIO_PULL_UP            (1U << 3)
#define GPIO_PULL_DOWN          (1U << 4)
#define GPIO_OPEN_DRAIN         (1U << 5)

#define GPIO_OUTPUT_INIT_HIGH   (1U << 6)
#define GPIO_OUTPUT_INIT_LOW    (1U << 7)
#define GPIO_OUTPUT_ACTIVE      (GPIO_OUTPUT | GPIO_OUTPUT_INIT_HIGH)
#define GPIO_OUTPUT_INACTIVE    (GPIO_OUTPUT | GPIO_OUTPUT_INIT_LOW)

/* Pin specification (populated by DTS macros or board code) */
struct gpio_spec {
    uint32_t port;      /* Or `const struct device *port;` once device model is added */
    uint32_t pin;
    uint32_t flags;
};

/* Driver operations table */
struct gpio_api {
    int (*init)(const struct gpio_spec *spec);
    int (*deinit)(const struct gpio_spec *spec);
    int (*read)(const struct gpio_spec *spec, uint32_t *value);
    int (*write)(const struct gpio_spec *spec, uint32_t value);
    int (*toggle)(const struct gpio_spec *spec);
};

#endif /* DRIVERS_GPIO_H */
