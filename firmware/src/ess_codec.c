#include "ess_codec.h"

#include <stddef.h>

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

void ess_encode_frame(uint8_t frame[ESS_FRAME_SIZE],
                      int32_t temp_val1, int32_t temp_val2,
                      int32_t hum_val1,  int32_t hum_val2,
                      int32_t press_val1, int32_t press_val2)
{
    if (frame == NULL) {
        return;
    }

    int32_t temp_scaled = temp_val1 * 100 + temp_val2 / 10000;
    if (temp_scaled > INT16_MAX) {
        temp_scaled = INT16_MAX;
    } else if (temp_scaled < INT16_MIN) {
        temp_scaled = INT16_MIN;
    }

    int32_t hum_scaled = hum_val1 * 100 + hum_val2 / 10000;
    if (hum_scaled < 0) {
        hum_scaled = 0;
    } else if (hum_scaled > 10000) {
        hum_scaled = 10000;
    }

    /* Zephyr BME280 reports pressure in kPa -> convert to 0.1 Pa (x10000) */
    int64_t press_scaled = (int64_t)press_val1 * 10000LL + (int64_t)(press_val2 / 100);
    if (press_scaled < 0) {
        press_scaled = 0;
    } else if (press_scaled > (int64_t)UINT32_MAX) {
        press_scaled = (int64_t)UINT32_MAX;
    }

    put_le16((uint16_t)ESS_SERVICE_UUID, &frame[0]);
    put_le16((uint16_t)(int16_t)temp_scaled, &frame[2]);
    put_le16((uint16_t)hum_scaled, &frame[4]);
    put_le32((uint32_t)press_scaled, &frame[6]);
}

int ess_decode_frame(const uint8_t frame[ESS_FRAME_SIZE],
                     uint16_t *uuid_out,
                     int16_t *temp_centi_out,
                     uint16_t *hum_centi_out,
                     uint32_t *press_deci_pa_out)
{
    if (frame == NULL) {
        return -1;
    }

    uint16_t uuid = get_le16(&frame[0]);
    if (uuid != ESS_SERVICE_UUID) {
        return -1;
    }

    if (uuid_out != NULL) {
        *uuid_out = uuid;
    }
    if (temp_centi_out != NULL) {
        *temp_centi_out = (int16_t)get_le16(&frame[2]);
    }
    if (hum_centi_out != NULL) {
        *hum_centi_out = get_le16(&frame[4]);
    }
    if (press_deci_pa_out != NULL) {
        *press_deci_pa_out = get_le32(&frame[6]);
    }

    return 0;
}
