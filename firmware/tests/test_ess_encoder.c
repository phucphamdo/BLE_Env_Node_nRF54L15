/*
 * Host C99 Unit Tests for BLE Environmental Sensing Service (UUID 0x181A) Frame Encoder
 * ======================================================================================
 * Mirrors the exact 10-byte little-endian advertising payload packing used in
 * firmware/src/main.c:
 *   [0..1] UUID 0x181A (little-endian: 0x1A, 0x18)
 *   [2..3] Temperature in 0.01 degC (signed int16_t, two's complement)
 *   [4..5] Relative Humidity in 0.01 %RH (uint16_t)
 *   [6..9] Barometric Pressure in 0.1 Pa (uint32_t)
 */

#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

static void put_le16(uint16_t val, uint8_t *dst)
{
    dst[0] = (uint8_t)(val & 0xFFU);
    dst[1] = (uint8_t)((val >> 8) & 0xFFU);
}

static void put_le32(uint32_t val, uint8_t *dst)
{
    dst[0] = (uint8_t)(val & 0xFFU);
    dst[1] = (uint8_t)((val >> 8) & 0xFFU);
    dst[2] = (uint8_t)((val >> 16) & 0xFFU);
    dst[3] = (uint8_t)((val >> 24) & 0xFFU);
}

static uint16_t get_le16(const uint8_t *src)
{
    return (uint16_t)((uint16_t)src[0] | ((uint16_t)src[1] << 8));
}

static uint32_t get_le32(const uint8_t *src)
{
    return (uint32_t)src[0]
         | ((uint32_t)src[1] << 8)
         | ((uint32_t)src[2] << 16)
         | ((uint32_t)src[3] << 24);
}

static void encode_ess_frame(uint8_t frame[10], int32_t t_val1, int32_t t_val2,
                             int32_t h_val1, int32_t h_val2,
                             int32_t p_val1, int32_t p_val2)
{
    frame[0] = 0x1A;
    frame[1] = 0x18;

    int16_t temp_centi = (int16_t)(t_val1 * 100 + t_val2 / 10000);
    uint16_t hum_centi = (uint16_t)(h_val1 * 100 + h_val2 / 10000);
    /* Zephyr BME280 reports pressure in kPa -> convert to 0.1 Pa (x10000) */
    uint32_t press_deci_pa = (uint32_t)(p_val1 * 10000 + p_val2 / 100);

    put_le16((uint16_t)temp_centi, &frame[2]);
    put_le16(hum_centi, &frame[4]);
    put_le32(press_deci_pa, &frame[6]);
}

static void test_room_temperature_frame(void)
{
    uint8_t frame[10] = {0};
    /* 25.34 degC, 61.50 %RH, 101.3250 kPa (1013.25 hPa = 1013250 deci-Pa) */
    encode_ess_frame(frame, 25, 340000, 61, 500000, 101, 325000);

    assert(get_le16(&frame[0]) == 0x181AU);
    assert((int16_t)get_le16(&frame[2]) == 2534);
    assert(get_le16(&frame[4]) == 6150U);
    assert(get_le32(&frame[6]) == 1013250U);
    printf("[OK] Room Temp Frame: 25.34 C | 61.50 %%RH | 1013.25 hPa -> 10B LE verified\n");
}

static void test_subzero_negative_temperature(void)
{
    uint8_t frame[10] = {0};
    /* -12.45 degC in Zephyr sensor_value: val1 = -12, val2 = -450000 */
    encode_ess_frame(frame, -12, -450000, 40, 250000, 99, 810000);

    assert(get_le16(&frame[0]) == 0x181AU);
    assert((int16_t)get_le16(&frame[2]) == -1245);
    assert(get_le16(&frame[4]) == 4025U);
    assert(get_le32(&frame[6]) == 998100U);
    printf("[OK] Sub-Zero Frame : -12.45 C (two's comp 0x%04X) | 40.25 %%RH | 998.10 hPa\n",
           get_le16(&frame[2]));
}

static void test_boundary_extremes(void)
{
    uint8_t frame[10] = {0};
    /* BME280 datasheet extremes: -40.00 C, 100.00 %RH, 30.0000 kPa (300 hPa) */
    encode_ess_frame(frame, -40, 0, 100, 0, 30, 0);
    assert((int16_t)get_le16(&frame[2]) == -4000);
    assert(get_le16(&frame[4]) == 10000U);
    assert(get_le32(&frame[6]) == 300000U);

    /* +85.00 C, 0.00 %RH, 110.0000 kPa (1100 hPa) */
    encode_ess_frame(frame, 85, 0, 0, 0, 110, 0);
    assert((int16_t)get_le16(&frame[2]) == 8500);
    assert(get_le16(&frame[4]) == 0U);
    assert(get_le32(&frame[6]) == 1100000U);
    printf("[OK] BME280 Spec Extremes: [-40 C..+85 C], [0..100 %%RH], [300..1100 hPa] passed\n");
}

int main(void)
{
    printf("=== BLE ESS (UUID 0x181A) Firmware Frame Encoder C99 Unit Tests ===\n");
    test_room_temperature_frame();
    test_subzero_negative_temperature();
    test_boundary_extremes();
    printf("PASS: All BLE ESS 10-byte little-endian encoding assertions passed.\n");
    return 0;
}
