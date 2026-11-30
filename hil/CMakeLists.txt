cmake_minimum_required(VERSION 3.13)
project(vbhil C)

set(CMAKE_C_STANDARD 99)
set(CMAKE_C_STANDARD_REQUIRED ON)
if(MSVC)
  add_compile_options(/W4 /WX /D_CRT_SECURE_NO_WARNINGS)
else()
  add_compile_options(-Wall -Wextra -Wpedantic -Werror -Wconversion -Wno-sign-conversion)
endif()

add_library(vbhil STATIC c/vbhil.c c/vbhil_device.c c/vbhil_apps.c)
target_include_directories(vbhil PUBLIC c)
if(NOT MSVC)
  target_link_libraries(vbhil PUBLIC m)
endif()

add_executable(virtual_mcu virtual_mcu/virtual_mcu.c)
target_link_libraries(virtual_mcu PRIVATE vbhil)

add_executable(test_vbhil c/test_vbhil.c)
target_link_libraries(test_vbhil PRIVATE vbhil)

enable_testing()
add_test(NAME vbhil COMMAND test_vbhil)
