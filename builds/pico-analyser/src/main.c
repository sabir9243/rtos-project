#include "pico_analyser_config.h"
#include "led.h"

int main(void)
{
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

