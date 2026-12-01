cmake_minimum_required(VERSION 3.16)
project(PlutoLink C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
option(BUILD_RADIO "Build Pluto applications (requires SoapySDR)" ON)

if(BUILD_RADIO)
    add_subdirectory(common)
    add_executable(sdr main.c experiments/pulse/waveform.c)
    target_link_libraries(sdr PRIVATE sdr_radio)
    add_subdirectory(experiments/two_tone)
endif()

add_subdirectory(experiments/bpsk)
