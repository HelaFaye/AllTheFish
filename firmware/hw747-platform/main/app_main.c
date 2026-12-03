/*
 * SPDX-License-Identifier: MIT
 *
 * AllTheFish HW-747 V0.0.2 platform qualification firmware.
 *
 * The default profile verifies ESP-IDF startup configuration and memory.
 * A separate Kconfig opt-in runs a one-shot controlled-master SPI experiment.
 */

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

#include "sdkconfig.h"
#include "esp_chip_info.h"
#include "esp_err.h"
#include "esp_flash.h"
#include "esp_heap_caps.h"
#include "esp_psram.h"
#include "esp_system.h"
#include "spi_capture_experiment.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define EXPECTED_FLASH_BYTES (4U * 1024U * 1024U)
#define EXPECTED_PSRAM_BYTES (2U * 1024U * 1024U)
#define DMA_SMOKE_BYTES      (16U * 1024U)

bool allthefish_spi_slave_api_compile_link_check(void);

static uint8_t psram_pattern(size_t index)
{
    return (uint8_t)((index * 37U) ^ (index >> 3) ^ 0xA5U);
}

static bool test_psram_region(size_t bytes)
{
    uint8_t *memory = heap_caps_malloc(bytes, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (memory == NULL) {
        printf("PSRAM allocation failed for %u bytes\n", (unsigned)bytes);
        return false;
    }

    for (size_t i = 0; i < bytes; ++i) {
        memory[i] = psram_pattern(i);
    }
    for (size_t i = 0; i < bytes; ++i) {
        if (memory[i] != psram_pattern(i)) {
            printf("PSRAM pattern-A mismatch at offset %u\n", (unsigned)i);
            free(memory);
            return false;
        }
    }

    for (size_t i = 0; i < bytes; ++i) {
        memory[i] = (uint8_t)~psram_pattern(i);
    }
    for (size_t i = 0; i < bytes; ++i) {
        if (memory[i] != (uint8_t)~psram_pattern(i)) {
            printf("PSRAM pattern-B mismatch at offset %u\n", (unsigned)i);
            free(memory);
            return false;
        }
    }

    free(memory);
    return true;
}

static bool test_internal_dma_heap(void)
{
    uint8_t *memory = heap_caps_malloc(
        DMA_SMOKE_BYTES,
        MALLOC_CAP_INTERNAL | MALLOC_CAP_DMA | MALLOC_CAP_8BIT
    );
    if (memory == NULL) {
        printf("Internal DMA-capable allocation failed for %u bytes\n",
               (unsigned)DMA_SMOKE_BYTES);
        return false;
    }

    for (size_t i = 0; i < DMA_SMOKE_BYTES; ++i) {
        memory[i] = (uint8_t)(i ^ 0x5AU);
    }
    for (size_t i = 0; i < DMA_SMOKE_BYTES; ++i) {
        if (memory[i] != (uint8_t)(i ^ 0x5AU)) {
            printf("Internal DMA heap mismatch at offset %u\n", (unsigned)i);
            free(memory);
            return false;
        }
    }

    free(memory);
    return true;
}

void app_main(void)
{
    esp_chip_info_t chip_info = {0};
    uint32_t flash_image_bytes = 0;
    uint32_t flash_physical_bytes = 0;

    esp_chip_info(&chip_info);

    const esp_err_t flash_image_result = esp_flash_get_size(NULL, &flash_image_bytes);
    const esp_err_t flash_physical_result =
        esp_flash_get_physical_size(NULL, &flash_physical_bytes);

    const bool psram_initialized = esp_psram_is_initialized();
    const size_t psram_bytes = psram_initialized ? esp_psram_get_size() : 0U;

    const bool psram_test_4k = psram_initialized && test_psram_region(4U * 1024U);
    const bool psram_test_64k = psram_initialized && test_psram_region(64U * 1024U);
    const bool psram_test_256k = psram_initialized && test_psram_region(256U * 1024U);
    const bool dma_test = test_internal_dma_heap();
    const bool spi_slave_api_ok = allthefish_spi_slave_api_compile_link_check();
#if CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT
    printf("PLATFORM_PROFILE: CAPTURE_BENCH_OPT_IN\n");
#else
    printf("SPI_CAPTURE_EXPERIMENT: DISABLED\n");
    fflush(stdout);
#endif

    const size_t internal_dma_free_bytes =
        heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_DMA);
    const size_t minimum_free_heap_bytes = esp_get_minimum_free_heap_size();
    const unsigned reset_reason = (unsigned)esp_reset_reason();

    const bool flash_ok =
        flash_image_result == ESP_OK &&
        flash_physical_result == ESP_OK &&
        flash_image_bytes == EXPECTED_FLASH_BYTES &&
        flash_physical_bytes == EXPECTED_FLASH_BYTES;
    const bool psram_ok =
        psram_initialized && psram_bytes == EXPECTED_PSRAM_BYTES &&
        psram_test_4k && psram_test_64k && psram_test_256k;

    printf(
        "SPI_SLAVE_API_COMPILE_LINK: %s runtime=NOT_EXECUTED\n",
        spi_slave_api_ok ? "PASS" : "FAIL"
    );
    fflush(stdout);

    printf(
        "ALLTHEFISH_PLATFORM: profile=HW-747-V0.0.2 target=%s chip_revision=%u "
        "cores=%u cpu_freq_mhz=%u reset_reason=%u flash_image_bytes=%" PRIu32
        " flash_physical_bytes=%" PRIu32 " psram_bytes=%u "
        "internal_dma_free_bytes=%u minimum_free_heap_bytes=%u "
        "psram_test_4k=%s psram_test_64k=%s psram_test_256k=%s "
        "internal_dma_heap_test=%s\n",
        CONFIG_IDF_TARGET,
        (unsigned)chip_info.revision,
        (unsigned)chip_info.cores,
        (unsigned)CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ,
        reset_reason,
        flash_image_bytes,
        flash_physical_bytes,
        (unsigned)psram_bytes,
        (unsigned)internal_dma_free_bytes,
        (unsigned)minimum_free_heap_bytes,
        psram_test_4k ? "PASS" : "FAIL",
        psram_test_64k ? "PASS" : "FAIL",
        psram_test_256k ? "PASS" : "FAIL",
        dma_test ? "PASS" : "FAIL"
    );
    fflush(stdout);

    const bool platform_smoke_ok = flash_ok && psram_ok && dma_test && spi_slave_api_ok;
#if CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT
    if (platform_smoke_ok) {
        printf("PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_PASS\n");
    } else {
        printf(
            "PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_FAIL: flash_image_err=%s "
            "flash_physical_err=%s psram_initialized=%s\n",
            esp_err_to_name(flash_image_result),
            esp_err_to_name(flash_physical_result),
            psram_initialized ? "true" : "false"
        );
    }
#else
    if (platform_smoke_ok) {
        printf("PLATFORM_QUALIFICATION_PASS\n");
    } else {
        printf(
            "PLATFORM_QUALIFICATION_FAIL: flash_image_err=%s "
            "flash_physical_err=%s psram_initialized=%s\n",
            esp_err_to_name(flash_image_result),
            esp_err_to_name(flash_physical_result),
            psram_initialized ? "true" : "false"
        );
    }
#endif
    fflush(stdout);

#if CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT
    if (platform_smoke_ok) {
        /* Report base qualification before entering the potentially blocking bench. */
        (void)allthefish_spi_capture_experiment_run();
    } else {
        printf("SPI_CAPTURE_SKIPPED: capture profile base smoke did not pass\n");
        fflush(stdout);
    }
#endif

    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}
