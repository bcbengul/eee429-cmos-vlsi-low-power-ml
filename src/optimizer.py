"""
Low Power CMOS VLSI Optimizer
Implements User Revised Specification:
1. Objective: min(P_candidate)
2. Strict Constraint 1: (Delay_candidate - Delay_conv) / Delay_conv <= 0.05 (Delay overhead <= +5%)
3. Strict Constraint 2: P_candidate <= P_conv (Power MUST be <= reference power, NO power-increasing candidates)
4. Ranking: Sorted by Power ascending (lowest power candidate first)
5. Exports top 20 candidates to 'top_candidates.json'
"""

import json
from pathlib import Path
import numpy as np
import joblib

BASE_DIR = Path(__file__).resolve().parent
CHECKPOINTS_DIR = BASE_DIR / "models_pkl"
RESULTS_DIR = BASE_DIR

# Physical LTspice reference values at VDD=1.8V, f_clk=50MHz, C_load=20fF
CONVENTIONAL_BASELINES = {
    'inverter': {
        'Wn_um': 0.36, 'Wp_um': 0.72, 'L_um': 0.18, 'f_clk_MHz': 50.0, 'C_load_fF': 20.0,
        'power_uW': 4.0799, 'delay_ps': 172.43, 'pdp_fJ': 0.7035
    },
    'mux2to1': {
        'Wn_um': 0.36, 'Wp_um': 0.72, 'L_um': 0.18, 'f_clk_MHz': 50.0, 'C_load_fF': 20.0,
        'power_uW': 3.7966, 'delay_ps': 250.82, 'pdp_fJ': 0.9523
    },
    'full_adder': {
        'Wn_um': 0.36, 'Wp_um': 0.72, 'L_um': 0.18, 'f_clk_MHz': 50.0, 'C_load_fF': 20.0,
        'power_uW': 2.9611, 'delay_ps': 696.56, 'pdp_fJ': 2.0625
    }
}

def run_optimization():
    circuits = ['inverter', 'mux2to1', 'full_adder']
    top_candidates = {}

    wn_vals = np.arange(0.18, 1.80 + 1e-5, 0.02)
    wp_vals = np.arange(0.18, 2.50 + 1e-5, 0.02)
    l_vals = np.arange(0.18, 0.36 + 1e-5, 0.02)

    mesh_wn, mesh_wp, mesh_l = np.meshgrid(wn_vals, wp_vals, l_vals, indexing='ij')
    cand_wn = mesh_wn.flatten()
    cand_wp = mesh_wp.flatten()
    cand_l = mesh_l.flatten()
    n_pts = len(cand_wn)

    grid_X = np.zeros((n_pts, 5))
    grid_X[:, 0] = cand_wn
    grid_X[:, 1] = cand_wp
    grid_X[:, 2] = cand_l
    grid_X[:, 3] = 50.0
    grid_X[:, 4] = 20.0

    print("=================================================================")
    print(" REVISED LOW-POWER OPTIMIZER: min(P_candidate)")
    print(" Constraint 1: (Delay - Delay_conv) / Delay_conv <= +5%")
    print(" Constraint 2: P_candidate <= P_conv (Strict Low Power Only)")
    print(f" Grid points evaluated per circuit: {n_pts:,}")
    print("=================================================================")

    for ckt in circuits:
        rf_p = joblib.load(CHECKPOINTS_DIR / f"rf_power_{ckt}.pkl")
        rf_d = joblib.load(CHECKPOINTS_DIR / f"rf_delay_{ckt}.pkl")

        base = CONVENTIONAL_BASELINES[ckt]
        p_conv = base['power_uW']
        d_conv = base['delay_ps']

        base_p_pred = rf_p.predict([[0.36, 0.72, 0.18, 50.0, 20.0]])[0]
        base_d_pred = rf_d.predict([[0.36, 0.72, 0.18, 50.0, 20.0]])[0]

        raw_p = rf_p.predict(grid_X)
        raw_d = rf_d.predict(grid_X)

        # Baseline offset alignment to physical reference
        p_cand = raw_p - (base_p_pred - p_conv)
        d_cand = raw_d - (base_d_pred - d_conv)

        delay_overhead = (d_cand - d_conv) / d_conv
        power_saving = (p_conv - p_cand) / p_conv

        # Strict Constraints:
        # Constraint 1: Delay overhead <= +5% (0.05)
        # Constraint 2: Power <= P_conv (power_saving >= 0)
        valid_mask = (delay_overhead <= 0.05) & (p_cand <= p_conv)

        # Objective: min(P_candidate)
        sorted_keys = np.where(valid_mask, p_cand, 1e9)
        sorted_indices = np.argsort(sorted_keys)

        ckt_top20 = []
        for rank, idx in enumerate(sorted_indices[:20], start=1):
            if sorted_keys[idx] >= 1e8:
                break
            ckt_top20.append({
                'rank': rank,
                'circuit': ckt,
                'Wn_um': round(float(cand_wn[idx]), 3),
                'Wp_um': round(float(cand_wp[idx]), 3),
                'L_um': round(float(cand_l[idx]), 3),
                'pred_power_uW': round(float(p_cand[idx]), 4),
                'pred_delay_ps': round(float(d_cand[idx]), 2),
                'pred_power_saving_pct': round(float(power_saving[idx] * 100), 2),
                'pred_delay_overhead_pct': round(float(delay_overhead[idx] * 100), 2)
            })

        top_candidates[ckt] = ckt_top20
        print(f"\n[{ckt.upper()}] Feasible points (Delay <= +5% AND Power <= P_conv): {int(np.sum(valid_mask))}")
        print("  Top 5 Candidates (Ranked by Minimum Power):")
        for c in ckt_top20[:5]:
            print(f"    Rank {c['rank']:2d}: Wn={c['Wn_um']}u, Wp={c['Wp_um']}u, L={c['L_um']}u | "
                  f"P_pred={c['pred_power_uW']:.4f}uW (saving={c['pred_power_saving_pct']:+.2f}%), "
                  f"D_pred={c['pred_delay_ps']:.1f}ps (overhead={c['pred_delay_overhead_pct']:+.2f}%)")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_file = RESULTS_DIR / "top_candidates.json"
    with open(out_file, "w") as f:
        json.dump(top_candidates, f, indent=2)
    print(f"\nSaved revised top 20 candidates to {out_file}")

if __name__ == "__main__":
    run_optimization()
