# -*- coding: utf-8 -*-
"""
EEE 429 (Analog Integrated Circuits) — Trained Random Forest (.pkl) Model Inspector
Run: python src/model_incele.py  (or double-click src/MODEL_INCELE.bat on Windows)
"""
from pathlib import Path
import joblib

HERE = Path(__file__).resolve().parent
MODELS_DIR = (HERE.parent / "models") if (HERE.parent / "models").exists() else (HERE / "models_pkl")
FEATURES = ["Wn_um", "Wp_um", "L_um", "f_clk_MHz", "C_load_fF"]

print("=" * 72)
print("  EEE 429: Analog Integrated Circuits — Random Forest Model Inspector")
print("  Adana ATU | Bengi Can Bengul (220103034)")
print("=" * 72)

models = {}
for ckt in ["inverter", "mux2to1", "full_adder"]:
    rf_p = joblib.load(MODELS_DIR / f"rf_power_{ckt}.pkl")
    rf_d = joblib.load(MODELS_DIR / f"rf_delay_{ckt}.pkl")
    models[ckt] = (rf_p, rf_d)

    p_ref = rf_p.predict([[0.36, 0.72, 0.18, 50.0, 20.0]])[0]
    d_ref = rf_d.predict([[0.36, 0.72, 0.18, 50.0, 20.0]])[0]

    print(f"\n[{ckt.upper()}]")
    print(f"  Power Model : {rf_p.n_estimators} trees | OOB R2 = {rf_p.oob_score_:.4f} | Nominal = {p_ref:.4f} uW")
    print(f"  Delay Model : {rf_d.n_estimators} trees | OOB R2 = {rf_d.oob_score_:.4f} | Nominal = {d_ref:.2f} ps")
    imp_p = ", ".join(f"{f}={v*100:.1f}%" for f, v in zip(FEATURES, rf_p.feature_importances_))
    imp_d = ", ".join(f"{f}={v*100:.1f}%" for f, v in zip(FEATURES, rf_d.feature_importances_))
    print(f"  Power Feat. : {imp_p}")
    print(f"  Delay Feat. : {imp_d}")

print("\n" + "=" * 72)
print("LIVE PREDICTION MODE (Press Enter to exit)")
print("=" * 72)
while True:
    try:
        raw = input("\nSelect circuit (inverter / mux2to1 / full_adder) [empty=exit]: ").strip().lower()
        if not raw:
            break
        if raw not in models:
            print("Invalid circuit name! Please enter inverter, mux2to1, or full_adder.")
            continue
        wn = float(input("  Wn (um, e.g. 0.24): ").strip())
        wp = float(input("  Wp (um, e.g. 0.40): ").strip())
        L  = float(input("  L  (um, e.g. 0.18): ").strip())
        f  = float(input("  f_clk (MHz, e.g. 50): ").strip())
        cl = float(input("  C_load (fF, e.g. 20): ").strip())
        rf_p, rf_d = models[raw]
        p_hat = rf_p.predict([[wn, wp, L, f, cl]])[0]
        d_hat = rf_d.predict([[wn, wp, L, f, cl]])[0]
        pdp = (p_hat * d_hat) / 1000.0
        print(f"  -> Predicted Power: {p_hat:.4f} uW | Delay: {d_hat:.2f} ps | PDP: {pdp:.4f} fJ")
    except Exception as e:
        print(f"  Input error: {e}")
