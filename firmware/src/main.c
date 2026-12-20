/*
 * BLE_Env_Node_nRF54L15 — Reference Zephyr RTOS / nRF Connect SDK Firmware
 * Hardware: Custom 2-Layer PCB (Nordic nRF54L15-QFAA + Bosch BME280 + CR2032)
 *
 * Functionality:
 *   1. Samples Temperature, Relative Humidity & Barometric Pressure from Bosch BME280 (I2C 0x76)
 *   2. Encodes BLE Environmental Sensing Service (ESS, UUID 0x181A) advertising payload
 *   3. Operates in duty-cycled System ON low-power sleep optimized for CR2032 coin-cell operation
 */

#include <zephyr/kernel.h>
#include <zephyr/device.h>
#include <zephyr/devicetree.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/sensor.h>
#include <zephyr/bluetooth/bluetooth.h>
#include <zephyr/bluetooth/uuid.h>

#include "ess_codec.h"

#define ADV_UPDATE_INTERVAL_SEC  10

static const struct gpio_dt_spec status_led = GPIO_DT_SPEC_GET(DT_ALIAS(led0), gpios);
static const struct device *const bme280_dev = DEVICE_DT_GET(DT_ALIAS(env_sensor));

/* BLE Environmental Sensing Service (0x181A) packed telemetry frame:
 *   [0..1] UUID 0x181A (little-endian)
 *   [2..3] Temperature in 0.01 degC (int16_t)
 *   [4..5] Humidity in 0.01 %RH (uint16_t)
 *   [6..9] Pressure in 0.1 Pa (uint32_t)
 */
static uint8_t ess_service_data[ESS_FRAME_SIZE] = { 0x1A, 0x18, 0 };

static const struct bt_data ad[] = {
    BT_DATA_BYTES(BT_DATA_FLAGS, (BT_LE_AD_GENERAL | BT_LE_AD_NO_BREDR)),
    BT_DATA(BT_DATA_SVC_DATA16, ess_service_data, sizeof(ess_service_data)),
};

static void sample_bme280_and_encode(void)
{
    struct sensor_value temp, press, hum;

    if (sensor_sample_fetch(bme280_dev) < 0) {
        return;
    }

    sensor_channel_get(bme280_dev, SENSOR_CHAN_AMBIENT_TEMP, &temp);
    sensor_channel_get(bme280_dev, SENSOR_CHAN_HUMIDITY, &hum);
    sensor_channel_get(bme280_dev, SENSOR_CHAN_PRESS, &press);

    ess_encode_frame(ess_service_data,
                     temp.val1, temp.val2,
                     hum.val1, hum.val2,
                     press.val1, press.val2);
}

int main(void)
{
    if (!gpio_is_ready_dt(&status_led) || !device_is_ready(bme280_dev)) {
        return -ENODEV;
    }

    gpio_pin_configure_dt(&status_led, GPIO_OUTPUT_INACTIVE);

    if (bt_enable(NULL) != 0) {
        return -EIO;
    }

    sample_bme280_and_encode();

    /* Non-connectable slow advertising interval (1000 ms) for ultra-low average current */
    struct bt_le_adv_param adv_param = BT_LE_ADV_PARAM_INIT(
        BT_LE_ADV_OPT_USE_NAME,
        BT_GAP_ADV_SLOW_INT_MIN,
        BT_GAP_ADV_SLOW_INT_MAX,
        NULL
    );

    bt_le_adv_start(&adv_param, ad, ARRAY_SIZE(ad), NULL, 0);

    /* Brief boot heartbeat pulse (2 ms) on D1 (P2.09) */
    gpio_pin_set_dt(&status_led, 1);
    k_msleep(2);
    gpio_pin_set_dt(&status_led, 0);

    while (1) {
        k_sleep(K_SECONDS(ADV_UPDATE_INTERVAL_SEC));
        sample_bme280_and_encode();
        bt_le_adv_update_data(ad, ARRAY_SIZE(ad), NULL, 0);
    }

    return 0;
}
