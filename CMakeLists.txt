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

add_subdirectory(kernel)
add_subdirectory(subsys)
add_subdirectory(drivers)
add_subdirectory(arch)
add_subdirectory("${APPLICATION_DIR}" application)

include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/output.cmake")

