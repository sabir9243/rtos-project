add_library(project_led STATIC led.c)
target_include_directories(project_led PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}")
target_compile_options(project_led PRIVATE
  -mcpu=cortex-m33
  -mthumb
  -ffreestanding
)

