# AI-Based Low-Power Optimization for 180 nm CMOS VLSI Circuits

**Automated LTspice (BSIM3v3) Simulation, Latin Hypercube Sampling, and Random Forest Surrogate Optimization**

[![Technology](https://img.shields.io/badge/Technology-180nm_CMOS_BSIM3v3-1B365D?style=flat-square)](circuits/)
[![Simulator](https://img.shields.io/badge/Simulator-LTspice_24-334155?style=flat-square)](circuits/)
[![Model](https://img.shields.io/badge/Surrogate_Model-Random_Forest_(200_Trees)-1E293B?style=flat-square)](src/)
[![Test R2](https://img.shields.io/badge/Unseen_Test_R2-0.82_to_0.99-0F766E?style=flat-square)](data/training_metrics.json)
[![Verified Saving](https://img.shields.io/badge/18T_Full_Adder-+13.38%25_Power_%7C_+10.52%25_PDP-1B365D?style=flat-square)](data/ltspice_final_benchmark.csv)

| Field | Details |
| :--- | :--- |
| **Institution** | Adana Alparslan Türkeş Science and Technology University (ATÜ) |
| **Faculty & Department** | Faculty of Engineering — Department of Electrical and Electronics Engineering |
| **Course** | EEE 429 — Analog Integrated Circuits (2026–2027) |
| **Author** | Bengi Can Bengül (Student ID: `220103034`) |
| **Supervisor** | Assist. Prof. Dr. Amira Tandirović Gürsel |
| **Reference Study** | A. Murali et al., *IJARSCT*, Vol. 6, Issue 9, 2026 |

**Project Deliverables:** [Final Report (PDF)](docs/EEE429_Final_Project_Report_EN.pdf) | [Presentation (PDF)](docs/EEE429_Proje_Final_Sunumu.pdf) | [Presentation (PPTX)](docs/EEE429_Proje_Final_Sunumu.pptx) | [70x100 cm Poster (PDF)](docs/EEE429_Proje_Posteri_70x100.pdf) | [LTspice Circuits](circuits/) | [Python Source](src/)

---

## Abstract

Minimizing power consumption without degrading switching speed is a fundamental challenge in CMOS VLSI standard-cell design. Exhaustive transistor sizing (`Wn`, `Wp`, `L`) directly inside a SPICE simulator requires thousands of transient runs and quickly becomes impractical.

This repository presents an end-to-end, fully automated low-power optimization framework combining **180 nm CMOS LTspice (BSIM3v3.1 Level 49)** simulations with **Random Forest** surrogate modeling. Three foundational digital cells are evaluated at `VDD = 1.8 V`, `f_clk = 50 MHz`, and `C_load = 20 fF`: a **2-Transistor CMOS Inverter**, a **12-Transistor Static CMOS 2:1 Multiplexer**, and an **18-Transistor Hybrid Full Adder**. Using **Latin Hypercube Sampling (LHS)**, we generate **953 clean, rail-to-rail verified LTspice simulations** and train six 200-tree Random Forest models under a strict **80% training / 20% unseen test** protocol (`Unseen Test R² = 0.82 – 0.99`, zero data leakage).

The trained surrogate models scan **95,940 sizing candidates per circuit in under 1 second** subject to a strict timing constraint (`ΔDelay <= +5.0%`), and top candidates are re-simulated directly in LTspice for physical verification. All three cells satisfy the delay budget and reduce power, led by the **18T Hybrid Full Adder** with **`+13.38%` verified power reduction** and **`+10.52%` Power-Delay Product (PDP) energy improvement**. We further provide a transparent physical comparison against Murali et al. (2026), explaining how external load dominance limits savings on small 2T gates while multi-transistor cells achieve substantial real energy gains.

---

## Table of Contents

1. [Motivation and Problem Formulation](#1-motivation-and-problem-formulation)
2. [180 nm CMOS Circuits and LTspice Testbench](#2-180-nm-cmos-circuits-and-ltspice-testbench)
3. [Automated Optimization Methodology](#3-automated-optimization-methodology)
4. [Machine Learning Validation](#4-machine-learning-validation)
5. [Verified Physical LTspice Results](#5-verified-physical-ltspice-results)
6. [Critical Comparison with Reference Literature](#6-critical-comparison-with-reference-literature)
7. [Repository Structure and Module Reference](#7-repository-structure-and-module-reference)
8. [Reproducibility and Quick Start](#8-reproducibility-and-quick-start)
9. [Applications and Future Work](#9-applications-and-future-work)
10. [References and Citation](#10-references-and-citation)

---

## 1. Motivation and Problem Formulation

Dynamic switching power in CMOS logic circuits is governed by:

```text
P_dyn = alpha * C_total * VDD^2 * f
PDP   = Power * Delay   [fJ]
```

where `alpha` is the switching activity factor, `C_total = C_internal(Wn, Wp, L) + C_load` is the total switched capacitance, `VDD = 1.8 V` is the supply voltage, and `f` is the operating frequency.

Transistor sizing introduces a direct trade-off:
- Increasing channel widths (`Wn`, `Wp`) raises drive current and reduces propagation delay, but increases gate/junction capacitance and dynamic power.
- Decreasing widths lowers internal capacitance and power, but increases propagation delay and can degrade signal integrity if pushed too far.

**Optimization Objective:** For each standard cell at nominal operating conditions (`50 MHz`, `20 fF`, `1.8 V`), find transistor dimensions `(Wn*, Wp*, L*)` that minimize total average power while strictly maintaining:
- Propagation delay overhead: `ΔDelay <= +5.0%` relative to nominal sizing (`Wn = 0.36 um`, `Wp = 0.72 um`, `L = 0.18 um`).
- Full rail-to-rail output swing: `V_OH >= 1.80 V` and `V_OL ~ 0.0 V`.

---

## 2. 180 nm CMOS Circuits and LTspice Testbench

All simulations are executed in **LTspice 24** using 180 nm **BSIM3v3.1 (Level 49)** models (`circuits/generic180.mod`, `circuits/tsmc180.mod`). Input signals pass through CMOS input drivers for realistic rise/fall edges, and all pass-transistor and static blocks use 4-pin MOSFET symbols (`pmos4`, `nmos4`) with PMOS bulks tied to `VDD` and NMOS bulks tied to `GND` to prevent substrate body-diode conduction.

### Testbench Specification

| Parameter | Nominal Value | LHS Sweep Range | Purpose |
| :--- | :---: | :---: | :--- |
| Technology Node | 180 nm CMOS (BSIM3v3) | Fixed | Academic VLSI standard benchmark |
| Supply Voltage (`VDD`) | `1.80 V` | Fixed | Nominal 180 nm supply rail |
| Clock Frequency (`f_clk`) | `50 MHz` | `10 – 100 MHz` | Dynamic power & switching evaluation |
| Output Load (`C_load`) | `20 fF` | `5 – 50 fF` | Fan-out capacitance modeling |
| NMOS Width (`Wn`) | `0.36 um` | `0.22 – 1.80 um` | Pull-down drive strength control |
| PMOS Width (`Wp`) | `0.72 um` | `0.36 – 3.60 um` | Pull-up mobility compensation (`Wp ~ 2*Wn`) |
| Channel Length (`L`) | `0.18 um` | `0.18 – 0.36 um` | Resistance vs. leakage trade-off |

### 2.1 Circuit 1 — 2-Transistor CMOS Inverter (`circuits/inverter.asc`)
A complementary NOT gate composed of one pull-up PMOS (`MP1`) and one pull-down NMOS (`MN1`). Because both devices are never simultaneously conducting in steady state, static dissipation is minimal and output transitions remain rail-to-rail (`1.80 V / 0 V`).

<p align="center">
  <img src="figures/schematic_inverter.png" alt="2T CMOS Inverter Schematic" width="48%"/>
  <img src="figures/waveform_inverter.png" alt="2T CMOS Inverter LTspice Waveform" width="48%"/>
</p>

### 2.2 Circuit 2 — 12-Transistor Static CMOS 2:1 Multiplexer (`circuits/mux2to1.asc`)
Selects input `A` when `S = 0` and input `B` when `S = 1`. The architecture consists of four sub-blocks: an `S`-inverter (2T), a 4T PMOS pull-up network, a 4T NMOS pull-down network, and a 2T output inverter buffer that restores full `1.80 V / 0 V` swing under load.

<p align="center">
  <img src="figures/schematic_mux2to1.png" alt="12T Static CMOS 2:1 MUX Schematic" width="48%"/>
  <img src="figures/waveform_mux2to1.png" alt="12T Static CMOS 2:1 MUX LTspice Waveform" width="48%"/>
</p>

### 2.3 Circuit 3 — 18-Transistor Hybrid Full Adder (`circuits/full_adder.asc`)
Reduces transistor count by **35%** compared to a conventional 28T static CMOS Full Adder. It is organized into four modules: Module 1 generates `~B`; Module 2 produces `XOR`/`XNOR` using pass transistors combined with a cross-coupled 2-PMOS **Level Restorer** that pulls degraded logic-1 (`VDD - Vth`) cleanly back to `1.80 V`; Module 3 computes `SUM`; and Module 4 computes `COUT` (`A = B -> COUT = A`, `A != B -> COUT = Cin`).

<p align="center">
  <img src="figures/schematic_full_adder.png" alt="18T Hybrid Full Adder Schematic" width="48%"/>
  <img src="figures/waveform_full_adder.png" alt="18T Hybrid Full Adder LTspice Waveform" width="48%"/>
</p>

---

## 3. Automated Optimization Methodology

The workflow is divided into four automated stages implemented in Python:

1. **Automated SPICE Simulation (`src/spice_automation.py`):** Injects `(Wn, Wp, L, f_clk, C_load)` into netlists, invokes LTspice 24 in batch mode, and parses `.log` measurements for average power, propagation delay (`tpd`), `V_OH`, and `V_OL`.
2. **Latin Hypercube Sampling (`src/dataset_generator.py`):** Unlike pure random sampling—which creates clusters and sparse regions—LHS stratifies all five design variables evenly across the 5D design space.
3. **Zero-Leakage Surrogate Training (`src/train_models.py`):** Trains six independent **200-tree Random Forest** regressors (Power and Delay for each of the 3 cells) using a strict **80% Train / 20% Unseen Test** split, **5-Fold Cross-Validation**, and **Out-of-Bag (OOB)** evaluation. Random Forest was selected over Deep Neural Networks because tabular datasets of ~300–350 samples are prone to neural overfitting, whereas Random Forest offers high stability, built-in OOB validation, and direct physical interpretability via Feature Importance.
4. **Constrained Search & Physical Re-Verification (`src/optimizer.py`, `src/verify_spice.py`):** Evaluates **95,940** `(Wn, Wp, L)` grid combinations per circuit in `< 1 second`, filters out all candidates violating `ΔDelay <= +5%`, and re-simulates the top 20 candidates directly in LTspice.

### Dataset Integrity Summary (`data/spice_training_dataset.csv`)

| Circuit | Total LHS Runs | Training Set (80%) | Unseen Test Set (20%) | Missing / Duplicate Rows | Rail-to-Rail Pass Rate |
| :--- | :---: | :---: | :---: | :---: | :---: |
| 2T CMOS Inverter | 351 | 280 | 71 | 0 / 0 | 100% |
| 12T Static 2:1 MUX | 301 | 240 | 61 | 0 / 0 | 100% |
| 18T Hybrid Full Adder | 301 | 240 | 61 | 0 / 0 | 100% |
| **Total** | **953** | **760** | **193** | **0 / 0** | **100%** |

---

## 4. Machine Learning Validation

All validation metrics below (`data/training_metrics.json`) are measured strictly on the **held-out 20% unseen test set**, alongside 5-Fold Cross-Validation and OOB `R²`:

| Circuit | Target | Unseen Test `R²` | 5-Fold CV `R²` | OOB `R²` | Test RMSE | Test MAE |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| Inverter (2T) | Power (`uW`) | `0.9708` | `0.9596` | `0.9747` | `0.584 uW` | `0.382 uW` |
| Inverter (2T) | Delay (`ps`) | `0.9674` | `0.8757` | `0.9117` | `27.27 ps` | `16.07 ps` |
| 2:1 MUX (12T) | Power (`uW`) | `0.9288` | `0.9213` | `0.9367` | `0.830 uW` | `0.563 uW` |
| 2:1 MUX (12T) | Delay (`ps`) | `0.8178` | `0.8622` | `0.8428` | `82.69 ps` | `47.83 ps` |
| Full Adder (18T) | Power (`uW`) | `0.9424` | `0.8985` | `0.9241` | `0.627 uW` | `0.450 uW` |
| **Full Adder (18T)** | **Delay (`ps`)** | **`0.9935`** | **`0.9240`** | **`0.9910`** | **`18.70 ps`** | **`14.73 ps`** |

<p align="center">
  <img src="figures/fig6_ml_pred_vs_actual.png" alt="Unseen 20 Percent Test Predictions vs Actual LTspice Values" width="92%"/>
</p>

### Ensemble Stability (OOB) and Physical Feature Importance
Out-of-Bag error stabilizes cleanly before 100 trees, confirming that 200 trees is well-converged without overfitting. Feature Importance confirms that the models capture underlying semiconductor physics: switching frequency (`f_clk`) and load (`C_load`) dominate power dissipation, whereas transistor sizing (`Wn`, `Wp`, `L`) and load govern propagation delay.

<p align="center">
  <img src="figures/fig3_oob_convergence.png" alt="Out-of-Bag Error Convergence" width="48%"/>
  <img src="figures/fig5_feature_importance.png" alt="Random Forest Feature Importance" width="48%"/>
</p>

---

## 5. Verified Physical LTspice Results

Final optimized sizing points were re-simulated directly in LTspice at `VDD = 1.80 V`, `50 MHz`, and `20 fF` (`data/ltspice_final_benchmark.csv`). Every reported figure below is a physically measured SPICE result, not an ML estimate.

| Circuit | Nominal `Wn/Wp` (`um`) | Optimal `Wn*/Wp*` (`um`) | Nominal Power -> Opt (`uW`) | Nominal Delay -> Opt (`ps`) | Power Saved | Delay Diff (`<= +5%`) | PDP Gain | `V_OH` / `V_OL` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Inverter (2T) | `0.36 / 0.72` | `0.34 / 0.72` | `4.08 -> 4.07` | `172.4 -> 175.6` | `+0.31%` | `+1.86%` | `-1.55%` | `1.823 V / -0.019 V` |
| 2:1 MUX (12T) | `0.36 / 0.72` | `0.34 / 0.68` | `3.80 -> 3.71` | `250.8 -> 259.1` | `+2.33%` | `+3.31%` | `-0.91%` | `1.820 V / -0.008 V` |
| **Full Adder (18T)** | `0.36 / 0.72` | **`0.24 / 0.40`** | **`2.96 -> 2.56`** | **`696.6 -> 719.6`** | **`+13.38%`** | **`+3.30%`** | **`+10.52%`** | `1.804 V / -0.007 V` |

<p align="center">
  <img src="figures/fig1_power_comparison.png" alt="Nominal vs Optimized Power Consumption" width="48%"/>
  <img src="figures/fig2_delay_penalty.png" alt="Delay Overhead Within 5 Percent Limit" width="48%"/>
</p>

<p align="center">
  <img src="figures/fig4_pdp_tradeoff.png" alt="Power-Delay Product Trade-off" width="76%"/>
</p>

---

## 6. Critical Comparison with Reference Literature

The reference paper (Murali et al., 2026) reported `23%–28%` power savings across all three cells. Our physical LTspice replication highlights a critical circuit-level insight:

- **2T CMOS Inverter (`+0.31%` verified vs. `28%` claimed):** With only two transistors driving a fixed `20 fF` external load capacitor, external load charging dominates total power (`C_load >> C_internal`). Shrinking two transistors cannot change the fixed `20 fF` external capacitance without violating the `+5%` speed constraint.
- **12T Static 2:1 MUX (`+2.33%` verified vs. `24%` claimed):** Internal node capacitances increase relative to the 2T Inverter, enabling moderate verified power savings while keeping delay increase at `+3.31%`.
- **18T Hybrid Full Adder (`+13.38%` verified vs. `23%` claimed):** With 18 transistors and multiple internal intermediate nodes (`~B`, `XOR`, `XNOR`, level-restorer nodes), internal gate and diffusion capacitances account for a large share of switching energy. Optimal sizing (`Wn* = 0.24 um`, `Wp* = 0.40 um`, `L* = 0.18 um`) delivers a verified **`+13.38%` power saving** and **`+10.52%` total PDP energy reduction**.

<p align="center">
  <img src="figures/chart_paper_vs_ours.png" alt="Reference Paper Claims vs Verified Physical LTspice Results" width="80%"/>
</p>

---

## 7. Repository Structure and Module Reference

```text
eee429-cmos-vlsi-low-power-ml/
├── docs/
│   ├── EEE429_Final_Project_Report_EN.pdf    # 9-page final report with official ATU cover page
│   ├── EEE429_Proje_Final_Sunumu.pdf         # 9-slide presentation (PDF)
│   ├── EEE429_Proje_Final_Sunumu.pptx        # 9-slide presentation (PowerPoint)
│   └── EEE429_Proje_Posteri_70x100.pdf       # Official ATU 70x100 cm project poster (2026-2027)
├── circuits/
│   ├── inverter.asc / inverter.sp            # 2T CMOS Inverter schematic & netlist
│   ├── mux2to1.asc / mux2to1.sp              # 12T Static CMOS 2:1 MUX schematic & netlist
│   ├── full_adder.asc / test_adder.sp        # 18T Hybrid Full Adder schematic & netlist
│   └── generic180.mod / tsmc180.mod          # 180 nm BSIM3v3 MOSFET model libraries
├── src/
│   ├── spice_automation.py                   # Batch LTspice 24 runner & .log parser
│   ├── dataset_generator.py                  # Latin Hypercube Sampling (953 simulations)
│   ├── train_models.py                       # Random Forest training, 5-Fold CV & OOB evaluation
│   ├── optimizer.py                          # Constrained 95,940-design surrogate search
│   ├── verify_spice.py                       # Final physical LTspice re-verification
│   ├── model_incele.py                       # Interactive CLI model inspector & live predictor
│   └── MODEL_INCELE.bat                      # Windows launcher for model_incele.py
├── data/
│   ├── spice_training_dataset.csv            # 953 verified LTspice LHS simulations
│   ├── ltspice_final_benchmark.csv           # Nominal vs. optimal verified SPICE metrics
│   ├── training_metrics.json                 # Unseen Test R2, CV, OOB, RMSE & MAE
│   └── top_candidates.json                   # Top 20 ML candidates per circuit
├── models/
│   └── rf_{power,delay}_{circuit}.pkl        # 6 trained 200-tree Random Forest models
├── figures/                                  # 13 publication-grade 300 DPI schematics & plots
├── requirements.txt                          # Python dependencies
├── .gitignore
└── README.md
```

---

## 8. Reproducibility and Quick Start

### Prerequisites
- Python 3.10+ (`numpy`, `pandas`, `scipy`, `scikit-learn`, `matplotlib`, `joblib`)
- LTspice 24 (required only if re-running physical SPICE simulations)

### Installation
```bash
git clone https://github.com/bcbengul/eee429-cmos-vlsi-low-power-ml.git
cd eee429-cmos-vlsi-low-power-ml
pip install -r requirements.txt
```

### Interactive Model Inspection and Live Prediction
Load all six trained `.pkl` Random Forest models, inspect OOB accuracy and feature importances, and predict power, delay, and PDP for custom `(Wn, Wp, L, f_clk, C_load)` values:
```bash
python src/model_incele.py
```
On Windows, `src/MODEL_INCELE.bat` can be launched directly.

### Simulating Schematics in LTspice 24
Open `circuits/inverter.asc`, `circuits/mux2to1.asc`, or `circuits/full_adder.asc` in LTspice 24 and run transient analysis. The required 180 nm BSIM3v3 `.mod` libraries are co-located in `circuits/` using portable relative paths.

---

## 9. Applications and Future Work

**Practical Applications**
- **Standard-Cell Library Characterization:** Accelerating low-power sizing across large ASIC standard-cell libraries (inverters, multiplexers, adders, arithmetic units).
- **Battery-Powered Embedded & IoT Systems:** Extending battery life in wearables, biomedical sensors, and edge microcontrollers where dynamic switching energy is critical.

**Future Extensions**
- Scaling the workflow to sub-65 nm CMOS and FinFET PDKs with explicit static leakage (`I_off`) modeling.
- Incorporating Process-Voltage-Temperature (PVT) corner verification (`FF`, `TT`, `SS`).
- Replacing single-objective constrained grid search with multi-objective Pareto optimization (e.g., NSGA-II) for simultaneous power, delay, and silicon area trade-offs.

---

## 10. References and Citation

1. A. Murali et al., "Machine Learning-Based Low-Power Optimization of 180 nm CMOS VLSI Circuits," *International Journal of Advanced Research in Science, Communication and Technology (IJARSCT)*, Vol. 6, Issue 9, 2026.
2. J. M. Rabaey, A. Chandrakasan, and B. Nikolic, *Digital Integrated Circuits: A Design Perspective*, 2nd ed., Prentice Hall, 2003.
3. L. Breiman, "Random Forests," *Machine Learning*, Vol. 45, No. 1, pp. 5–32, 2001.
4. M. D. McKay, R. J. Beckman, and W. J. Conover, "A Comparison of Three Methods for Selecting Values of Input Variables in the Analysis of Output from a Computer Code," *Technometrics*, Vol. 21, No. 2, pp. 239–245, 1979.
5. Analog Devices, *LTspice 24 Circuit Simulator — BSIM3v3.1 Level 49 MOSFET Models*, 2024.

### BibTeX
```bibtex
@misc{bengul2026cmosml,
  author       = {Bengi Can Beng{\"u}l},
  title        = {AI-Based Low-Power Optimization for 180 nm CMOS VLSI Circuits},
  howpublished = {EEE 429 Analog Integrated Circuits Project, Adana Alparslan T{\"u}rke{\c{s}} Science and Technology University},
  note         = {Supervised by Assist. Prof. Dr. Amira Tandirovi{\'c} G{\"u}rsel},
  year         = {2026},
  url          = {https://github.com/bcbengul/eee429-cmos-vlsi-low-power-ml}
}
```
