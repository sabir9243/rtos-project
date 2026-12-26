#include "led.h"
#include "devicetree_generated.h"

#ifndef DT_ALIAS_LED0
#error "led0 device-tree alias is missing"
#endif

#define LED_SIO_BASE DT_REG_ADDR(DT_ALIAS_LED0)
#define LED_OUTPUT_SET_REGISTER \
    (*(volatile unsigned int *)(LED_SIO_BASE + 0x14u))
#define LED_OUTPUT_XOR_REGISTER \
    (*(volatile unsigned int *)(LED_SIO_BASE + 0x1Cu))
#define LED_OUTPUT_ENABLE_SET_REGISTER \
    (*(volatile unsigned int *)(LED_SIO_BASE + 0x24u))
#define LED_PIN DT_PROP(DT_ALIAS_LED0, gpios)

void led_init(void)
{
    LED_OUTPUT_ENABLE_SET_REGISTER |= (1u << LED_PIN);
    LED_OUTPUT_SET_REGISTER |= (1u << LED_PIN);
}

void led_toggle(void)
{
    LED_OUTPUT_XOR_REGISTER = (1u << LED_PIN);
}

