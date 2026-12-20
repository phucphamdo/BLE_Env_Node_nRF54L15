/*
 * Host C99 Unit Tests for Production BLE ESS (UUID 0x181A) Codec
 * ===============================================================
 * Directly compiles and exercises firmware/src/ess_codec.c — the exact
 * portable codec linked by firmware/src/main.c.
 */

#include <assert.h>
#include <stdint.h>
#include <stdio.h>

#include "ess_codec.h"

static void test_room_temperature_frame(void)
{
    uint8_t frame[ESS_FRAME_SIZE] = {0};
    uint16_t uuid = 0;
    int16_t temp_centi = 0;
    uint16_t hum_centi = 0;
    uint32_t press_deci_pa = 0;

    /* 25.34 degC, 61.50 %RH, 101.3250 kPa (1013.25 hPa = 1013250 deci-Pa) */
    ess_encode_frame(frame, 25, 340000, 61, 500000, 101, 325000);
    assert(ess_decode_frame(frame, &uuid, &temp_centi, &hum_centi, &press_deci_pa) == 0);

    assert(uuid == ESS_SERVICE_UUID);
    assert(temp_centi == 2534);
    assert(hum_centi == 6150U);
    assert(press_deci_pa == 1013250U);
    printf("[OK] Room Temp Frame: 25.34 C | 61.50 %%RH | 1013.25 hPa -> 10B LE round-trip verified\n");
}

static void test_subzero_negative_temperature(void)
{
    uint8_t frame[ESS_FRAME_SIZE] = {0};
    uint16_t uuid = 0;
    int16_t temp_centi = 0;
    uint16_t hum_centi = 0;
    uint32_t press_deci_pa = 0;

    /* -12.45 degC in Zephyr sensor_value: val1 = -12, val2 = -450000 */
    ess_encode_frame(frame, -12, -450000, 40, 250000, 99, 810000);
    assert(ess_decode_frame(frame, &uuid, &temp_centi, &hum_centi, &press_deci_pa) == 0);

    assert(uuid == ESS_SERVICE_UUID);
    assert(temp_centi == -1245);
    assert(hum_centi == 4025U);
    assert(press_deci_pa == 998100U);
    printf("[OK] Sub-Zero Frame : -12.45 C (two's comp 0x%04X) | 40.25 %%RH | 998.10 hPa\n",
           (uint16_t)temp_centi);
}

static void test_boundary_and_clamping(void)
{
    uint8_t frame[ESS_FRAME_SIZE] = {0};
    int16_t temp_centi = 0;
    uint16_t hum_centi = 0;
    uint32_t press_deci_pa = 0;

    /* BME280 datasheet extremes: -40.00 C, 100.00 %RH, 30.0000 kPa (300 hPa) */
    ess_encode_frame(frame, -40, 0, 100, 0, 30, 0);
    assert(ess_decode_frame(frame, NULL, &temp_centi, &hum_centi, &press_deci_pa) == 0);
    assert(temp_centi == -4000);
    assert(hum_centi == 10000U);
    assert(press_deci_pa == 300000U);

    /* +85.00 C, 0.00 %RH, 110.0000 kPa (1100 hPa) */
    ess_encode_frame(frame, 85, 0, 0, 0, 110, 0);
    assert(ess_decode_frame(frame, NULL, &temp_centi, &hum_centi, &press_deci_pa) == 0);
    assert(temp_centi == 8500);
    assert(hum_centi == 0U);
    assert(press_deci_pa == 1100000U);

    /* Out-of-range humidity/pressure saturation guards */
    ess_encode_frame(frame, 20, 0, 125, 0, -5, 0);
    assert(ess_decode_frame(frame, NULL, &temp_centi, &hum_centi, &press_deci_pa) == 0);
    assert(hum_centi == 10000U);
    assert(press_deci_pa == 0U);

    /* Invalid UUID & NULL pointer checks */
    frame[0] = 0x00U;
    assert(ess_decode_frame(frame, NULL, &temp_centi, &hum_centi, &press_deci_pa) == -1);
    assert(ess_decode_frame(NULL, NULL, &temp_centi, &hum_centi, &press_deci_pa) == -1);
    ess_encode_frame(NULL, 0, 0, 0, 0, 0, 0);

    printf("[OK] Extremes, Clamping & Guard Checks passed\n");
}

int main(void)
{
    printf("=== BLE ESS (UUID 0x181A) Production Codec C99 Unit Tests ===\n");
    test_room_temperature_frame();
    test_subzero_negative_temperature();
    test_boundary_and_clamping();
    printf("PASS: All production ess_codec.c assertions passed.\n");
    return 0;
}
