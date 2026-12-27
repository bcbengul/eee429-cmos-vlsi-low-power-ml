"""
Machine Learning Training & Validation Pipeline (No Data Leakage)
Implements 6 Random Forest Regressors (Power & Delay for Inverter, 2:1 MUX, 18T Full Adder) with:
- Honest 80/20 Train/Test split evaluation (Test R², Test RMSE, Test MAE)
- 5-Fold Cross-Validation R²
- Out-of-Bag (OOB) convergence analysis (10 to 200 trees)
- Feature importance extraction (Power vs Delay)
- Final production models refitted on 100% of verified LTspice data for dense grid optimization
"""

import json
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
import matplotlib.pyplot as plt

from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DATA_FILE = BASE_DIR / "spice_training_dataset.csv"
RESULTS_DIR = BASE_DIR
PLOTS_DIR = PROJECT_ROOT / "04_Semalar_ve_Grafikler"
CHECKPOINTS_DIR = BASE_DIR / "models_pkl"

FEATURES = ['Wn_um', 'Wp_um', 'L_um', 'f_clk_MHz', 'C_load_fF']
FEATURE_LABELS = ['Wn (NMOS)', 'Wp (PMOS)', 'L (Channel)', 'f_clk (Freq)', 'C_load (Load)']


def train_and_evaluate():
    CHECKPOINTS_DIR.mkdir(exist_ok=True, parents=True)
    PLOTS_DIR.mkdir(exist_ok=True, parents=True)
    df = pd.read_csv(DATA_FILE)
    print(f"Loaded dataset: {len(df)} total real LTspice simulation samples.")

    circuits = ['inverter', 'mux2to1', 'full_adder']
    metrics_summary = {}
    oob_curves = {}
    test_predictions = {}
    feat_importances = {}

    tree_counts = [10, 20, 30, 50, 75, 100, 150, 200]

    for ckt in circuits:
        sub_df = df[df['circuit'] == ckt].copy()
        X = sub_df[FEATURES].values
        y_power = sub_df['Power_uW'].values
        y_delay = sub_df['Delay_ps'].values

        X_tr, X_te, yp_tr, yp_te, yd_tr, yd_te = train_test_split(
            X, y_power, y_delay, test_size=0.20, random_state=42
        )

        print(f"\n=======================================================")
        print(f" TRAINING MODELS FOR: {ckt.upper()} (Total={len(sub_df)} | Train={len(X_tr)} | Test={len(X_te)})")
        print(f"=======================================================")

        # 1. Sweep Trees vs OOB Error on training set
        oob_p_errors = []
        oob_d_errors = []
        for n_trees in tree_counts:
            rf_p_tmp = RandomForestRegressor(n_estimators=n_trees, oob_score=True, random_state=42, n_jobs=-1)
            rf_p_tmp.fit(X_tr, yp_tr)
            oob_p_errors.append(1.0 - rf_p_tmp.oob_score_)

            rf_d_tmp = RandomForestRegressor(n_estimators=n_trees, oob_score=True, random_state=42, n_jobs=-1)
            rf_d_tmp.fit(X_tr, yd_tr)
            oob_d_errors.append(1.0 - rf_d_tmp.oob_score_)

        oob_curves[ckt] = {
            'trees': tree_counts,
            'oob_error_power': oob_p_errors,
            'oob_error_delay': oob_d_errors
        }

        # 2. Honest Hold-Out Evaluation (Train on 80%, Evaluate on unseen 20%)
        rf_p_eval = RandomForestRegressor(n_estimators=200, oob_score=True, random_state=42, n_jobs=-1)
        rf_d_eval = RandomForestRegressor(n_estimators=200, oob_score=True, random_state=42, n_jobs=-1)
        rf_p_eval.fit(X_tr, yp_tr)
        rf_d_eval.fit(X_tr, yd_tr)

        pred_p_te = rf_p_eval.predict(X_te)
        pred_d_te = rf_d_eval.predict(X_te)

        r2_p_test = r2_score(yp_te, pred_p_te)
        rmse_p_test = float(np.sqrt(mean_squared_error(yp_te, pred_p_te)))
        mae_p_test = float(mean_absolute_error(yp_te, pred_p_te))
        cv5_p = float(np.mean(cross_val_score(
            RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1), X, y_power, cv=5, scoring='r2'
        )))

        r2_d_test = r2_score(yd_te, pred_d_te)
        rmse_d_test = float(np.sqrt(mean_squared_error(yd_te, pred_d_te)))
        mae_d_test = float(mean_absolute_error(yd_te, pred_d_te))
        cv5_d = float(np.mean(cross_val_score(
            RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1), X, y_delay, cv=5, scoring='r2'
        )))

        print(f"  Power Model -> Test R2: {r2_p_test:.4f} | 5-Fold CV R2: {cv5_p:.4f} | OOB R2: {rf_p_eval.oob_score_:.4f} | Test RMSE: {rmse_p_test:.3f} uW | Test MAE: {mae_p_test:.3f} uW")
        print(f"  Delay Model -> Test R2: {r2_d_test:.4f} | 5-Fold CV R2: {cv5_d:.4f} | OOB R2: {rf_d_eval.oob_score_:.4f} | Test RMSE: {rmse_d_test:.2f} ps | Test MAE: {mae_d_test:.2f} ps")

        test_predictions[ckt] = {
            'yp_true': yp_te, 'yp_pred': pred_p_te, 'r2_p': r2_p_test, 'rmse_p': rmse_p_test,
            'yd_true': yd_te, 'yd_pred': pred_d_te, 'r2_d': r2_d_test, 'rmse_d': rmse_d_test,
        }

        # 3. Refit Final Production Models on 100% of verified data
        rf_p_final = RandomForestRegressor(n_estimators=200, oob_score=True, random_state=42, n_jobs=-1)
        rf_d_final = RandomForestRegressor(n_estimators=200, oob_score=True, random_state=42, n_jobs=-1)
        rf_p_final.fit(X, y_power)
        rf_d_final.fit(X, y_delay)

        joblib.dump(rf_p_final, CHECKPOINTS_DIR / f"rf_power_{ckt}.pkl")
        joblib.dump(rf_d_final, CHECKPOINTS_DIR / f"rf_delay_{ckt}.pkl")

        feat_importances[ckt] = {
            'power': rf_p_final.feature_importances_.tolist(),
            'delay': rf_d_final.feature_importances_.tolist()
        }

        metrics_summary[ckt] = {
            'n_total': int(len(sub_df)),
            'n_train': int(len(X_tr)),
            'n_test': int(len(X_te)),
            'power': {
                'test_r2': float(r2_p_test),
                'cv5_r2': float(cv5_p),
                'oob_r2': float(rf_p_final.oob_score_),
                'test_rmse_uW': float(rmse_p_test),
                'test_mae_uW': float(mae_p_test)
            },
            'delay': {
                'test_r2': float(r2_d_test),
                'cv5_r2': float(cv5_d),
                'oob_r2': float(rf_d_final.oob_score_),
                'test_rmse_ps': float(rmse_d_test),
                'test_mae_ps': float(mae_d_test)
            }
        }

    with open(RESULTS_DIR / "training_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics_summary, f, indent=2)
    print(f"\nSaved honest ML metrics to {RESULTS_DIR / 'training_metrics.json'}")

    # =========================================================================
    # Plot 1: Figure 3 - OOB Convergence (Trees vs OOB Error)
    # =========================================================================
    plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.8), dpi=300)
    colors = {'inverter': '#2980B9', 'mux2to1': '#E67E22', 'full_adder': '#27AE60'}
    ckt_labels = {'inverter': 'CMOS Inverter', 'mux2to1': 'Static 2:1 MUX', 'full_adder': '18T Full Adder'}

    for ckt in circuits:
        ax1.plot(tree_counts, oob_curves[ckt]['oob_error_power'], 'o-', label=ckt_labels[ckt], color=colors[ckt], linewidth=2)
        ax2.plot(tree_counts, oob_curves[ckt]['oob_error_delay'], 's-', label=ckt_labels[ckt], color=colors[ckt], linewidth=2)

    ax1.set_xlabel('Number of Trees (Estimators)')
    ax1.set_ylabel('Out-of-Bag (OOB) Error (1 - R²)')
    ax1.set_title('Power Model: Trees vs. OOB Error', fontweight='bold')
    ax1.grid(True, linestyle='--', alpha=0.7)
    ax1.legend(frameon=True)

    ax2.set_xlabel('Number of Trees (Estimators)')
    ax2.set_ylabel('Out-of-Bag (OOB) Error (1 - R²)')
    ax2.set_title('Delay Model: Trees vs. OOB Error', fontweight='bold')
    ax2.grid(True, linestyle='--', alpha=0.7)
    ax2.legend(frameon=True)

    plt.suptitle('Random Forest Convergence Analysis (LHS + 200 Trees)', fontsize=13, fontweight='bold')
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "fig3_oob_convergence.png")
    plt.close()

    # =========================================================================
    # Plot 2: Figure 5 - Feature Importance (Power vs Delay)
    # =========================================================================
    avg_p_imp = np.mean([feat_importances[c]['power'] for c in circuits], axis=0) * 100
    avg_d_imp = np.mean([feat_importances[c]['delay'] for c in circuits], axis=0) * 100

    fig, ax = plt.subplots(figsize=(9, 5), dpi=300)
    x = np.arange(len(FEATURES))
    w = 0.35
    b1 = ax.bar(x - w/2, avg_p_imp, w, label='Power Model Importance (%)', color='#2980B9', edgecolor='black')
    b2 = ax.bar(x + w/2, avg_d_imp, w, label='Delay Model Importance (%)', color='#E67E22', edgecolor='black')
    for bar in b1:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1, f"{bar.get_height():.1f}%", ha='center', fontsize=9, fontweight='bold', color='#1B4F72')
    for bar in b2:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1, f"{bar.get_height():.1f}%", ha='center', fontsize=9, fontweight='bold', color='#935116')
    ax.set_xticks(x)
    ax.set_xticklabels(FEATURE_LABELS, fontweight='bold')
    ax.set_ylabel('Feature Importance (%)')
    ax.set_title('Random Forest Feature Importance: Power vs. Delay Drivers', fontweight='bold')
    ax.set_ylim(0, max(max(avg_p_imp), max(avg_d_imp)) + 12)
    ax.legend(frameon=True)
    ax.grid(axis='y', linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "fig5_feature_importance.png")
    plt.close()

    # =========================================================================
    # Plot 3: Figure 6 - Predicted vs Actual on Unseen 20% Test Set
    # =========================================================================
    fig, axes = plt.subplots(2, 3, figsize=(13.5, 7.5), dpi=300)
    for col, ckt in enumerate(circuits):
        tp = test_predictions[ckt]
        # Row 0: Power
        ax_p = axes[0, col]
        ax_p.scatter(tp['yp_true'], tp['yp_pred'], c=colors[ckt], alpha=0.75, edgecolor='black', s=35)
        lims = [min(tp['yp_true'].min(), tp['yp_pred'].min()), max(tp['yp_true'].max(), tp['yp_pred'].max())]
        ax_p.plot(lims, lims, 'r--', lw=1.5, label='Ideal y=x')
        ax_p.set_title(f"{ckt_labels[ckt]} — Power\nTest R²={tp['r2_p']:.4f} | RMSE={tp['rmse_p']:.2f} µW", fontsize=10, fontweight='bold')
        ax_p.set_xlabel("Actual LTspice Power (µW)", fontsize=9)
        if col == 0:
            ax_p.set_ylabel("Predicted Power (µW)", fontsize=9)
        ax_p.grid(True, linestyle='--', alpha=0.6)

        # Row 1: Delay
        ax_d = axes[1, col]
        ax_d.scatter(tp['yd_true'], tp['yd_pred'], c=colors[ckt], alpha=0.75, edgecolor='black', s=35)
        lims_d = [min(tp['yd_true'].min(), tp['yd_pred'].min()), max(tp['yd_true'].max(), tp['yd_pred'].max())]
        ax_d.plot(lims_d, lims_d, 'r--', lw=1.5, label='Ideal y=x')
        ax_d.set_title(f"{ckt_labels[ckt]} — Delay\nTest R²={tp['r2_d']:.4f} | RMSE={tp['rmse_d']:.1f} ps", fontsize=10, fontweight='bold')
        ax_d.set_xlabel("Actual LTspice Delay (ps)", fontsize=9)
        if col == 0:
            ax_d.set_ylabel("Predicted Delay (ps)", fontsize=9)
        ax_d.grid(True, linestyle='--', alpha=0.6)

    plt.suptitle('Random Forest Surrogate Validation on Unseen 20% Test Set (Real LTspice Data)', fontsize=13, fontweight='bold')
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "fig6_ml_pred_vs_actual.png")
    plt.close()
    print("Saved fig3_oob_convergence.png, fig5_feature_importance.png, and fig6_ml_pred_vs_actual.png!")


if __name__ == "__main__":
    train_and_evaluate()
