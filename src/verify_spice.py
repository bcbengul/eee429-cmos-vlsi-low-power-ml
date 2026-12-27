"""
Physical LTspice Verification Engine & Fallback Selection
Revised per User Instructions:
1. Evaluates candidates sequentially from top of ranking (lowest predicted power).
2. For each candidate:
   - Measures real physical Power and Delay in LTspice (VDD=1.8V, f=50MHz, CL=20fF, driver stage active).
   - Real Delay Overhead (%) = (Delay_spice - Delay_conv) / Delay_conv * 100
   - Real Power Saving (%) = (Power_conv - Power_spice) / Power_conv * 100
   - If Delay Overhead <= +5.0% AND Power Saving >= 0%:
     -> Selects as optimal design and completes verification for this circuit.
   - If Delay Overhead > +5.0% or Power increased:
     -> Fallback to next candidate in ranking (up to 20 candidates).
3. If all 20 candidates fail:
   -> Reports honestly '0% savings (constraint not met)' with baseline preserved.
4. Measures V_OH, V_OL and confirms threshold voltage loss.
5. Exports 'ltspice_final_benchmark.csv' and 'ltspice_verification_summary.json'.
"""

import json
from pathlib import Path
import pandas as pd
import sys

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from spice_automation import run_simulation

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

CANDIDATES_FILE = BASE_DIR / "top_candidates.json"
BENCHMARK_CSV = BASE_DIR / "ltspice_final_benchmark.csv"
VERIFICATION_JSON = BASE_DIR / "ltspice_verification_summary.json"

def verify_all_circuits():
    with open(CANDIDATES_FILE, 'r') as f:
        candidates_data = json.load(f)

    circuits = ['inverter', 'mux2to1', 'full_adder']
    final_benchmark_rows = []
    verification_summary = {}

    print("\n=================================================================")
    print(" REVISED PHYSICAL LTSPICE VERIFICATION & FALLBACK EVALUATION")
    print(" Conditions: VDD = 1.8 V, f_clk = 50 MHz, C_load = 20 fF")
    print(" Objective: Lowest Power subject to Delay Overhead <= +5.0%")
    print("=================================================================")

    for ckt in circuits:
        base_spec = CONVENTIONAL_BASELINES[ckt]
        print(f"\nEvaluating Circuit: {ckt.upper()}")
        print(f"Conventional Reference Baseline:")
        print(f"  Wn = {base_spec['Wn_um']} um, Wp = {base_spec['Wp_um']} um, L = {base_spec['L_um']} um")

        # 1. Run physical baseline
        spice_base = run_simulation(
            ckt, wn_um=base_spec['Wn_um'], wp_um=base_spec['Wp_um'], l_um=base_spec['L_um'],
            f_clk_mhz=50.0, cl_ff=20.0, sim_id=900
        )
        p_base = spice_base['Power_uW']
        d_base = spice_base['Delay_ps']
        pdp_base = spice_base['PDP_fJ']
        voh_base = spice_base['v_oh']
        vol_base = spice_base['v_ol']

        print(f"  LTspice Physical Baseline Measurements:")
        print(f"    Power: {p_base:.4f} uW | Delay: {d_base:.2f} ps | PDP: {pdp_base:.4f} fJ")
        print(f"    V_OH:  {voh_base:.4f} V  | V_OL:  {vol_base:.4f} V")

        # 2. Sequential fallback through top 20 candidates
        top_list = candidates_data[ckt]
        tested_candidates = []
        selected_optimal = None

        print(f"\n  Evaluating candidates sequentially (Fallback limit: 20 candidates):")
        for cand in top_list[:20]:
            rank = cand['rank']
            wn = cand['Wn_um']
            wp = cand['Wp_um']
            l_ch = cand['L_um']

            sim_res = run_simulation(
                ckt, wn_um=wn, wp_um=wp, l_um=l_ch, f_clk_mhz=50.0, cl_ff=20.0, sim_id=1000 + rank
            )

            if sim_res is None:
                print(f"    Rank {rank:2d} (Wn={wn}u, Wp={wp}u, L={l_ch}u): SIMULATION FAILED")
                continue

            p_spice = sim_res['Power_uW']
            d_spice = sim_res['Delay_ps']
            pdp_spice = sim_res['PDP_fJ']
            voh_spice = sim_res['v_oh']
            vol_spice = sim_res['v_ol']

            real_d_overhead_pct = ((d_spice - d_base) / d_base) * 100.0
            real_p_saving_pct = ((p_base - p_spice) / p_base) * 100.0
            
            # Constraint: Delay overhead <= +5.0% AND must reduce power (real_p_saving_pct >= 0)
            constraint_met = (real_d_overhead_pct <= 5.0) and (real_p_saving_pct >= 0.0)

            record = {
                'rank': rank,
                'Wn_um': wn, 'Wp_um': wp, 'L_um': l_ch,
                'spice_power_uW': p_spice,
                'spice_delay_ps': d_spice,
                'spice_pdp_fJ': pdp_spice,
                'power_saving_pct': real_p_saving_pct,
                'delay_overhead_pct': real_d_overhead_pct,
                'constraint_met': constraint_met,
                'v_oh': voh_spice,
                'v_ol': vol_spice
            }
            tested_candidates.append(record)

            status = "PASS (SELECTED)" if constraint_met else ("FAIL (Delay > +5%)" if real_d_overhead_pct > 5.0 else "FAIL (No Power Saving)")
            print(f"    Rank {rank:2d}: Wn={wn:.2f}u, Wp={wp:.2f}u, L={l_ch:.2f}u -> Power: {p_spice:.4f}uW ({real_p_saving_pct:+.2f}%), Delay: {d_spice:.2f}ps ({real_d_overhead_pct:+.2f}%) [{status}]")

            if constraint_met:
                selected_optimal = record
                print(f"    >>> Candidate at Rank {rank} satisfies all constraints! Selected as optimal design.")
                break

        # 3. Decision
        if selected_optimal is not None:
            final_design = selected_optimal
            print(f"\n  [FINAL OPTIMAL SELECTION]: Rank {final_design['rank']}")
            print(f"    Wn* = {final_design['Wn_um']} um, Wp* = {final_design['Wp_um']} um, L* = {final_design['L_um']} um")
            print(f"    Measured Power: {final_design['spice_power_uW']:.4f} uW (Power Saving: {final_design['power_saving_pct']:+.2f}%)")
            print(f"    Measured Delay: {final_design['spice_delay_ps']:.2f} ps (Delay Overhead: {final_design['delay_overhead_pct']:+.2f}%)")
            print(f"    Measured PDP:   {final_design['spice_pdp_fJ']:.4f} fJ")
            status_note = "Optimized (Constraint Met)"
        else:
            final_design = {
                'rank': -1,
                'Wn_um': base_spec['Wn_um'], 'Wp_um': base_spec['Wp_um'], 'L_um': base_spec['L_um'],
                'spice_power_uW': p_base,
                'spice_delay_ps': d_base,
                'spice_pdp_fJ': pdp_base,
                'power_saving_pct': 0.0,
                'delay_overhead_pct': 0.0,
                'constraint_met': False,
                'v_oh': voh_base,
                'v_ol': vol_base
            }
            print(f"\n  [FALLBACK EXHAUSTED]: None of top 20 candidates satisfied constraint.")
            print(f"    Reporting 0% savings (constraint not met). Conventional reference retained.")
            status_note = "%0 tasarruf (kısıt sağlanamadı)"

        # Threshold drop check
        vth_drop_detected = (final_design['v_oh'] < 1.70) or (final_design['v_ol'] > 0.10)
        vth_drop_val = max(0.0, 1.80 - final_design['v_oh'])

        verification_summary[ckt] = {
            'status': status_note,
            'baseline': {
                'Wn_um': base_spec['Wn_um'], 'Wp_um': base_spec['Wp_um'], 'L_um': base_spec['L_um'],
                'power_uW': round(p_base, 4), 'delay_ps': round(d_base, 2), 'pdp_fJ': round(pdp_base, 4),
                'v_oh': round(voh_base, 4), 'v_ol': round(vol_base, 4)
            },
            'optimal_selected': {
                'rank': final_design['rank'],
                'Wn_um': final_design['Wn_um'], 'Wp_um': final_design['Wp_um'], 'L_um': final_design['L_um'],
                'power_uW': round(final_design['spice_power_uW'], 4),
                'delay_ps': round(final_design['spice_delay_ps'], 2),
                'pdp_fJ': round(final_design['spice_pdp_fJ'], 4),
                'power_saving_pct': round(final_design['power_saving_pct'], 2),
                'delay_overhead_pct': round(final_design['delay_overhead_pct'], 2),
                'pdp_reduction_pct': round((pdp_base - final_design['spice_pdp_fJ']) / pdp_base * 100.0, 2),
                'v_oh': round(final_design['v_oh'], 4),
                'v_ol': round(final_design['v_ol'], 4),
                'vth_drop_detected': vth_drop_detected,
                'vth_drop_V': round(vth_drop_val, 4)
            },
            'tested_candidates': tested_candidates
        }

        final_benchmark_rows.append({
            'Circuit': ckt,
            'Conv_Wn_um': base_spec['Wn_um'],
            'Conv_Wp_um': base_spec['Wp_um'],
            'Conv_L_um': base_spec['L_um'],
            'Conv_Power_uW': round(p_base, 4),
            'Conv_Delay_ps': round(d_base, 2),
            'Conv_PDP_fJ': round(pdp_base, 4),
            'Opt_Wn_um': final_design['Wn_um'],
            'Opt_Wp_um': final_design['Wp_um'],
            'Opt_L_um': final_design['L_um'],
            'Opt_Power_uW': round(final_design['spice_power_uW'], 4),
            'Opt_Delay_ps': round(final_design['spice_delay_ps'], 2),
            'Opt_PDP_fJ': round(final_design['spice_pdp_fJ'], 4),
            'Power_Savings_pct': round(final_design['power_saving_pct'], 2),
            'Delay_Overhead_pct': round(final_design['delay_overhead_pct'], 2),
            'PDP_Reduction_pct': round((pdp_base - final_design['spice_pdp_fJ']) / pdp_base * 100.0, 2),
            'V_OH_V': round(final_design['v_oh'], 4),
            'V_OL_V': round(final_design['v_ol'], 4),
            'Status': status_note
        })

    # Save outputs
    df_final = pd.DataFrame(final_benchmark_rows)
    df_final.to_csv(BENCHMARK_CSV, index=False)

    with open(VERIFICATION_JSON, 'w') as f:
        json.dump(verification_summary, f, indent=2)

    print("\n=================================================================")
    print(" FINAL VERIFIED BENCHMARK TABLE (DIRECT LTSPICE MEASUREMENTS)")
    print("=================================================================")
    print(df_final.to_string(index=False))
    print(f"\nSaved final benchmark table to: {BENCHMARK_CSV}")
    print(f"Saved complete verification summary to: {VERIFICATION_JSON}")

if __name__ == "__main__":
    verify_all_circuits()
