# Bare-metal/RTOS build scaffold

This repository provides a small Zephyr-inspired build pipeline for a Cortex-M33/RP2350-style firmware project.

## Layout

- `builds/<application>/`: application source, `prj.conf`, and `app.overlay`.
- `boards/<board>/`: board DTS, defaults, and CMake metadata.
- `soc/<soc>/`: SoC DTSI, linker script, defaults, and CMake metadata.
- `arch/<architecture>/`: architecture startup and CPU support.
- `kernel/`, `subsys/`, and `drivers/`: firmware components.
- `dts/bindings/`: Devicetree binding schemas.
- `tools/`: configuration, Devicetree, and packaging scripts.
- `out/<application>/`: generated and intermediate build state.
- `RELEASE/<application>/`: deployable ELF, BIN, HEX, and MAP files.

`apps/` and `others/` are legacy placeholders and are not used by CMake.

## Build

Install host build dependencies:

```bat
python -m pip install -r tools/requirements.txt
```

Build the example application:

```bat
python tools/build.py --build pico-analyser --board pico-2 --soc rp2350
```

The result is written under `out/pico-analyser/` and `RELEASE/pico-analyser/`.

## CMake source helpers

Component CMake files collect sources and directories with these global helpers:

```cmake
add_source(file.c)
add_source_if(CONFIG_FEATURE file.c)
add_directory(directory)
add_directory_if(CONFIG_FEATURE directory)
```

The root CMake creates the final `app` executable from the collected source
list. Component files should not define component-local executables or add
compiler flags.

Compiler flags are owned by common, architecture, board, and SoC CMake support:

- `cmake/compiler_flags.cmake`: shared freestanding flags
- `arch/cortex-m33/CMakeLists.txt`: Cortex-M33 CPU flags
- `soc/rp2350/soc.cmake`: RP2350 definitions and linker flags
- `boards/pico-2/board.cmake`: Pico 2 board definitions

## Configuration precedence

Fragments are applied in this order:

1. `soc/<soc>/<soc>_defconfig`
2. `boards/<board>/<board>_defconfig`
3. `builds/<application>/prj.conf`
4. `builds/<application>/board.conf`, if present
5. `builds/<application>/release.conf`, if present

The resulting configuration is stored in `out/<application>/.config`.

## Device Tree

The board DTS is combined with `builds/<application>/app.overlay` during orchestration. `devicetree_generated.h` is written for C/C++ consumers. A production build should replace the lightweight DTS merger with `dtc`/`fdtoverlay` and schema validation.

The generator provides Zephyr-style nodelabel and alias helpers:

```c
#include "devicetree_generated.h"

uintptr_t led_sio_base = DT_REG_ADDR(DT_ALIAS_LED0);
uint32_t led_pin = DT_PROP(DT_ALIAS_LED0, gpios);
```

Available property helpers include `DT_REG_ADDR()`, `DT_REG_SIZE()`,
`DT_GPIO_PIN()`, `DT_PROP(..., gpios)`, `DT_PROP(..., status)`, and
`DT_PROP(..., label)`.

`out/<application>/resolved.dts` is the final merged DTS source:

- All `/include/` directives have been expanded.
- Board DTSI and SoC DTSI content is present in the output.
- Application overlay properties have been applied to nodelabel targets.
- Overlay blocks such as `&led0 { ... };` are removed.
- Only one `/dts-v1/;` declaration remains.

Label references such as `&led0`, `&uart0`, and `&clk_sys` remain in the
text source for readable phandle relationships. They are resolved to numeric
phandles when the DTS is compiled to DTB format.

## Pinctrl

Board pin states are declared under the board DTSI pinctrl node:

```dts
led_default: led_default {
    pins = <25>;
    function = <5>;        /* RP2350 SIO function */
    bias-disable;
    drive-strength = <8>;  /* 2, 4, 8, or 12 mA */
    input-enable;
    output-enable;
};
```

The build generator converts each DTS pin state into a typed C state. The
application can apply it with the generated name:

```c
#include "pinctrl_states.h"

if (PINCTRL_APPLY_LED_DEFAULT() != 0) {
    return -1;
}
```

For a custom pin configuration, use `PINCTRL_CONFIG_INIT()` or configure one
pin directly:

```c
pinctrl_configure(&(struct pinctrl_config)PINCTRL_CONFIG_INIT(
    25,
    PINCTRL_FUNC_SIO,
    PINCTRL_BIAS_NONE,
    PINCTRL_DRIVE_8MA,
    PINCTRL_INPUT_ENABLE));
```
