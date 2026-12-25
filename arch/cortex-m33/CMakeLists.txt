add_library(project_arch OBJECT
  startup.S
)

target_compile_options(project_arch PRIVATE
  -mcpu=cortex-m33
  -mthumb
  -ffreestanding
  -fno-exceptions
  -fno-rtti
)

