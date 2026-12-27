#include "pico_analyser_config.h"
#include "led.h"
#include "pinctrl.h"

int main(void)
{
    const struct pinctrl_config led_pin = {
        .pin = 25,
        .function = PINCTRL_FUNC_SIO,
        .bias = PINCTRL_BIAS_NONE,
        .drive_strength = PINCTRL_DRIVE_8MA,
        .flags = PINCTRL_SCHMITT_ENABLE,
    };

    pinctrl_configure(&led_pin);
    led_init();

    for (;;) {
#if defined(CONFIG_DRIVER_LED) && CONFIG_DRIVER_LED
        led_toggle();
#endif
        for (volatile unsigned int i = 0; i < 1000000u; ++i) {
        }
    }

    return 0;
}

