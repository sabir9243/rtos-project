set(RELEASE_PROJECT_DIR "${CMAKE_SOURCE_DIR}/RELEASE/pico-analyser")
file(MAKE_DIRECTORY "${RELEASE_PROJECT_DIR}")

set(FIRMWARE_ELF "${CMAKE_BINARY_DIR}/application/pico-analyser.elf")
set(FIRMWARE_BIN "${CMAKE_BINARY_DIR}/pico-analyser.bin")
set(FIRMWARE_HEX "${CMAKE_BINARY_DIR}/pico-analyser.hex")

add_custom_command(
  OUTPUT "${FIRMWARE_BIN}"
  COMMAND "${CMAKE_OBJCOPY}" -O binary "${FIRMWARE_ELF}" "${FIRMWARE_BIN}"
  DEPENDS app
  VERBATIM
)

add_custom_command(
  OUTPUT "${FIRMWARE_HEX}"
  COMMAND "${CMAKE_OBJCOPY}" -O ihex "${FIRMWARE_ELF}" "${FIRMWARE_HEX}"
  DEPENDS app
  VERBATIM
)

add_custom_target(firmware ALL
  DEPENDS app "${FIRMWARE_BIN}" "${FIRMWARE_HEX}"
)

add_custom_command(
  TARGET firmware POST_BUILD
  COMMAND "${CMAKE_COMMAND}" -E copy_if_different
          "${FIRMWARE_ELF}" "${RELEASE_PROJECT_DIR}/pico-analyser.elf"
  COMMAND "${CMAKE_COMMAND}" -E copy_if_different
          "${FIRMWARE_BIN}" "${RELEASE_PROJECT_DIR}/pico-analyser.bin"
  COMMAND "${CMAKE_COMMAND}" -E copy_if_different
          "${FIRMWARE_HEX}" "${RELEASE_PROJECT_DIR}/pico-analyser.hex"
  COMMAND "${CMAKE_COMMAND}" -E copy_if_different
          "${CMAKE_BINARY_DIR}/pico-analyser.map"
          "${RELEASE_PROJECT_DIR}/pico-analyser.map"
  VERBATIM
)
