/*
 * ESP-IDF v6.1.1 SPI-slave runtime contract test for the pinned QEMU EXI host.
 *
 * This app is copied over the pinned qemu_esp32 fixture main.c by AllTheFish CI.
 * It exercises queue exhaustion, result timeouts, descriptor ownership, partial
 * transfers, ready-line fault behavior, driver free/re-init, and SoC reset/re-arm.
 * It is test-only and does not define the production SP2 protocol.
 */
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "driver/gpio.h"
#include "driver/spi_slave.h"
#include "driver/spi_common.h"
#include "driver/usb_serial_jtag.h"
#include "esp_err.h"
#include "esp_attr.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "soc/gpio_struct.h"

#define PIN_CS 10
#define PIN_SCLK 12
#define PIN_IN 11
#define PIN_OUT 13
#define PIN_INT 14

#define QUEUE_DEPTH 2
#define MAX_TRANSFER_BYTES 16
#define TRANSFER_BYTES 4
#define TRANSFER_BITS (TRANSFER_BYTES * 8)

static uint8_t tx_a[TRANSFER_BYTES] __attribute__((aligned(4))) = {0xA1, 0xA2, 0xA3, 0xA4};
static uint8_t tx_b[TRANSFER_BYTES] __attribute__((aligned(4))) = {0xB1, 0xB2, 0xB3, 0xB4};
static uint8_t tx_c[TRANSFER_BYTES] __attribute__((aligned(4))) = {0xC1, 0xC2, 0xC3, 0xC4};
static uint8_t tx_d[TRANSFER_BYTES] __attribute__((aligned(4))) = {0xD1, 0xD2, 0xD3, 0xD4};

static uint8_t rx_a[TRANSFER_BYTES] __attribute__((aligned(4)));
static uint8_t rx_b[TRANSFER_BYTES] __attribute__((aligned(4)));
static uint8_t rx_c[TRANSFER_BYTES] __attribute__((aligned(4)));
static uint8_t rx_d[TRANSFER_BYTES] __attribute__((aligned(4)));

static spi_slave_transaction_t trans_a;
static spi_slave_transaction_t trans_b;
static spi_slave_transaction_t trans_c;
static spi_slave_transaction_t trans_d;
static volatile uint32_t armed_token;

/*
 * The console is ESP-IDF's USB-Serial-JTAG VFS. Its writes fail with EIO, and printf drops the
 * text, while usb_serial_jtag_is_connected() is false: the connection monitor clears it from the
 * FreeRTOS tick hook after about four ticks without a USB SOF interrupt
 * (usb_serial_jtag_connection_monitor.c, v6.1.1). SysTickIsrHandler (port_systick.c) replays
 * missed ticks back-to-back, so when the tick is serviced four or more ticks late, the monitor sees
 * one SOF and then none. In QEMU (dual core, -icount) that happened around spi_slave_free() and
 * spi_slave_initialize(); a marker printed then was lost while the firmware itself behaved
 * correctly (the runner then waited forever). rt_printf() formats one complete line, waits (bounded) for the monitor to see
 * the host again, and retries the line if the write was still rejected; the VFS rejects a whole
 * write call, so a retry never repeats part of a line. The counts are reported at the end.
 */
#define CONSOLE_CONNECT_WAIT_TICKS 200u
#define CONSOLE_PRINT_ATTEMPTS 5u
static unsigned console_waits;
static unsigned console_retries;

static void console_ready(void)
{
    if (usb_serial_jtag_is_connected()) {
        return;
    }
    ++console_waits;
    for (unsigned i = 0; i < CONSOLE_CONNECT_WAIT_TICKS && !usb_serial_jtag_is_connected(); ++i) {
        vTaskDelay(1);
    }
}

static void rt_printf(const char *fmt, ...)
{
    char line[192];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(line, sizeof(line), fmt, ap);
    va_end(ap);
    for (unsigned attempt = 0; attempt < CONSOLE_PRINT_ATTEMPTS; ++attempt) {
        console_ready();
        clearerr(stdout);
        if (fputs(line, stdout) >= 0 && fflush(stdout) == 0 && !ferror(stdout)) {
            return;
        }
        ++console_retries;
    }
}

static void runtime_fail(const char *stage, esp_err_t actual, esp_err_t expected)
{
    rt_printf("SP2_DRIVER_RUNTIME_FAIL: stage=%s actual=%s expected=%s\n",
           stage, esp_err_to_name(actual), esp_err_to_name(expected));
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}

static void runtime_fail_text(const char *stage, const char *detail)
{
    rt_printf("SP2_DRIVER_RUNTIME_FAIL: stage=%s detail=%s\n", stage, detail);
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}

static void require_error(const char *stage, esp_err_t actual, esp_err_t expected)
{
    if (actual != expected) {
        runtime_fail(stage, actual, expected);
    }
}

static void require_true(const char *stage, bool condition)
{
    if (!condition) {
        runtime_fail_text(stage, "condition false");
    }
}

static void wait_for_armed_token(uint32_t token, const char *stage)
{
    for (unsigned i = 0; i < 200; ++i) {
        if (armed_token == token) {
            return;
        }
        vTaskDelay(pdMS_TO_TICKS(10));
    }
    runtime_fail_text(stage, "post_setup callback did not arm the expected descriptor");
}

/* The callback is an ISR hook. Keep it in IRAM and avoid logging or RTOS calls. */
static void IRAM_ATTR post_setup(spi_slave_transaction_t *trans)
{
    const uintptr_t token = (uintptr_t)trans->user;
    if (token == 1 || token == 2 || token == 4) {
        GPIO.out_w1tc = 1u << PIN_INT;
    }
    /* Token 3 deliberately suppresses INT to model a missing-ready fault. */
    armed_token = (uint32_t)token;
}

static void configure_spi(void)
{
    const spi_bus_config_t bus = {
        .mosi_io_num = PIN_IN,
        .miso_io_num = PIN_OUT,
        .sclk_io_num = PIN_SCLK,
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = MAX_TRANSFER_BYTES,
    };
    const spi_slave_interface_config_t slave = {
        .spics_io_num = PIN_CS,
        .queue_size = QUEUE_DEPTH,
        .mode = 0,
        .post_setup_cb = post_setup,
    };
    require_error("spi_slave_initialize", spi_slave_initialize(SPI2_HOST, &bus, &slave, SPI_DMA_CH_AUTO), ESP_OK);
}

/*
 * model_bits: a second trans_len the pinned QEMU model is known to report instead of the
 * ESP-IDF contract value (0 = none). See the partial-transfer note in app_test().
 */
static void check_result(const char *stage, spi_slave_transaction_t *actual,
                         spi_slave_transaction_t *expected, size_t bits, size_t model_bits,
                         const uint8_t *rx, const uint8_t *expected_rx, size_t rx_len)
{
    if (actual == NULL) {
        runtime_fail_text(stage, "driver returned a NULL descriptor");
    }
    char rx_hex[2 * MAX_TRANSFER_BYTES + 1] = "";
    char expected_hex[2 * MAX_TRANSFER_BYTES + 1] = "";
    for (size_t i = 0; i < rx_len && i < MAX_TRANSFER_BYTES; ++i) {
        snprintf(rx_hex + 2 * i, 3, "%02x", rx[i]);
        snprintf(expected_hex + 2 * i, 3, "%02x", expected_rx[i]);
    }
    rt_printf("runtime: OBS stage=%s actual=%p expected=%p trans_len=%u expected_bits=%u rx=%s expected_rx=%s\n",
              stage, (void *)actual, (void *)expected, (unsigned)actual->trans_len, (unsigned)bits,
              rx_hex, expected_hex);
    if (actual != expected) {
        runtime_fail_text(stage, "driver returned a different transaction descriptor");
    }
    if (actual->trans_len != bits && !(model_bits && actual->trans_len == model_bits)) {
        char detail[96];
        snprintf(detail, sizeof(detail), "trans_len=%u expected=%u bits",
                 (unsigned)actual->trans_len, (unsigned)bits);
        runtime_fail_text(stage, detail);
    }
    if (rx_len && memcmp(rx, expected_rx, rx_len) != 0) {
        runtime_fail_text(stage, "RX bytes differ from the host payload");
    }
}

static void app_test(void)
{
    gpio_config_t ready_gpio = {
        .pin_bit_mask = 1ULL << PIN_INT,
        /* Input enabled too: gpio_get_level() reads 0 on a pad without input (ESP-IDF gpio.h). */
        .mode = GPIO_MODE_INPUT_OUTPUT_OD,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    require_error("gpio_config", gpio_config(&ready_gpio), ESP_OK);
    require_error("ready_initial_high", gpio_set_level(PIN_INT, 1), ESP_OK);

    configure_spi();
    armed_token = 0;

    /*
     * ESP-IDF 6.1.1 rounds max_transfer_sz up to DMA descriptor granularity.
     * A requested 16-byte buffer therefore permits one 4092-byte descriptor.
     * The driver must reject a transaction that exceeds that real descriptor capacity.
     */
    spi_slave_transaction_t too_large = {
        .length = (SPI_MAX_DMA_LEN + 1) * 8,
        .tx_buffer = tx_a,
    };
    require_error("dma_descriptor_capacity_rejected",
                  spi_slave_queue_trans(SPI2_HOST, &too_large, 0), ESP_ERR_INVALID_ARG);
    rt_printf("runtime: DMA_DESCRIPTOR_CAPACITY_REJECT_PASS\n");

    memset(rx_a, 0xCC, sizeof(rx_a));
    memset(rx_b, 0xCC, sizeof(rx_b));
    memset(rx_c, 0xCC, sizeof(rx_c));
    memset(rx_d, 0xCC, sizeof(rx_d));

    trans_a = (spi_slave_transaction_t){
        .length = TRANSFER_BITS, .rx_buffer = rx_a, .tx_buffer = tx_a, .user = (void *)1,
    };
    trans_b = (spi_slave_transaction_t){
        .length = TRANSFER_BITS, .rx_buffer = rx_b, .tx_buffer = tx_b, .user = (void *)2,
    };
    trans_c = (spi_slave_transaction_t){
        .length = TRANSFER_BITS, .rx_buffer = rx_c, .tx_buffer = tx_c, .user = (void *)3,
    };
    trans_d = (spi_slave_transaction_t){
        .length = TRANSFER_BITS, .rx_buffer = rx_d, .tx_buffer = tx_d, .user = (void *)4,
    };

    /* First transaction becomes the active descriptor; B and C fill the queue. */
    require_error("queue_A", spi_slave_queue_trans(SPI2_HOST, &trans_a, 0), ESP_OK);
    wait_for_armed_token(1, "queue_A_armed");
    require_error("queue_B", spi_slave_queue_trans(SPI2_HOST, &trans_b, 0), ESP_OK);
    require_error("queue_C", spi_slave_queue_trans(SPI2_HOST, &trans_c, 0), ESP_OK);

    /* With A active and B/C queued, the two-entry transaction queue is full. */
    require_error("queue_full_timeout",
                  spi_slave_queue_trans(SPI2_HOST, &trans_d, 0), ESP_ERR_TIMEOUT);
    spi_slave_transaction_t *done = NULL;
    require_error("empty_result_timeout",
                  spi_slave_get_trans_result(SPI2_HOST, &done, 0), ESP_ERR_TIMEOUT);
    require_true("rx_buffer_owned_until_completion",
                 rx_a[0] == 0xCC && rx_b[0] == 0xCC && rx_c[0] == 0xCC);
    rt_printf("runtime: QUEUE_FULL_TIMEOUT_PASS\n");
    rt_printf("runtime: EMPTY_RESULT_TIMEOUT_PASS\n");
    rt_printf("runtime: RX_BUFFER_OWNERSHIP_PASS\n");
    rt_printf("runtime: READY\n");

    require_error("result_A", spi_slave_get_trans_result(SPI2_HOST, &done, portMAX_DELAY), ESP_OK);
    const uint8_t rx_a_expected[TRANSFER_BYTES] = {0x11, 0x12, 0x13, 0x14};
    check_result("result_A", done, &trans_a, TRANSFER_BITS, 0, rx_a, rx_a_expected, sizeof(rx_a_expected));
    wait_for_armed_token(2, "queue_B_armed");
    rt_printf("runtime: A_PASS\n");

    /* B is armed but no master clocks it: get_trans_result must time out. */
    require_error("delayed_result_timeout",
                  spi_slave_get_trans_result(SPI2_HOST, &done, pdMS_TO_TICKS(100)),
                  ESP_ERR_TIMEOUT);
    rt_printf("runtime: B_TIMEOUT_PASS\n");

    require_error("result_B_partial", spi_slave_get_trans_result(SPI2_HOST, &done, portMAX_DELAY), ESP_OK);
    /*
     * ESP-IDF documents trans_len as the actual length of a transfer shorter than .length
     * (16 bits here); spi_slave_hal_store_result() adds the missing bit back only when
     * SLAVE1.DATA_BITLEN reads length - 1. The pinned qemu_esp32 GP-SPI slave model
     * (79ab3c1, patch 0044) always stores bits - 1 and says short transfers were not checked
     * against the chip, so under QEMU the driver reports 15. Accept exactly 16 (contract) or
     * 15 (documented model limitation) and report which; real ESP32-S3 behaviour for a short
     * transfer is unmeasured.
     */
    const uint8_t rx_b_expected[2] = {0x21, 0x22};
    check_result("result_B_partial", done, &trans_b, 16, 15, rx_b, rx_b_expected, sizeof(rx_b_expected));
    require_true("partial_rx_tail_unchanged", rx_b[2] == 0xCC && rx_b[3] == 0xCC);
    rt_printf("runtime: PARTIAL_TRANS_LEN observed=%u contract=16 qemu_model_limitation=%s\n",
           (unsigned)done->trans_len, done->trans_len == 16 ? "no" : "yes");
    rt_printf("runtime: PARTIAL_TRANS_LEN_PASS\n");
    wait_for_armed_token(3, "queue_C_without_ready_armed");

    /*
     * B completed, but deliberately hold INT low for five virtual seconds. C is already
     * armed with a callback that does not assert INT. This gives the host a deterministic
     * window to detect a stuck-low line before the line is released for the missing-ready
     * check on C.
     */
    rt_printf("runtime: B_DONE_STUCK_LOW\n");
    vTaskDelay(pdMS_TO_TICKS(5000));
    require_error("release_stuck_ready", gpio_set_level(PIN_INT, 1), ESP_OK);
    require_true("ready_line_released", gpio_get_level(PIN_INT) == 1);
    rt_printf("runtime: READY_RELEASED\n");

    require_error("missing_ready_result_timeout",
                  spi_slave_get_trans_result(SPI2_HOST, &done, pdMS_TO_TICKS(100)),
                  ESP_ERR_TIMEOUT);
    rt_printf("runtime: MISSING_READY_TIMEOUT_PASS\n");

    require_error("result_C", spi_slave_get_trans_result(SPI2_HOST, &done, portMAX_DELAY), ESP_OK);
    const uint8_t rx_c_expected[TRANSFER_BYTES] = {0x31, 0x32, 0x33, 0x34};
    check_result("result_C", done, &trans_c, TRANSFER_BITS, 0, rx_c, rx_c_expected, sizeof(rx_c_expected));
    rt_printf("runtime: C_PASS\n");

    /* Drain every descriptor, then prove the ESP-IDF driver can be freed and re-armed. */
    require_error("spi_slave_free", spi_slave_free(SPI2_HOST), ESP_OK);
    require_error("ready_high_before_reinit", gpio_set_level(PIN_INT, 1), ESP_OK);
    armed_token = 0;
    memset(rx_d, 0xCC, sizeof(rx_d));
    configure_spi();
    require_error("queue_D_after_reinit", spi_slave_queue_trans(SPI2_HOST, &trans_d, 0), ESP_OK);
    wait_for_armed_token(4, "queue_D_rearmed");
    rt_printf("runtime: DRIVER_REINIT_READY\n");

    require_error("result_D_after_reinit",
                  spi_slave_get_trans_result(SPI2_HOST, &done, portMAX_DELAY), ESP_OK);
    const uint8_t rx_d_expected[TRANSFER_BYTES] = {0x41, 0x42, 0x43, 0x44};
    check_result("result_D_after_reinit", done, &trans_d, TRANSFER_BITS, 0,
                 rx_d, rx_d_expected, sizeof(rx_d_expected));
    require_error("ready_high_after_D", gpio_set_level(PIN_INT, 1), ESP_OK);
    rt_printf("runtime: D_PASS\n");
    rt_printf("runtime: CONSOLE_RECONNECT_WAITS %u retries=%u\n", console_waits, console_retries);
    rt_printf("runtime: PASS\n");
}

void app_main(void)
{
    app_test();
    for (;;) {
        vTaskDelay(portMAX_DELAY);
    }
}
