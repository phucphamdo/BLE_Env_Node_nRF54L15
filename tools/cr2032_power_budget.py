#!/usr/bin/env python3
"""
CR2032 Coin-Cell Battery Lifetime & Duty-Cycle Power Budget Model
=================================================================
Models average current consumption and projected battery life for the
BLE_Env_Node_nRF54L15 hardware node powered directly from an Energizer CR2032
(nominal 3.0 V, 254 mAh capacity to 2.0 V cutoff, 85% derating factor for
self-discharge and pulse impedance).
"""

import argparse
import sys


def compute_lifetime(
    adv_interval_s: float,
    meas_interval_s: float,
    capacity_mah: float = 254.0,
    derating: float = 0.85,
):
    # Hardware electrical parameters from nRF54L15 v1.0 & Bosch BME280 datasheets (DC/DC @ 3.0 V):
    i_sleep_ua = 1.2           # nRF54L15 System ON idle + LFXO 32.768 kHz + BME280 sleep (0.1 uA)
    q_ble_adv_uc = 3.8         # 3-channel BLE 0 dBm non-connectable advertising event charge (uC = uA*s)
    q_bme280_forced_uc = 4.2   # BME280 1x T/P/H forced-mode conversion + I2C readout burst (uC)

    i_adv_avg_ua = q_ble_adv_uc / adv_interval_s
    i_meas_avg_ua = q_bme280_forced_uc / meas_interval_s
    i_total_ua = i_sleep_ua + i_adv_avg_ua + i_meas_avg_ua

    usable_mah = capacity_mah * derating
    hours = (usable_mah * 1000.0) / i_total_ua
    years = hours / (24.0 * 365.25)
    return i_total_ua, hours, years


def main() -> int:
    parser = argparse.ArgumentParser(description="CR2032 Power Budget Analyzer for BLE_Env_Node_nRF54L15")
    parser.add_argument("--verify", action="store_true", help="Run CI verification assertions")
    args = parser.parse_args()

    profiles = [
        ("Fast Telemetry", 0.25, 2.0),
        ("Balanced Default (Firmware)", 1.00, 10.0),
        ("Ultra-Low-Power Archive", 2.50, 60.0),
    ]

    print("=== CR2032 (254 mAh, 0.85 Derated) Duty-Cycle Power Budget ===")
    print(f"{'Operating Profile':<28} | {'T_adv (s)':>9} | {'T_meas (s)':>10} | {'I_avg (uA)':>10} | {'Autonomy':>10}")
    print("-" * 79)
    for name, t_adv, t_meas in profiles:
        i_ua, _, yrs = compute_lifetime(t_adv, t_meas)
        print(f"{name:<28} | {t_adv:>9.2f} | {t_meas:>10.1f} | {i_ua:>10.2f} | {yrs:>7.2f} yr")

    if args.verify:
        i_def, _, yrs_def = compute_lifetime(1.0, 10.0)
        assert 1.0 < i_def < 15.0, f"Unexpected average current: {i_def} uA"
        assert yrs_def >= 3.0, f"Expected >= 3.0 years autonomy in balanced mode, got {yrs_def:.2f} yr"
        print("PASS: CR2032 duty-cycle power budget achieves > 3 years multi-year coin-cell operation.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
