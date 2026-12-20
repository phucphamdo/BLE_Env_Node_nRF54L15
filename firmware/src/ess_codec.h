#ifndef ESS_CODEC_H
#define ESS_CODEC_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define ESS_SERVICE_UUID 0x181AU
#define ESS_FRAME_SIZE   10U

/*
 * Pack a BLE Environmental Sensing Service (UUID 0x181A) 10-byte little-endian
 * advertising service-data frame directly from Zephyr struct sensor_value
 * integer (val1) and micro-unit fractional (val2) components:
 *   [0..1] UUID 0x181A (little-endian: 0x1A, 0x18)
 *   [2..3] Temperature in 0.01 degC (signed int16_t, two's complement)
 *   [4..5] Relative Humidity in 0.01 %RH (uint16_t, clamped to [0..10000])
 *   [6..9] Barometric Pressure in 0.1 Pa (uint32_t, from kPa sensor reading)
 */
void ess_encode_frame(uint8_t frame[ESS_FRAME_SIZE],
                      int32_t temp_val1, int32_t temp_val2,
                      int32_t hum_val1,  int32_t hum_val2,
                      int32_t press_val1, int32_t press_val2);

/* Decode a 10-byte little-endian ESS frame back into scaled integer units. */
int ess_decode_frame(const uint8_t frame[ESS_FRAME_SIZE],
                     uint16_t *uuid_out,
                     int16_t *temp_centi_out,
                     uint16_t *hum_centi_out,
                     uint32_t *press_deci_pa_out);

#ifdef __cplusplus
}
#endif

#endif /* ESS_CODEC_H */
