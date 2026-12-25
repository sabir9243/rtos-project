add_library(project_drivers INTERFACE)

if(CONFIG_DRIVER_LED STREQUAL "y")
  add_subdirectory(led)
  target_link_libraries(project_drivers INTERFACE project_led)
endif()

