cmake_minimum_required(VERSION 3.20)
project(output_reader LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_INTERPROCEDURAL_OPTIMIZATION OFF)

if(CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
    add_compile_options(-Wall -Wextra -Wpedantic)
endif()
option(SANITIZE "Enable AddressSanitizer and UndefinedBehaviorSanitizer" OFF)
if(SANITIZE)
    add_compile_options(-fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all)
    add_link_options(-fsanitize=address,undefined)
endif()

add_library(reader STATIC reader.cpp)
add_executable(reader_test test.cpp)
target_link_libraries(reader_test PRIVATE reader)
enable_testing()
add_test(NAME boundaries COMMAND reader_test)

find_package(Python3 3.10 REQUIRED COMPONENTS Interpreter)
set(fixture "${CMAKE_CURRENT_SOURCE_DIR}/../../09-why-hardware-aware-design/fixtures/output.json")
add_custom_command(OUTPUT tiles.hpp
    COMMAND Python3::Interpreter "${CMAKE_CURRENT_SOURCE_DIR}/tiles.py" "${fixture}" tiles.hpp
    DEPENDS tiles.py "${fixture}" VERBATIM)
add_executable(reader_bench benchmark.cpp tiles.hpp)
target_include_directories(reader_bench PRIVATE "${CMAKE_CURRENT_BINARY_DIR}")
target_link_libraries(reader_bench PRIVATE reader)
add_test(NAME inputs COMMAND reader_bench --check)
