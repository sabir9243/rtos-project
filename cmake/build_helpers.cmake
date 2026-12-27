function(config_is_enabled config_name out_var)
  set(config_value "")
  if(DEFINED "${config_name}")
    set(config_value "${${config_name}}")
  endif()

  if(config_value STREQUAL "y"
     OR config_value STREQUAL "1"
     OR config_value STREQUAL "ON"
     OR config_value STREQUAL "TRUE")
    set(${out_var} TRUE PARENT_SCOPE)
  else()
    set(${out_var} FALSE PARENT_SCOPE)
  endif()
endfunction()

function(add_global_compile_options)
  set_property(DIRECTORY "${CMAKE_SOURCE_DIR}" APPEND PROPERTY COMPILE_OPTIONS ${ARGN})
endfunction()

function(add_source)
  foreach(source IN LISTS ARGN)
    if(IS_ABSOLUTE "${source}")
      set(source_path "${source}")
    else()
      set(source_path "${CMAKE_CURRENT_SOURCE_DIR}/${source}")
    endif()
    get_filename_component(source_path "${source_path}" ABSOLUTE)

    if(NOT EXISTS "${source_path}")
      message(FATAL_ERROR "Source file not found: ${source_path}")
    endif()

    set_property(GLOBAL APPEND PROPERTY PROJECT_SOURCE_FILES "${source_path}")
    set_property(GLOBAL APPEND PROPERTY PROJECT_INCLUDE_DIRS
                 "${CMAKE_CURRENT_SOURCE_DIR}")
  endforeach()
endfunction()

function(add_source_if config_name)
  config_is_enabled("${config_name}" enabled)
  if(enabled)
    foreach(source IN LISTS ARGN)
      add_source("${source}")
    endforeach()
  endif()
endfunction()

function(add_directory directory)
  if(IS_ABSOLUTE "${directory}")
    set(directory_path "${directory}")
  else()
    set(directory_path "${CMAKE_CURRENT_SOURCE_DIR}/${directory}")
  endif()
  get_filename_component(directory_path "${directory_path}" ABSOLUTE)

  if(NOT IS_DIRECTORY "${directory_path}")
    message(FATAL_ERROR "Directory not found: ${directory_path}")
  endif()

  add_subdirectory("${directory_path}")
endfunction()

function(add_directory_if config_name directory)
  config_is_enabled("${config_name}" enabled)
  if(enabled)
    add_directory("${directory}")
  endif()
endfunction()
