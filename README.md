<div align="center">

# ⚡ AI-Based Low-Power Optimization for 180 nm CMOS VLSI Circuits

**Automated LTspice (BSIM3v3) Simulation · Latin Hypercube Sampling (953 Runs) · Random Forest Surrogate Optimization**

[![Technology](https://img.shields.io/badge/Technology-180nm%20CMOS%20BSIM3v3-1B365D?style=for-the-badge)](circuits/)
[![Simulator](https://img.shields.io/badge/Simulator-LTspice%2024-B91C1C?style=for-the-badge)](circuits/)
[![ML Model](https://img.shields.io/badge/ML-Random%20Forest%20(200%20Trees)-0F766E?style=for-the-badge)](src/)
[![Test R2](https://img.shields.io/badge/Unseen%20Test%20R²-0.82%20–%200.99-2563EB?style=for-the-badge)](data/training_metrics.json)
[![Best Saving](https://img.shields.io/badge/18T%20Full%20Adder-+13.38%25%20Power%20%7C%20+10.52%25%20PDP-16A34A?style=for-the-badge)](data/ltspice_final_benchmark.csv)

---

**Adana Alparslan Türkeş Science and Technology University (ATÜ)**  
Faculty of Engineering · Department of Electrical and Electronics Engineering  
**Course:** `EEE 429 — Analog Integrated Circuits` (2026–2027)  
**Author:** Bengi Can Bengül (`220103034`)  
**Supervisor:** Assist. Prof. Dr. Amira Tandirović Gürsel

[📄 Final Report (PDF)](docs/EEE429_Final_Project_Report_EN.pdf) ·
[📊 Presentation (PDF)](docs/EEE429_Proje_Final_Sunumu.pdf) ·
[🖼️ 70×100 cm Poster (PDF)](docs/EEE429_Proje_Posteri_70x100.pdf) ·
[⚡ LTspice Circuits](circuits/) ·
[🐍 Python ML Code](src/)

</div>

---

## 🎯 Project Overview

Reducing power consumption without slowing down digital circuits is a major challenge in modern VLSI chip design. Testing tens of thousands of transistor sizes (`Wn`, `Wp`, `L`) manually in SPICE takes hours or days.

In this **EEE 429 — Analog Integrated Circuits** project at **Adana Alparslan Türkeş Science and Technology University (ATÜ)**, we built a fast, automated, and honest optimization workflow that combines real **180 nm CMOS LTspice (BSIM3v3)** simulations with **Random Forest** machine learning for three core CMOS cells (`VDD = 1.8 V`, `50 MHz`, `C_load = 20 fF`):

1. **2-Transistor CMOS Inverter** (`circuits/inverter.asc`)
2. **12-Transistor Static CMOS 2:1 Multiplexer** (`circuits/mux2to1.asc`)
3. **18-Transistor Hybrid Full Adder** (`circuits/full_adder.asc`) — *35% fewer transistors than a classic 28T Full Adder, using a 2-PMOS Level Restorer and 4-pin `pmos4`/`nmos4` bulk ties.*

### Key Highlights
- **953 Clean LTspice Simulations:** Collected evenly across 5 parameters (`Wn`, `Wp`, `L`, `f_clk`, `C_load`) using **Latin Hypercube Sampling (LHS)** — `0` missing rows, `0` duplicates, `100%` rail-to-rail (`1.80 V / 0 V`).
- **Zero-Leakage Machine Learning:** Six **200-tree Random Forest** models trained with a strict **80% Train / 20% Unseen Test** split, **5-Fold Cross-Validation**, and **Out-of-Bag (OOB)** stability verification (`Unseen Test R² = 0.82 – 0.99`).
- **Fast Constrained Optimization:** Scans **95,940** size combinations per circuit in `< 1 second` under a strict speed limit (`ΔDelay ≤ +5%`), then re-verifies every top candidate directly inside **real LTspice**.
- **Verified Energy Gain:** All three circuits saved power within the delay limit, led by the **18T Hybrid Full Adder** with **`+13.38%` power saving** and **`+10.52%` Power-Delay Product (PDP)** energy improvement.

---

## 📊 Verified LTspice Results (`50 MHz`, `20 fF`, `VDD = 1.8 V`)

| Circuit | Unseen Test R² (Power / Delay) | Nominal `Wn / Wp` (µm) | Optimal `Wn* / Wp*` (µm) | Power Saved | Delay Overhead (`≤ +5%`) | PDP Energy Gain | Rail-to-Rail (`V_OH / V_OL`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **CMOS Inverter (2T)** | `0.9708` / `0.9674` | `0.36 / 0.72` | `0.34 / 0.72` | **+0.31%** | `+1.86%` ✅ | `-1.55%` | `1.82 V / ~0 V` |
| **Static 2:1 MUX (12T)** | `0.9288` / `0.8178` | `0.36 / 0.72` | `0.34 / 0.68` | **+2.33%** | `+3.31%` ✅ | `-0.91%` | `1.82 V / ~0 V` |
| **Hybrid Full Adder (18T)** | `0.9424` / **`0.9935`** | `0.36 / 0.72` | **`0.24 / 0.40`** | **+13.38%** 🏆 | `+3.30%` ✅ | **+10.52%** 🏆 | `1.80 V / ~0 V` |

---

## 🔬 Visual Results

### 1. Unseen 20% Test Set Validation (Zero Data Leakage)
<p align="center">
  <img src="figures/fig6_ml_pred_vs_actual.png" alt="Random Forest Unseen 20% Test Validation" width="90%"/>
</p>

### 2. Honest Comparison vs. Reference Paper (Murali et al., 2026)
> **Why `+0.31%` on Inverter vs. `+13.38%` on Full Adder?**  
> The reference paper claimed `23%–28%` power saving for all circuits. In our physical LTspice verification, the fixed `20 fF` external load dominates the tiny 2T Inverter, so shrinking 2 transistors saves only `+0.31%`. In the 18T Full Adder, internal transistor capacitances dominate total power, enabling a genuine **`+13.38%` power saving** and **`+10.52%` PDP gain**.

<p align="center">
  <img src="figures/chart_paper_vs_ours.png" alt="Paper Claims vs. Verified LTspice Results" width="82%"/>
</p>

### 3. OOB Convergence & Physical Feature Importance
<p align="center">
  <img src="figures/fig3_oob_convergence.png" alt="OOB Convergence" width="48%"/>
  <img src="figures/fig5_feature_importance.png" alt="Feature Importance" width="48%"/>
</p>

### 4. 18T Hybrid Full Adder Schematic & LTspice Transient Waveform
<p align="center">
  <img src="figures/schematic_full_adder.png" alt="18T Hybrid Full Adder Schematic" width="48%"/>
  <img src="figures/waveform_full_adder.png" alt="18T Hybrid Full Adder Waveform" width="48%"/>
</p>

---

## 📁 Repository Structure

```text
eee429-cmos-vlsi-low-power-ml/
├── docs/                                   # Official Project Deliverables (EEE 429)
│   ├── EEE429_Final_Project_Report_EN.pdf  # 9-Page Final Report with Official ATÜ Cover Page
│   ├── EEE429_Proje_Final_Sunumu.pdf       # 9-Slide A2–B1 English Presentation (PDF)
│   ├── EEE429_Proje_Final_Sunumu.pptx      # 9-Slide Presentation (PowerPoint)
│   └── EEE429_Proje_Posteri_70x100.pdf     # Official ATÜ 70×100 cm Project Poster
├── circuits/                               # 180 nm CMOS LTspice Schematics, Netlists & BSIM3v3 Models
│   ├── inverter.asc / inverter.sp
│   ├── mux2to1.asc / mux2to1.sp
│   ├── full_adder.asc / test_adder.sp
│   └── generic180.mod / tsmc180.mod
├── src/                                    # Modular Python Automation & ML Pipeline
│   ├── spice_automation.py                 # Automated LTspice 24 runner & .log parser
│   ├── dataset_generator.py                # Latin Hypercube Sampling (953 clean runs)
│   ├── train_models.py                     # 6 × 200-tree Random Forest training & validation
│   ├── optimizer.py                        # 95,940-candidate constrained search (ΔDelay ≤ +5%)
│   ├── verify_spice.py                     # Final physical LTspice re-verification
│   ├── model_incele.py                     # Interactive CLI model inspector & live predictor
│   └── MODEL_INCELE.bat                    # One-click Windows launcher
├── data/                                   # Clean Simulation Dataset & Verified Benchmarks
│   ├── spice_training_dataset.csv          # 953 verified LTspice LHS simulations
│   ├── ltspice_final_benchmark.csv         # Nominal vs. Optimized LTspice proof
│   ├── training_metrics.json               # Test R², 5-Fold CV, OOB, RMSE & MAE
│   └── top_candidates.json                 # Top 20 ML candidates per circuit
├── models/                                 # 6 Trained 200-Tree Random Forest Models (.pkl)
├── figures/                                # 13 Publication-Quality 300 DPI Schematics & Charts
├── requirements.txt                        # Python dependencies
└── README.md
```

---

## 🚀 Quick Start

### 1. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 2. Inspect Trained Models & Run Live Predictions
```bash
python src/model_incele.py
```
*(On Windows, you can also double-click `src/MODEL_INCELE.bat`.)*

### 3. Open Circuits in LTspice 24
Open `circuits/inverter.asc`, `circuits/mux2to1.asc`, or `circuits/full_adder.asc` directly in **LTspice 24** and click **Run** (all 180 nm `.mod` files are included in the same folder).

---

## 📚 References

1. **A. Murali et al.**, *"Machine Learning-Based Low-Power Optimization of 180 nm CMOS VLSI Circuits,"* IJARSCT, Vol. 6, Issue 9, 2026.
2. **J. M. Rabaey, A. Chandrakasan, and B. Nikolic**, *Digital Integrated Circuits: A Design Perspective*, 2nd ed., Prentice Hall, 2003.
3. **L. Breiman**, *"Random Forests,"* Machine Learning, Vol. 45, No. 1, pp. 5–32, 2001.
4. **M. D. McKay, R. J. Beckman, and W. J. Conover**, *"A Comparison of Three Methods for Selecting Values of Input Variables in the Analysis of Output from a Computer Code (Latin Hypercube Sampling),"* Technometrics, Vol. 21, No. 2, pp. 239–245, 1979.
5. **Analog Devices**, *LTspice 24 Circuit Simulator — BSIM3v3.1 Level 49 MOSFET Models*, 2024.

---

<div align="center">
  <sub>Made for <b>EEE 429 — Analog Integrated Circuits</b> at <b>Adana Alparslan Türkeş Science and Technology University (ATÜ)</b> · Supervised by <b>Assist. Prof. Dr. Amira Tandirović Gürsel</b></sub>
</div>
