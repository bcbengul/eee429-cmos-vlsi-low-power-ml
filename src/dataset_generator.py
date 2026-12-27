"""
Direct SPICE Batch Training Dataset Generator (Latin Hypercube Sampling + Operating-Point Focus)
Executes real LTspice batch simulations across the 180 nm CMOS parameter space:
- Wn (0.18u - 1.80u), Wp (0.18u - 2.50u), L (0.18u - 0.36u)
- f_clk (10 MHz - 100 MHz), C_L (5 fF - 50 fF)
- VDD = 1.8 V (fixed)
Combines broad 5D Latin Hypercube Sampling (LHS) with focused 3D LHS at the benchmark
operating point (f_clk=50 MHz, C_L=20 fF) for high surrogate accuracy.
"""

import time
import random
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import qmc
from concurrent.futures import ThreadPoolExecutor, as_completed

import sys
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from spice_automation import run_simulation

DATA_FILE = BASE_DIR / "spice_training_dataset.csv"
LOG_FILE = BASE_DIR / "dataset_generation.log"


def build_lhs_samples(n_broad: int, n_focused: int, seed: int):
    """Generates broad 5D LHS samples + focused 3D LHS samples at (50 MHz, 20 fF)."""
    # Broad 5D LHS: [Wn, Wp, L, f_clk, C_load]
    sampler_5d = qmc.LatinHypercube(d=5, seed=seed)
    u5 = sampler_5d.random(n=n_broad)
    l_bounds_5d = [0.18, 0.18, 0.18, 10.0, 5.0]
    u_bounds_5d = [1.80, 2.50, 0.36, 100.0, 50.0]
    s5 = qmc.scale(u5, l_bounds_5d, u_bounds_5d)

    # Focused 3D LHS at f_clk=50 MHz, C_load=20 fF: [Wn, Wp, L]
    # Also includes tighter density around low-power region (Wn: 0.18-1.2, Wp: 0.18-1.6)
    sampler_3d = qmc.LatinHypercube(d=3, seed=seed + 100)
    u3 = sampler_3d.random(n=n_focused)
    l_bounds_3d = [0.18, 0.18, 0.18]
    u_bounds_3d = [1.20, 1.80, 0.30]
    s3 = qmc.scale(u3, l_bounds_3d, u_bounds_3d)

    samples = []
    for row in s5:
        samples.append((round(float(row[0]), 4), round(float(row[1]), 4), round(float(row[2]), 4),
                        round(float(row[3]), 2), round(float(row[4]), 2)))
    for row in s3:
        samples.append((round(float(row[0]), 4), round(float(row[1]), 4), round(float(row[2]), 4),
                        50.0, 20.0))

    # Always include exact conventional reference point
    samples.append((0.36, 0.72, 0.18, 50.0, 20.0))
    return samples


def sample_random_param():
    wn = round(random.uniform(0.18, 1.80), 4)
    wp = round(random.uniform(0.18, 2.50), 4)
    l_ch = round(random.uniform(0.18, 0.36), 4)
    f_clk = round(random.uniform(10.0, 100.0), 2)
    cl = round(random.uniform(5.0, 50.0), 2)
    return wn, wp, l_ch, f_clk, cl


def generate_circuit_data(circuit_type: str, n_broad: int, n_focused: int, seed: int, max_workers: int = 8):
    target_count = n_broad + n_focused + 1
    initial_samples = build_lhs_samples(n_broad, n_focused, seed)
    valid_records = []
    discarded_count = 0
    sim_id_counter = 0

    print(f"\n[SPICE GENERATOR] Starting {circuit_type} (Target: {target_count} valid LHS simulations)...")
    t0 = time.time()

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all LHS samples first
        futures = []
        for wn, wp, l_ch, f_clk, cl in initial_samples:
            sim_id_counter += 1
            futures.append(executor.submit(run_simulation, circuit_type, wn, wp, l_ch, f_clk, cl, sim_id_counter))

        for fut in as_completed(futures):
            res = fut.result()
            if res is not None:
                valid_records.append(res)
            else:
                discarded_count += 1
            print(f"  Progress: {len(valid_records)} / {target_count} valid (Discarded: {discarded_count})", end="\r")

        # Top-up any discarded runs so we hit exact target_count
        while len(valid_records) < target_count:
            needed = target_count - len(valid_records)
            batch = []
            for _ in range(min(max_workers * 2, needed * 2)):
                sim_id_counter += 1
                wn, wp, l_ch, f_clk, cl = sample_random_param()
                batch.append(executor.submit(run_simulation, circuit_type, wn, wp, l_ch, f_clk, cl, sim_id_counter))
            for fut in as_completed(batch):
                res = fut.result()
                if res is not None and len(valid_records) < target_count:
                    valid_records.append(res)
                elif res is None:
                    discarded_count += 1
                print(f"  Progress: {len(valid_records)} / {target_count} valid (Discarded: {discarded_count})", end="\r")

    elapsed = time.time() - t0
    print(f"\nCompleted {circuit_type}: {len(valid_records)} valid in {elapsed:.1f}s. Discarded invalid: {discarded_count}")
    return valid_records, discarded_count


def run_dataset_generation():
    random.seed(42)
    DATA_FILE.parent.mkdir(exist_ok=True, parents=True)

    configs = {
        'inverter': (250, 100, 42),
        'mux2to1': (200, 100, 43),
        'full_adder': (200, 100, 44),
    }

    all_data = []
    log_lines = []

    total_start = time.time()
    for ckt, (n_broad, n_focused, seed) in configs.items():
        data, discarded = generate_circuit_data(ckt, n_broad, n_focused, seed, max_workers=8)
        all_data.extend(data)
        log_lines.append(f"Circuit: {ckt:12s} | Broad LHS: {n_broad} | Focused LHS: {n_focused} | Valid: {len(data)} | Discarded: {discarded}")

    df = pd.DataFrame(all_data)
    df.to_csv(DATA_FILE, index=False)

    total_elapsed = time.time() - total_start
    log_lines.append(f"\nTotal Simulations Generated: {len(df)} across {total_elapsed:.1f}s")
    log_lines.append(f"Output saved to: {DATA_FILE}")

    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(log_lines))

    print("\n=======================================================")
    print("\n".join(log_lines))
    print("=======================================================")


if __name__ == "__main__":
    run_dataset_generation()
