# BLE_Env_Node_nRF54L15

[![CI](https://github.com/phucphamdo/BLE_Env_Node_nRF54L15/actions/workflows/hardware-ci.yml/badge.svg)](https://github.com/phucphamdo/BLE_Env_Node_nRF54L15/actions/workflows/hardware-ci.yml)

A small 2-layer board (25.4 x 39 mm) that measures temperature, humidity and pressure with a Bosch BME280 and sends the values over Bluetooth Low Energy from a Nordic nRF54L15. It runs from one CR2032 coin cell. Designed in Altium for the course CO2103 (Electric and Electronic Circuits, HCMUT), instructor Dr. Nguyễn Văn Hiếu. The board has not been built yet, so everything here is design files, calculations and reference firmware.

| Top | Bottom |
| :-: | :-: |
| ![top](./report/figs/3d_top.png) | ![bottom](./report/figs/3d_bottom.png) |

## What's in the design

- nRF54L15 (QFN48) with the internal buck converter, 32 MHz and 32.768 kHz crystals
- BME280 on I2C (address 0x76), one status LED, 10-pin SWD header
- On-board 2.4 GHz PCB antenna, fed through a small matching network (0201 parts) and a 50 ohm coplanar waveguide with ground
- CR2032 in a Keystone 3003 holder
- Altium DRC: 0 violations. Gerbers, drill, pick-and-place and BOM are in `03_PCB_Design` and `04_Outputs`.

## RF feedline

On 1.53 mm FR-4 a normal 50 ohm microstrip would be about 2.8 mm wide, much wider than the 0201 pads and the 0.4 mm pitch pins. So the feedline is a grounded coplanar waveguide: trace 0.77 mm, gap 0.20 mm, with ground vias along it.

`tools/rf_cpwg_verifier.py` checks the impedance two ways: closed-form conformal mapping, and a 2D finite-difference Laplace solve that includes the solder mask. It gives about 50.2 ohm (return loss around -55 dB, VSWR 1.004). Over typical FR-4 tolerance corners (thickness, er, trace width, gap) the worst case is VSWR 1.074. These are calculations only; I have not measured the board with a VNA.

![cpwg](./report/figs/cpwg_impedance.png)

## Battery life estimate

`tools/cr2032_power_budget.py` uses 254 mAh with 15% derating.

| Mode | Advertising | Sensor read | Avg current | Estimate |
| :-- | :-: | :-: | :-: | :-: |
| fast | 0.25 s | 2 s | 18.5 uA | 1.3 years |
| default | 1 s | 10 s | 5.4 uA | 4.5 years |
| slow | 2.5 s | 60 s | 2.8 uA | 8.8 years |

This is an average-current model. A real CR2032 has 15-30 ohm internal resistance and the radio draws a few mA during TX, so the voltage will dip at each burst (there are bulk capacitors near the supply for that), and capacity drops in the cold. Treat the numbers as a rough upper bound until it is measured.

## Firmware

`firmware/` is a Zephyr / nRF Connect SDK app that reads the BME280 and broadcasts the values as BLE Environmental Sensing service data (UUID 0x181A). The packing code lives in `firmware/src/ess_codec.c` with no Zephyr dependency, so the same file is unit-tested on a PC in CI. The rest has not been run on hardware yet.

```bash
west build -b nrf54l15dk/nrf54l15/cpuapp firmware -- -DDTC_OVERLAY_FILE=boards/nrf54l15dk_nrf54l15_cpuapp.overlay
```

## Checks

```bash
pip install numpy scipy
python tools/rf_cpwg_verifier.py --width 0.77 --gap 0.20 --verify --tolerance-sweep
python tools/cr2032_power_budget.py --verify
python tools/dfm_gerber_audit.py --verify      # checks the Gerber/drill files exist, drill >= 0.30 mm, DRC report = 0
gcc -std=c99 -Wall -Wextra -Werror -Ifirmware/src firmware/src/ess_codec.c firmware/tests/test_ess_encoder.c -o test_ess && ./test_ess
```

## Folders

```
01_Datasheets/   nRF54L15, BME280, CR2032
02_Libraries/    my Altium symbol and footprint libraries
03_PCB_Design/   Altium project, schematic, PCB, fabrication outputs
04_Outputs/      3D renders, BOM
firmware/        Zephyr app + C tests
tools/           Python checks above
report/          course report (XeLaTeX) and assignment spec
```

MIT license.
