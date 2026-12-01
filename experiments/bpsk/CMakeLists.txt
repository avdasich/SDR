cmake_minimum_required(VERSION 3.16)

if(CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR)
    project(PlutoBPSK C)
    set(CMAKE_C_STANDARD 11)
    set(CMAKE_C_STANDARD_REQUIRED ON)
    option(BUILD_RADIO "Build Pluto applications (requires SoapySDR)" ON)
    if(BUILD_RADIO)
        add_subdirectory(../../common common)
    endif()
endif()

if(BUILD_RADIO)
    add_executable(sdr_bpsk main.c waveform.c)
    target_link_libraries(sdr_bpsk PRIVATE sdr_radio)
endif()

add_executable(bpsk_generate generate.c waveform.c)
target_link_libraries(bpsk_generate PRIVATE m)
