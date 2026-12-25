#include "led.h"

#define LED_OUTPUT_REGISTER (*(volatile unsigned int *)0x40028000u)

void led_init(void)
{
    LED_OUTPUT_REGISTER |= 1u;
}

void led_toggle(void)
{
    LED_OUTPUT_REGISTER ^= 1u;
}

