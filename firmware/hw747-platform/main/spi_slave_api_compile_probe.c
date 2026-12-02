/*
 * SPDX-License-Identifier: MIT
 *
 * Compile/link-only ESP-IDF SPI-slave API qualification.
 *
 * This file deliberately does not call spi_slave_initialize() or queue any
 * transactions. qemu_esp32 does not implement ESP32-S3 GP-SPI slave mode.
 */

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "driver/spi_common.h"
#include "driver/spi_slave.h"
#include "esp_err.h"

/*
 * First SPI2 bench candidate:
 *   SCLK=GPIO12, MOSI=GPIO11, MISO=GPIO13, CS=GPIO10.
 *
 * Mode 0 is a compile-time placeholder only. Determine the real EXI mode
 * from source and physical capture before running this configuration.
 */
static const spi_host_device_t s_spi2_host = SPI2_HOST;
static const spi_host_device_t s_spi3_host = SPI3_HOST;
static const spi_dma_chan_t s_dma_channel = SPI_DMA_CH_AUTO;

static const spi_bus_config_t s_spi2_bus = {
    .mosi_io_num = 11,
    .miso_io_num = 13,
    .sclk_io_num = 12,
    .quadwp_io_num = -1,
    .quadhd_io_num = -1,
    .max_transfer_sz = SPI_MAX_DMA_LEN,
};

static const spi_slave_interface_config_t s_spi2_slave = {
    .spics_io_num = 10,
    .flags = 0,
    .queue_size = 4,
    .mode = 0,
};

/*
 * Proposed SPI3 response tap:
 *   MOSI/data-in=GPIO9 (temporary MISO tap candidate)
 *   MISO/data-out=-1 (must not drive the shared GameCube MISO net)
 *   SCLK=GPIO12, CS=GPIO10 (shared clock/select nets)
 *
 * The GPIO13 -> GPIO9 jumper, GPIO9 loading and all timing remain unverified.
 */
static const spi_bus_config_t s_spi3_observer_bus = {
    .mosi_io_num = 9,
    .miso_io_num = -1,
    .sclk_io_num = 12,
    .quadwp_io_num = -1,
    .quadhd_io_num = -1,
    .max_transfer_sz = SPI_MAX_DMA_LEN,
};

static const spi_slave_interface_config_t s_spi3_observer = {
    .spics_io_num = 10,
    .flags = 0,
    .queue_size = 4,
    .mode = 0,
};

/* Static one-word placeholders: shapes only; neither descriptor is queued. */
static const uint32_t s_spi2_tx_shape_buffer = UINT32_C(0xA5C35A3C);
static uint32_t s_spi2_rx_shape_buffer;
static uint32_t s_spi3_rx_shape_buffer;

static const spi_slave_transaction_t s_spi2_full_duplex_shape = {
    .length = 32,
    .tx_buffer = &s_spi2_tx_shape_buffer,
    .rx_buffer = &s_spi2_rx_shape_buffer,
    .user = NULL,
};

static const spi_slave_transaction_t s_spi3_receive_only_shape = {
    .length = 32,
    .tx_buffer = NULL,
    .rx_buffer = &s_spi3_rx_shape_buffer,
    .user = NULL,
};

/*
 * Keep typed references to the pinned driver's entry points. The called
 * predicate makes these references reachable so the final link resolves the
 * exact ESP-IDF 6.1.1 SPI-slave symbols too.
 */
static const volatile struct {
    __typeof__(&spi_slave_initialize) initialize;
    __typeof__(&spi_slave_queue_trans) queue;
    __typeof__(&spi_slave_get_trans_result) get_result;
    __typeof__(&spi_slave_free) free_bus;
} s_spi_slave_api = {
    .initialize = spi_slave_initialize,
    .queue = spi_slave_queue_trans,
    .get_result = spi_slave_get_trans_result,
    .free_bus = spi_slave_free,
};

bool allthefish_spi_slave_api_compile_link_check(void)
{
    return
        s_spi_slave_api.initialize != NULL &&
        s_spi_slave_api.queue != NULL &&
        s_spi_slave_api.get_result != NULL &&
        s_spi_slave_api.free_bus != NULL &&
        s_spi2_host != s_spi3_host &&
        s_dma_channel == SPI_DMA_CH_AUTO &&
        s_spi2_bus.sclk_io_num == 12 &&
        s_spi2_bus.mosi_io_num == 11 &&
        s_spi2_bus.miso_io_num == 13 &&
        s_spi2_slave.spics_io_num == 10 &&
        s_spi3_observer_bus.sclk_io_num == 12 &&
        s_spi3_observer_bus.mosi_io_num == 9 &&
        s_spi3_observer_bus.miso_io_num == -1 &&
        s_spi3_observer.spics_io_num == 10 &&
        s_spi2_full_duplex_shape.length == 32 &&
        s_spi2_full_duplex_shape.tx_buffer == &s_spi2_tx_shape_buffer &&
        s_spi2_full_duplex_shape.rx_buffer == &s_spi2_rx_shape_buffer &&
        s_spi3_receive_only_shape.length == 32 &&
        s_spi3_receive_only_shape.tx_buffer == NULL &&
        s_spi3_receive_only_shape.rx_buffer == &s_spi3_rx_shape_buffer;
}
