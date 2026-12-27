set(SOC_LINKER_SCRIPT "${SOC_DIR}/linker.ld")
add_compile_options(-DSOC_RP2350=1)
add_link_options(-nostdlib)

