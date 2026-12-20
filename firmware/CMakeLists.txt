cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(ble_env_node_nrf54l15 LANGUAGES C)

target_sources(app PRIVATE
    src/main.c
    src/ess_codec.c
)
