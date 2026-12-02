/*
 * SPDX-License-Identifier: MIT
 *
 * One-shot ESP32-S3 SPI-slave bench experiment.
 *
 * This code is compile-gated and is disabled in the normal firmware image.
 * It is not an application protocol implementation and must only be run
 * against a controlled 3.3 V SPI master after the board/pin assumptions have
 * been checked. The pinned qemu_esp32 model does not implement slave mode.
 */

#include "sdkconfig.h"

#if CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT

#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "driver/spi_common.h"
#include "driver/spi_slave.h"
#include "esp_err.h"
#include "esp_heap_caps.h"
#include "esp_system.h"
#include "freertos/FreeRTOS.h"

#define SPI_CAPTURE_TEST_BYTES      16U
#define SPI_CAPTURE_TEST_BITS       (SPI_CAPTURE_TEST_BYTES * 8U)
#define SPI_CAPTURE_DMA_ALIGNMENT   4U

#define GPIO_SPI2_MOSI              11
#define GPIO_SPI2_MISO              13
#define GPIO_SPI3_DATA_IN           9
#define GPIO_SPI_SHARED_SCLK        12
#define GPIO_SHARED_CS              10

#define SPI_CAPTURE_PATH_SPI2       0
#define SPI_CAPTURE_PATH_SPI3       1
#define SPI_CAPTURE_PATH_DUAL_TAP   2

static const uint8_t s_expected_host_mosi[SPI_CAPTURE_TEST_BYTES] = {
    0x96, 0x69, 0xA5, 0x5A, 0x3C, 0xC3, 0xF0, 0x0F,
    0x12, 0x34, 0x56, 0x78, 0x87, 0x65, 0x43, 0x21,
};

static const uint8_t s_expected_device_miso[SPI_CAPTURE_TEST_BYTES] = {
    0xA5, 0xC3, 0x5A, 0x3C, 0x96, 0x69, 0x0F, 0xF0,
    0x55, 0xAA, 0x33, 0xCC, 0x12, 0x34, 0x56, 0x78,
};

static void print_bytes(const char *name, const uint8_t *bytes, size_t length)
{
    printf("%s=", name);
    for (size_t index = 0; index < length; ++index) {
        printf("%s%02X", index == 0 ? "" : " ", bytes[index]);
    }
    printf("\n");
}

static void restart_with_queued_transactions(const char *reason)
{
    /*
     * A queued descriptor remains owned by the driver until its result is
     * returned. If a paired queue/result operation fails, returning from this
     * function would leave stack descriptors or buffers in use. Reset is the
     * deterministic way to discard that incomplete one-shot experiment.
     */
    printf("SPI_CAPTURE_ABORT: %s; restarting to discard outstanding queue\n",
           reason);
    fflush(stdout);
    esp_restart();
}

static esp_err_t initialize_spi2(void)
{
    const spi_bus_config_t bus = {
        .mosi_io_num = GPIO_SPI2_MOSI,
        .miso_io_num = GPIO_SPI2_MISO,
        .sclk_io_num = GPIO_SPI_SHARED_SCLK,
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = SPI_CAPTURE_TEST_BYTES,
    };
    const spi_slave_interface_config_t slave = {
        .spics_io_num = GPIO_SHARED_CS,
        .flags = 0,
        .queue_size = 1,
        .mode = CONFIG_ALLTHEFISH_SPI_CAPTURE_SPI_MODE,
    };

    return spi_slave_initialize(SPI2_HOST, &bus, &slave, SPI_DMA_CH_AUTO);
}

static esp_err_t initialize_spi3_receive_only(void)
{
    const spi_bus_config_t bus = {
        .mosi_io_num = GPIO_SPI3_DATA_IN,
        .miso_io_num = -1,
        .sclk_io_num = GPIO_SPI_SHARED_SCLK,
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = SPI_CAPTURE_TEST_BYTES,
    };
    const spi_slave_interface_config_t slave = {
        .spics_io_num = GPIO_SHARED_CS,
        .flags = 0,
        .queue_size = 1,
        .mode = CONFIG_ALLTHEFISH_SPI_CAPTURE_SPI_MODE,
    };

    return spi_slave_initialize(SPI3_HOST, &bus, &slave, SPI_DMA_CH_AUTO);
}

static bool release_initialized_controllers(bool spi2_initialized,
                                             bool spi3_initialized)
{
    bool success = true;

    if (spi3_initialized) {
        const esp_err_t error = spi_slave_free(SPI3_HOST);
        if (error != ESP_OK) {
            printf("SPI_CAPTURE_CLEANUP: SPI3 free failed: %s\n",
                   esp_err_to_name(error));
            success = false;
        }
    }

    if (spi2_initialized) {
        const esp_err_t error = spi_slave_free(SPI2_HOST);
        if (error != ESP_OK) {
            printf("SPI_CAPTURE_CLEANUP: SPI2 free failed: %s\n",
                   esp_err_to_name(error));
            success = false;
        }
    }

    return success;
}

bool allthefish_spi_capture_experiment_run(void)
{
    const int path = CONFIG_ALLTHEFISH_SPI_CAPTURE_TEST_PATH;
    const bool use_spi2 =
        path == SPI_CAPTURE_PATH_SPI2 || path == SPI_CAPTURE_PATH_DUAL_TAP;
    const bool use_spi3 =
        path == SPI_CAPTURE_PATH_SPI3 || path == SPI_CAPTURE_PATH_DUAL_TAP;

    if (path < SPI_CAPTURE_PATH_SPI2 || path > SPI_CAPTURE_PATH_DUAL_TAP) {
        printf("SPI_CAPTURE_FAIL: invalid test path %d\n", path);
        return false;
    }

    uint8_t *spi2_tx = NULL;
    uint8_t *spi2_rx = NULL;
    uint8_t *spi3_rx = NULL;
    bool spi2_initialized = false;
    bool spi3_initialized = false;
    bool spi2_queued = false;
    bool spi3_queued = false;
    bool success = false;

    spi_slave_transaction_t spi2_transaction = {
        .length = SPI_CAPTURE_TEST_BITS,
    };
    spi_slave_transaction_t spi3_transaction = {
        .length = SPI_CAPTURE_TEST_BITS,
    };
    spi_slave_transaction_t *spi2_completed = NULL;
    spi_slave_transaction_t *spi3_completed = NULL;

    const uint32_t dma_caps =
        MALLOC_CAP_INTERNAL | MALLOC_CAP_DMA | MALLOC_CAP_8BIT;

    if (use_spi2) {
        spi2_tx = heap_caps_aligned_alloc(
            SPI_CAPTURE_DMA_ALIGNMENT, SPI_CAPTURE_TEST_BYTES, dma_caps);
        spi2_rx = heap_caps_aligned_alloc(
            SPI_CAPTURE_DMA_ALIGNMENT, SPI_CAPTURE_TEST_BYTES, dma_caps);
    }
    if (use_spi3) {
        spi3_rx = heap_caps_aligned_alloc(
            SPI_CAPTURE_DMA_ALIGNMENT, SPI_CAPTURE_TEST_BYTES, dma_caps);
    }

    if ((use_spi2 && (spi2_tx == NULL || spi2_rx == NULL)) ||
        (use_spi3 && spi3_rx == NULL)) {
        printf("SPI_CAPTURE_FAIL: DMA-capable buffer allocation failed\n");
        goto cleanup;
    }

    if (use_spi2) {
        memcpy(spi2_tx, s_expected_device_miso, SPI_CAPTURE_TEST_BYTES);
        memset(spi2_rx, 0, SPI_CAPTURE_TEST_BYTES);
        spi2_transaction.tx_buffer = spi2_tx;
        spi2_transaction.rx_buffer = spi2_rx;

        const esp_err_t error = initialize_spi2();
        if (error != ESP_OK) {
            printf("SPI_CAPTURE_FAIL: SPI2 initialize: %s\n",
                   esp_err_to_name(error));
            goto cleanup;
        }
        spi2_initialized = true;
    }

    if (use_spi3) {
        memset(spi3_rx, 0, SPI_CAPTURE_TEST_BYTES);
        spi3_transaction.tx_buffer = NULL;
        spi3_transaction.rx_buffer = spi3_rx;

        const esp_err_t error = initialize_spi3_receive_only();
        if (error != ESP_OK) {
            printf("SPI_CAPTURE_FAIL: SPI3 initialize: %s\n",
                   esp_err_to_name(error));
            goto cleanup;
        }
        spi3_initialized = true;
    }

    if (use_spi2) {
        const esp_err_t error =
            spi_slave_queue_trans(SPI2_HOST, &spi2_transaction, 0);
        if (error != ESP_OK) {
            printf("SPI_CAPTURE_FAIL: SPI2 queue: %s\n",
                   esp_err_to_name(error));
            goto cleanup;
        }
        spi2_queued = true;
    }

    if (use_spi3) {
        const esp_err_t error =
            spi_slave_queue_trans(SPI3_HOST, &spi3_transaction, 0);
        if (error != ESP_OK) {
            if (spi2_queued) {
                restart_with_queued_transactions("SPI3 queue failed after SPI2 was armed");
            }
            printf("SPI_CAPTURE_FAIL: SPI3 queue: %s\n",
                   esp_err_to_name(error));
            goto cleanup;
        }
        spi3_queued = true;
    }

    printf(
        "SPI_CAPTURE_READY: path=%d mode=%d bytes=%u "
        "spi2_mosi_gpio=%d spi2_miso_gpio=%d "
        "spi3_data_in_gpio=%d shared_sclk_gpio=%d shared_cs_gpio=%d\n",
        path,
        CONFIG_ALLTHEFISH_SPI_CAPTURE_SPI_MODE,
        (unsigned)SPI_CAPTURE_TEST_BYTES,
        GPIO_SPI2_MOSI,
        GPIO_SPI2_MISO,
        GPIO_SPI3_DATA_IN,
        GPIO_SPI_SHARED_SCLK,
        GPIO_SHARED_CS
    );
    if (path == SPI_CAPTURE_PATH_SPI3) {
        printf("SPI_CAPTURE_WIRING: drive the known MOSI test pattern directly into GPIO9; SPI3 MISO output is disabled\n");
    } else if (path == SPI_CAPTURE_PATH_DUAL_TAP) {
        printf("SPI_CAPTURE_WIRING: install the temporary GPIO13-to-GPIO9 MISO sense jumper; SPI3 MISO output is disabled\n");
    } else {
        printf("SPI_CAPTURE_WIRING: drive the known MOSI test pattern on GPIO11\n");
    }
    printf("SPI_CAPTURE_WAITING_FOR_CONTROLLED_MASTER: send fixed 16-byte vector after READY; analyzer must verify 128 SCLK clocks and CS framing\n");
    fflush(stdout);

    /*
     * No timeout is used after queueing: on timeout the descriptor may still
     * be owned by the driver. The external bench master is manually triggered
     * only after READY. A reset is the recovery for an intentionally aborted
     * or disconnected test transaction.
     */
    if (spi2_queued) {
        const esp_err_t error = spi_slave_get_trans_result(
            SPI2_HOST, &spi2_completed, portMAX_DELAY);
        if (error == ESP_OK && spi2_completed == &spi2_transaction) {
            spi2_queued = false;
        } else {
            printf("SPI_CAPTURE_RESULT: SPI2 get-result failed: %s\n",
                   esp_err_to_name(error));
        }
    }

    if (spi3_queued) {
        const esp_err_t error = spi_slave_get_trans_result(
            SPI3_HOST, &spi3_completed, portMAX_DELAY);
        if (error == ESP_OK && spi3_completed == &spi3_transaction) {
            spi3_queued = false;
        } else {
            printf("SPI_CAPTURE_RESULT: SPI3 get-result failed: %s\n",
                   esp_err_to_name(error));
        }
    }

    if (spi2_queued || spi3_queued) {
        restart_with_queued_transactions("one or more queued results were not returned");
    }

    bool spi2_match = true;
    bool spi3_match = true;

    if (use_spi2) {
        spi2_match =
            spi2_transaction.trans_len == SPI_CAPTURE_TEST_BITS &&
            memcmp(spi2_rx, s_expected_host_mosi, SPI_CAPTURE_TEST_BYTES) == 0;
        print_bytes("SPI_CAPTURE_SPI2_RX", spi2_rx, SPI_CAPTURE_TEST_BYTES);
        printf("SPI_CAPTURE_SPI2: driver_reported_trans_len_bits=%u mosi_vector_match=%s\n",
               (unsigned)spi2_transaction.trans_len,
               spi2_match ? "true" : "false");
    }

    if (use_spi3) {
        const uint8_t *expected =
            path == SPI_CAPTURE_PATH_DUAL_TAP
                ? s_expected_device_miso
                : s_expected_host_mosi;
        spi3_match =
            spi3_transaction.trans_len == SPI_CAPTURE_TEST_BITS &&
            memcmp(spi3_rx, expected, SPI_CAPTURE_TEST_BYTES) == 0;
        print_bytes("SPI_CAPTURE_SPI3_RX", spi3_rx, SPI_CAPTURE_TEST_BYTES);
        printf("SPI_CAPTURE_SPI3: driver_reported_trans_len_bits=%u expected=%s vector_match=%s\n",
               (unsigned)spi3_transaction.trans_len,
               path == SPI_CAPTURE_PATH_DUAL_TAP ? "MISO" : "external-data",
               spi3_match ? "true" : "false");
    }

    success = spi2_match && spi3_match;
    printf("SPI_CAPTURE_RESULT_SCOPE: fixed_buffer_vector_match_only; trans_len_may_saturate_at_descriptor_capacity; exact_wire_clock_count=NOT_VERIFIED\n");
    printf("SPI_CAPTURE_WIRE_LENGTH: LOGIC_ANALYZER_REQUIRED\n");
    printf("SPI_CAPTURE_VECTOR_RESULT: %s\n", success ? "MATCH" : "MISMATCH");
    fflush(stdout);

cleanup:
    if (spi2_queued || spi3_queued) {
        restart_with_queued_transactions("cleanup reached with outstanding descriptors");
    }

    if (!release_initialized_controllers(spi2_initialized, spi3_initialized)) {
        success = false;
    }

    heap_caps_free(spi3_rx);
    heap_caps_free(spi2_rx);
    heap_caps_free(spi2_tx);
    return success;
}

#else

bool allthefish_spi_capture_experiment_run(void)
{
    return false;
}

#endif
