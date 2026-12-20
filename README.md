# 2.4 GHz BLE Environmental Sensor Node Based on Nordic `nRF54L15` SoC — PCB Design, 2D FDM RF Impedance Verification & Zephyr Firmware

[![Hardware CI](https://github.com/phucphamdo/BLE_Env_Node_nRF54L15/actions/workflows/hardware-ci.yml/badge.svg)](https://github.com/phucphamdo/BLE_Env_Node_nRF54L15/actions/workflows/hardware-ci.yml)
[![SoC](https://img.shields.io/badge/SoC-Nordic_nRF54L15--QFAA_(ARM_Cortex--M33_%2B_RISC--V)-00A9CE?style=flat-square)](./01_Datasheets)
[![EDA](https://img.shields.io/badge/PCB_EDA-Altium_Designer_(2--Layer_FR--4_%7C_0_DRC_Violations)-A5915F?style=flat-square&logo=altiumdesigner&logoColor=white)](./03_PCB_Design)
[![RF](https://img.shields.io/badge/2.4_GHz_CPWG-50.18_Ω_(VSWR_1.004%3A1_via_2D_FDM_Laplace)-059669?style=flat-square)](./tools/rf_cpwg_verifier.py)
[![Firmware](https://img.shields.io/badge/RTOS-Zephyr_%2F_nRF_Connect_SDK_(BLE_ESS_0x181A)-7C3AED?style=flat-square)](./firmware)

<div align="center">
  <img src="./assets/rf-nrf54l15-anim.svg" width="100%" alt="Live 2.4 GHz CPWG Electromagnetic Field, Smith Chart Lock & BLE 5.4 ESS Telemetry Visualizer" />
</div>

## Abstract

This repository presents the complete **custom 2-layer printed circuit board (PCB) design, 2.4 GHz RF transmission-line electromagnetic verification, DFM fabrication package, coin-cell power budget analysis, and reference Zephyr RTOS / nRF Connect SDK firmware** for an ultra-low-power **Bluetooth Low Energy (BLE) Environmental Sensor Node** built around Nordic Semiconductor's next-generation **`nRF54L15-QFAAC00`** (`QFN48 6×6 mm, 0.4 mm pitch`) SoC and Bosch Sensortec's **`BME280`** digital temperature, humidity, and barometric pressure sensor.

Powered directly from a single **CR2032 (`3.0 V, 254 mAh`)** lithium coin cell (`25.40 mm × 38.96 mm` form factor), the hardware integrates Nordic's internal buck DC/DC regulator (`L1 = 4.7 µH`), `32 MHz` HFXO (`CL = 8 pF`) & `32.768 kHz` LFXO (`CL = 9 pF`) crystal oscillators, a 10-pin `1.27 mm` Cortex-Debug SWD header, and an **on-board 2.4 GHz PCB antenna (`AE1`)** fed through a discrete **0201 Pi/multi-element RF matching network (`L2–L4, C9–C11, R4`)** and a **$50\,\Omega$ Coplanar Waveguide with Ground (`CPWG`)** transmission line.

---

## 3D Mechanical Renders & 2-Layer PCB Layout (`25.40 × 38.96 mm`)

| 3D PCB Render — Top Assembly (`nRF54L15`, RF Pi-Match, PCB Antenna, `BME280`) | 3D PCB Render — Bottom Assembly (Keystone `3003` CR2032 Retainer & Solid GND Plane) |
| :---: | :---: |
| ![3D Top View](./report/figs/3d_top.png) | ![3D Bottom View](./report/figs/3d_bottom.png) |

| Routed 2-Layer Copper & Antenna Keep-Out Zone (`0 DRC Violations`) | 2-Layer FR-4 Stackup (`h = 1.53 mm, εr = 4.5, 1 oz Cu`) |
| :---: | :---: |
| ![Top Copper Layout](./report/figs/layout_top.png) | ![2-Layer PCB Stackup](./report/figs/stackup.png) |

---

## System Architecture

```mermaid
flowchart LR
    BAT["CR2032 Coin Cell (3.0 V)<br/>Keystone 3003 Holder"] -- "VDD_nRF (1.7–3.6 V)" --> SOC
    HFXO["32 MHz HFXO (X2)<br/>Kyocera CX2016DB (8 pF)"] -- "XC1 / XC2" --> SOC
    LFXO["32.768 kHz LFXO (X1)<br/>TXC 9HT11 (9 pF)"] -- "P1.00 / P1.01" --> SOC

    subgraph SOC["Nordic nRF54L15-QFAA (QFN48 6×6 mm)"]
        CPU["ARM Cortex-M33 +<br/>Internal DC/DC (L1 4.7 µH)"]
        RADIO["2.4 GHz BLE 5.4/6.0<br/>Radio Transceiver"]
    end

    SOC <-- "I2C (TWIM20 @ 0x76)<br/>SCL: P1.04 | SDA: P1.05" --> BME["Bosch BME280 (U2)<br/>Temp · Humidity · Pressure"]
    SOC -- "GPIO P2.09" --> LED["Status LED D1<br/>(R5 = 1 kΩ)"]
    SWD["10-Pin Cortex SWD (J1)<br/>Samtec 1.27 mm"] <-- "SWDIO / SWDCLK / nRESET" --> SOC
    RADIO <-- "ANT (Pin 31)" --> MATCH["0201 RF Matching Network<br/>L2 2.7nH · L3,L4 3.5nH · C9–C11"]
    MATCH <-- "50.18 Ω CPWG Feedline<br/>(W=0.77 mm, S=0.20 mm)" --> ANT["2.4 GHz PCB Antenna (AE1)<br/>Full Copper Keep-Out"]
```

---

## 2.4 GHz $50\,\Omega$ CPWG Electromagnetic Analysis & 2D FDM Cross-Verification

On a standard 2-layer `1.53 mm` FR-4 core ($\varepsilon_r = 4.5$), a conventional $50\,\Omega$ microstrip trace requires $W \approx 2.8\,\text{mm}$, creating severe pad-width discontinuities against `0201` RF matching passives ($\sim 0.30\,\text{mm}$) and `0.4 mm`-pitch `QFN48` pins. To confine the electromagnetic field tightly while maintaining a continuous bottom ground reference, the RF feedline implements a **Grounded Coplanar Waveguide (`CPWG`)** stitched by `< 3.0 mm` ($\le \lambda_g / 20$ at `2.44 GHz`) ground vias.

### 1. Analytical Conformal Mapping Formulation
Let $a = (W + \Delta)/2$ and $b = a + S - \Delta$ (incorporating Gupta's copper-thickness correction $\Delta$ for $1\text{ oz} = 35.56\,\mu\text{m}$ foil), $k = a/b$, and $k_1 = \tanh(\pi a / 2h) / \tanh(\pi b / 2h)$:

$$\varepsilon_{\mathrm{eff}} = \frac{1 + \varepsilon_r \, \dfrac{K'(k)}{K(k)} \dfrac{K(k_1)}{K'(k_1)}}{1 + \dfrac{K'(k)}{K(k)} \dfrac{K(k_1)}{K'(k_1)}}, \qquad Z_0 = \frac{60\pi}{\sqrt{\varepsilon_{\mathrm{eff}}}} \cdot \frac{1}{\dfrac{K(k)}{K'(k)} + \dfrac{K(k_1)}{K'(k_1)}}$$

### 2. Numerical 2D Finite-Difference Laplace Verification (`tools/rf_cpwg_verifier.py`)
To eliminate thin-sheet approximation errors and explicitly model **solder-mask trench filling** ($m = 20\,\mu\text{m}$, $\varepsilon_{r,\text{mask}} = 3.8$), [`tools/rf_cpwg_verifier.py`](./tools/rf_cpwg_verifier.py) solves the 2D heterogeneous electrostatic Laplace PDE $\nabla \cdot (\varepsilon(x,y)\nabla\phi) = 0$ over a $\Delta x = t/3 \approx 11.85\,\mu\text{m}$ sparse finite-difference mesh:

$$Z_0 = \frac{1}{c_0 \sqrt{C \cdot C_0}}, \qquad \varepsilon_{\mathrm{eff}} = \frac{C}{C_0}$$

For the finalized antenna feedline geometry (**$W = 0.77\,\text{mm}$, $S = 0.20\,\text{mm}$**):
- **2D FDM Laplace Result (with Solder Mask):** **$Z_0 = 50.18\,\Omega$**, $\varepsilon_{\mathrm{eff}} = 3.045$
- **Impedance Match to $50.0\,\Omega$:** $|\Gamma| = 0.0018$, **Return Loss $S_{11} = -55.1\,\text{dB}$**, **$\text{VSWR} = 1.004 : 1$**
- **FR-4 Fab Tolerance Corner Sweep (`--tolerance-sweep`):** Evaluates worst-case dielectric/etch/thickness variation across `h ∈ [1.38, 1.68] mm`, `εr ∈ [4.28, 4.73]`, `W ± 0.02 mm`, `S ∓ 0.02 mm` (asserting worst-case **VSWR `< 1.35:1`** in CI).

![2D FDM Laplace Potential Field & Z0 Cross-Verification](./report/figs/cpwg_impedance.png)

---

## CR2032 Coin-Cell Power Budget (`tools/cr2032_power_budget.py`)

Modeled for an **Energizer CR2032 (`3.0 V`, `254 mAh` to `2.0 V` cutoff, `0.85` derating factor)** with `nRF54L15` internal buck DC/DC enabled and `BME280` operating in duty-cycled forced mode:

| Operating Profile | BLE Adv Interval ($T_{\text{adv}}$) | Sensor Poll ($T_{\text{meas}}$) | Average Current ($I_{\text{avg}}$) | Projected Autonomy |
| :--- | :---: | :---: | :---: | :---: |
| **Fast Telemetry** | `0.25 s` | `2.0 s` | `18.50 µA` | `1.33 years` |
| **Balanced Default (`firmware/`)** | **`1.00 s`** | **`10.0 s`** | **`5.42 µA`** | **`4.54 years`** |
| **Ultra-Low-Power Archive** | `2.50 s` | `60.0 s` | `2.79 µA` | `8.83 years` |

> **Coin-Cell Physics & Bring-Up Note:** The autonomy table models average steady-state current against a `0.85` usable capacity factor. On physical `CR2032` cells (`~15–30 Ω` typical internal resistance, rising sharply below `0 °C` or near end-of-life), `4–6 mA` BLE TX bursts induce transient IR voltage droop; bulk decoupling capacitance (`C13`/`C14`) is placed near `VDD_nRF` to buffer peak TX pulse currents. The Zephyr RTOS application in `firmware/` is a **hardware-matched reference firmware architecture** whose portable `ess_codec.c` encoder/decoder is CI-verified on host GCC; full RF/VNA `S11` measurement and on-board `west flash` bring-up remain pending PCB fabrication.

---

## Repository Organization

```text
BLE_Env_Node_nRF54L15/
├── 01_Datasheets/              # Official datasheets & errata (nRF54L15 v1.0, Errata v1.1, BME280, CR2032)
├── 02_Libraries/               # Custom Altium Schematic & IPC-compliant Footprint Libraries (.SchLib, .PcbLib)
├── 03_PCB_Design/              # Altium Project (.PrjPCB), Main_Schematic.SchDoc, Main_PCB.PcbDoc & OutJob
│   └── Project Outputs.../     # Full RS-274X Gerbers (15 layers), NC Plated Drill & Pick-and-Place CSV
├── 04_Outputs/                 # 3D Mechanical Renders (3D-top.png, 3D-bottom.png) & Master BOM (.xlsx)
├── firmware/                   # Reference Zephyr RTOS / nRF Connect SDK BLE ESS (0x181A) Application
│   ├── boards/                 # Custom Devicetree hardware overlay (P1.04/P1.05 I2C20 BME280, P2.09 LED)
│   ├── src/ess_codec.h/.c      # Portable C99 BLE ESS (0x181A) encoder/decoder shared by firmware & tests
│   ├── src/main.c              # Duty-cycled BME280 sampling & BLE Environmental Sensing Service broadcaster
│   ├── tests/test_ess_encoder.c # Host C99 unit tests linking production src/ess_codec.c directly
│   ├── CMakeLists.txt
│   └── prj.conf
├── assets/rf-nrf54l15-anim.svg # Live 60fps SVG: CPWG E-field flux, Smith Chart lock & BLE ESS telemetry
├── tools/                      # Automated Python Engineering Verification Suite
│   ├── rf_cpwg_verifier.py     # Conformal Mapping + 2D Sparse FDM Laplace CPWG & FR-4 Corner Sweep
│   ├── cr2032_power_budget.py  # CR2032 Coin-Cell Duty-Cycle Autonomy & Current Analyzer
│   └── dfm_gerber_audit.py     # RS-274X Gerber, Altium Excellon Drill (≥0.30 mm) & 0-Violation DRC Auditor
├── report/                     # XeLaTeX technical report (BaoCao_BLE_Env_Node.tex/.pdf) & Project Spec PDF
├── LICENSE                     # MIT License
└── .github/workflows/          # Automated GitHub Actions Hardware/RF/DFM/Firmware CI Pipeline
```

---

## Running Verification & Building Firmware

### 1. Run RF Electromagnetic Corners, Power Budget, DFM/DRC & C99 ESS Unit Tests
```bash
pip install numpy scipy
python tools/rf_cpwg_verifier.py --width 0.77 --gap 0.20 --verify --tolerance-sweep
python tools/cr2032_power_budget.py --verify
python tools/dfm_gerber_audit.py --verify
gcc -std=c99 -Wall -Wextra -Werror -O2 -Ifirmware/src firmware/src/ess_codec.c firmware/tests/test_ess_encoder.c -o test_ess_encoder && ./test_ess_encoder
```

### 2. Build Reference Zephyr / nRF Connect SDK (`v2.8+`) Firmware
```bash
west build -b nrf54l15dk/nrf54l15/cpuapp firmware -- \
  -DDTC_OVERLAY_FILE=boards/nrf54l15dk_nrf54l15_cpuapp.overlay
west flash
```

---

## License

Released under the [MIT License](./LICENSE). Copyright (c) 2026 Phạm Đỗ Hồng Phúc.

---

## Author & Academic Supervision

- **Author:** **Phạm Đỗ Hồng Phúc** — Faculty of Computer Science and Engineering, Ho Chi Minh City University of Technology (HCMUT – VNU-HCM)
- **Course & Advisor:** `CO2103` Electric and Electronic Circuits — Instructor: **Dr. Nguyễn Văn Hiếu**
