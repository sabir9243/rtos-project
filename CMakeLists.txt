cmake_minimum_required(VERSION 3.20)

set(APPLICATION_DIR "" CACHE PATH "Application source directory")
set(BOARD_DIR "" CACHE PATH "Board source directory")
set(SOC_DIR "" CACHE PATH "SoC source directory")

if(NOT APPLICATION_DIR)
  message(FATAL_ERROR "APPLICATION_DIR is required")
endif()
if(NOT BOARD_DIR)
  message(FATAL_ERROR "BOARD_DIR is required")
endif()
if(NOT SOC_DIR)
  message(FATAL_ERROR "SOC_DIR is required")
endif()

project(firmware LANGUAGES C CXX ASM)

include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/build_helpers.cmake")
include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/board.cmake")
include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/soc.cmake")

include_directories(
  "${CMAKE_CURRENT_BINARY_DIR}"
  "${CMAKE_CURRENT_SOURCE_DIR}/include"
  "${APPLICATION_DIR}/include"
)

file(STRINGS "${CMAKE_CURRENT_BINARY_DIR}/.config" CONFIG_LINES)

foreach(line IN LISTS CONFIG_LINES)
  if(line MATCHES "^CONFIG_([A-Za-z0-9_]+)=([ynm])$")
    set(CONFIG_${CMAKE_MATCH_1} "${CMAKE_MATCH_2}")
  elseif(line MATCHES "^CONFIG_([A-Za-z0-9_]+)=([^#]+)")
    set(CONFIG_${CMAKE_MATCH_1} "${CMAKE_MATCH_2}")
  endif()
endforeach()

include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/compiler_flags.cmake")

add_subdirectory(kernel)
add_subdirectory(subsys)
add_subdirectory(drivers)
add_subdirectory(arch)
add_subdirectory("${APPLICATION_DIR}" application)

get_property(PROJECT_SOURCE_FILES GLOBAL PROPERTY PROJECT_SOURCE_FILES)
get_property(PROJECT_INCLUDE_DIRS GLOBAL PROPERTY PROJECT_INCLUDE_DIRS)

include_directories(${PROJECT_INCLUDE_DIRS})

add_executable(app ${PROJECT_SOURCE_FILES})
target_compile_features(app PRIVATE c_std_11 cxx_std_17)

target_link_libraries(app
  PRIVATE
    project_kernel
    project_subsys
    project_drivers
)

target_link_options(app PRIVATE
  "-T${SOC_LINKER_SCRIPT}"
  "-Wl,-Map=${CMAKE_BINARY_DIR}/${APPLICATION_OUTPUT_NAME}.map"
)

set_target_properties(app PROPERTIES
  OUTPUT_NAME "${APPLICATION_OUTPUT_NAME}"
  SUFFIX ".elf"
)

include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/output.cmake")

