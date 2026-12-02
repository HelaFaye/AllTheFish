idf_component_register(
    SRCS
        "app_main.c"
        "spi_slave_api_compile_probe.c"
    INCLUDE_DIRS "."
    PRIV_REQUIRES esp_driver_spi esp_psram spi_flash
)
