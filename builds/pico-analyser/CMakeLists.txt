add_executable(app
  src/main.c
)

target_compile_features(app PRIVATE c_std_11 cxx_std_17)
target_compile_options(app PRIVATE
  -mcpu=cortex-m33
  -mthumb
  -ffreestanding
  -fno-exceptions
)

target_link_libraries(app
  PRIVATE
    project_arch
    project_kernel
    project_subsys
    project_drivers
)

target_link_options(app PRIVATE
  "-T${SOC_LINKER_SCRIPT}"
  "-Wl,-Map=${CMAKE_BINARY_DIR}/pico-analyser.map"
  "-nostdlib"
)

set_target_properties(app PROPERTIES
  OUTPUT_NAME "pico-analyser"
  SUFFIX ".elf"
)

