find_package(SoapySDR REQUIRED)

add_library(sdr_radio STATIC cli.c radio.c)
target_include_directories(sdr_radio PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
target_include_directories(sdr_radio PRIVATE ${SoapySDR_INCLUDE_DIRS})
target_link_libraries(sdr_radio PUBLIC ${SoapySDR_LIBRARIES} m)
