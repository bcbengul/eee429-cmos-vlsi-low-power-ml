"""
Comprehensive SPICE Automation & Measurement Engine
Adheres to strict rules:
- Generic 180 nm BSIM3v3 Model
- Realistic reference inverter driver stage for all inputs
- Total average power: (Drivers + DUT)
- Delay: from DUT input (driver output) to DUT output
- Accurate steady-state measurement window
"""

import os
import shutil
import subprocess
import re
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = PROJECT_ROOT / "02_LTspice_Devreler" / "generic180.mod"


def _find_ltspice_exe() -> str:
    """Locate LTspice executable portably across Windows installations."""
    candidates = [
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\ADI\LTspice\LTspice.exe"),
        r"C:\Program Files\ADI\LTspice\LTspice.exe",
        r"C:\Program Files\LTC\LTspiceXVII\XVIIx64.exe",
    ]
    for candidate in candidates:
        if Path(candidate).is_file():
            return candidate
    which_exe = shutil.which("LTspice") or shutil.which("LTspice.exe")
    return which_exe if which_exe else candidates[0]


LTSPICE_EXE = _find_ltspice_exe()

def build_inverter_netlist(wn_um: float, wp_um: float, l_um: float, f_clk_mhz: float, cl_ff: float) -> str:
    t_per = 1.0 / (f_clk_mhz * 1e6)
    return f"""* Inverter Netlist
.INCLUDE "{MODEL_PATH}"

.PARAM supply_voltage=1.8
.PARAM wn={wn_um}u
.PARAM wp={wp_um}u
.PARAM l_ch={l_um}u
.PARAM c_load={cl_ff}fF
.PARAM t_per={t_per:.6e}
.PARAM t_pw={0.5*t_per:.6e}
.PARAM t_rf=50ps

Vdd vdd 0 DC {{supply_voltage}}
Vss gnd 0 DC 0

Vin_raw in_raw 0 PULSE(0 {{supply_voltage}} 0.1n {{t_rf}} {{t_rf}} {{t_pw}} {{t_per}})

* Driver Inverter (Wn=0.36u, Wp=0.72u, L=0.18u)
M_drv_p in_dut in_raw vdd vdd CMOSP W=0.72u L=0.18u
M_drv_n in_dut in_raw gnd gnd CMOSN W=0.36u L=0.18u

* DUT Inverter
M_dut_p out in_dut vdd vdd CMOSP W={{wp}} L={{l_ch}}
M_dut_n out in_dut gnd gnd CMOSN W={{wn}} L={{l_ch}}

Cload out 0 {{c_load}}

.TRAN 0 {4*t_per:.6e} 0 {t_per/50:.6e}

.MEAS TRAN avg_pwr AVG -V(vdd)*I(Vdd) FROM {2*t_per:.6e} TO {4*t_per:.6e}
.MEAS TRAN t_phl TRIG V(in_dut) VAL=0.9 RISE=1 TD={2.2*t_per:.6e} TARG V(out) VAL=0.9 FALL=1 TD={2.2*t_per:.6e}
.MEAS TRAN t_plh TRIG V(in_dut) VAL=0.9 FALL=1 TD={2.7*t_per:.6e} TARG V(out) VAL=0.9 RISE=1 TD={2.7*t_per:.6e}
.MEAS TRAN t_pd  PARAM (t_phl+t_plh)/2
.MEAS TRAN pdp   PARAM avg_pwr*t_pd
.MEAS TRAN v_oh MAX V(out) FROM {2*t_per:.6e} TO {4*t_per:.6e}
.MEAS TRAN v_ol MIN V(out) FROM {2*t_per:.6e} TO {4*t_per:.6e}

.BACKANNO
.END
"""

def build_mux_netlist(wn_um: float, wp_um: float, l_um: float, f_clk_mhz: float, cl_ff: float) -> str:
    t_per = 1.0 / (f_clk_mhz * 1e6)
    return f"""* Static CMOS 2:1 MUX (Figure 4)
.INCLUDE "{MODEL_PATH}"

.PARAM supply_voltage=1.8
.PARAM wn={wn_um}u
.PARAM wp={wp_um}u
.PARAM l_ch={l_um}u
.PARAM c_load={cl_ff}fF
.PARAM t_per={t_per:.6e}
.PARAM t_rf=50ps

Vdd vdd 0 DC {{supply_voltage}}
Vss gnd 0 DC 0

* Stimuli
Va_raw a_raw 0 PULSE(0 {{supply_voltage}} 0.1n {{t_rf}} {{t_rf}} {0.5*t_per:.6e} {t_per:.6e})
Vs_raw s_raw 0 PULSE(0 {{supply_voltage}} 0.2n {{t_rf}} {{t_rf}} {1.0*t_per:.6e} {2.0*t_per:.6e})
Vb_raw b_raw 0 PULSE(0 {{supply_voltage}} 0.3n {{t_rf}} {{t_rf}} {2.0*t_per:.6e} {4.0*t_per:.6e})

* Drivers
Mda_p a_dut a_raw vdd vdd CMOSP W=0.72u L=0.18u
Mda_n a_dut a_raw gnd gnd CMOSN W=0.36u L=0.18u

Mds_p s_dut s_raw vdd vdd CMOSP W=0.72u L=0.18u
Mds_n s_dut s_raw gnd gnd CMOSN W=0.36u L=0.18u

Mdb_p b_dut b_raw vdd vdd CMOSP W=0.72u L=0.18u
Mdb_n b_dut b_raw gnd gnd CMOSN W=0.36u L=0.18u

* DUT: Static CMOS 2:1 MUX (Figure 4)
M_sinv_p s_bar s_dut vdd vdd CMOSP W={{wp}} L={{l_ch}}
M_sinv_n s_bar s_dut gnd gnd CMOSN W={{wn}} L={{l_ch}}

MP1 n_pmid a_dut vdd vdd CMOSP W={{wp}} L={{l_ch}}
MP2 n_pmid s_bar vdd vdd CMOSP W={{wp}} L={{l_ch}}
MP3 mid_out b_dut n_pmid vdd CMOSP W={{wp}} L={{l_ch}}
MP4 mid_out s_dut n_pmid vdd CMOSP W={{wp}} L={{l_ch}}

MN1 mid_out a_dut  n_nmid1 gnd CMOSN W={{wn}} L={{l_ch}}
MN2 n_nmid1 s_bar gnd     gnd CMOSN W={{wn}} L={{l_ch}}
MN3 mid_out b_dut  n_nmid2 gnd CMOSN W={{wn}} L={{l_ch}}
MN4 n_nmid2 s_dut gnd     gnd CMOSN W={{wn}} L={{l_ch}}

MP_out out mid_out vdd vdd CMOSP W={{wp}} L={{l_ch}}
MN_out out mid_out gnd gnd CMOSN W={{wn}} L={{l_ch}}

Cload out 0 {{c_load}}

.TRAN 0 {16*t_per:.6e} 0 {t_per/50:.6e}

.MEAS TRAN avg_pwr AVG -V(vdd)*I(Vdd) FROM {8*t_per:.6e} TO {16*t_per:.6e}

* A -> Out transitions:
.MEAS TRAN t_plh_a TRIG V(a_dut) VAL=0.9 RISE=1 TD={10.45*t_per:.6e} TARG V(out) VAL=0.9 RISE=1 TD={10.45*t_per:.6e}
.MEAS TRAN t_phl_a TRIG V(a_dut) VAL=0.9 FALL=1 TD={12.95*t_per:.6e} TARG V(out) VAL=0.9 FALL=1 TD={12.95*t_per:.6e}
.MEAS TRAN t_pd_a  PARAM (t_plh_a+t_phl_a)/2

* B -> Out transition:
.MEAS TRAN t_phl_b TRIG V(b_dut) VAL=0.9 FALL=1 TD={11.95*t_per:.6e} TARG V(out) VAL=0.9 FALL=1 TD={11.95*t_per:.6e}

* Worst-case propagation delay
.MEAS TRAN t_pd PARAM max(t_pd_a, t_phl_b)
.MEAS TRAN pdp  PARAM avg_pwr*t_pd
.MEAS TRAN v_oh MAX V(out) FROM {8*t_per:.6e} TO {16*t_per:.6e}
.MEAS TRAN v_ol MIN V(out) FROM {8*t_per:.6e} TO {16*t_per:.6e}

.BACKANNO
.END
"""

def build_full_adder_netlist(wn_um: float, wp_um: float, l_um: float, f_clk_mhz: float, cl_ff: float) -> str:
    t_per = 1.0 / (f_clk_mhz * 1e6)
    return f"""* Figure 3 CMOS Full Adder
.INCLUDE "{MODEL_PATH}"

.PARAM supply_voltage=1.8
.PARAM wn={wn_um}u
.PARAM wp={wp_um}u
.PARAM l_ch={l_um}u
.PARAM c_load={cl_ff}fF
.PARAM t_per={t_per:.6e}
.PARAM t_rf=50ps

Vdd vdd 0 DC {{supply_voltage}}
Vss gnd 0 DC 0

* Inputs: A (f_clk), B (f_clk/2), Cin (f_clk/4)
Va_raw a_raw 0 PULSE(0 {{supply_voltage}} 0.1n {{t_rf}} {{t_rf}} {0.5*t_per:.6e} {t_per:.6e})
Vb_raw b_raw 0 PULSE(0 {{supply_voltage}} 0.2n {{t_rf}} {{t_rf}} {1.0*t_per:.6e} {2.0*t_per:.6e})
Vc_raw c_raw 0 PULSE(0 {{supply_voltage}} 0.3n {{t_rf}} {{t_rf}} {2.0*t_per:.6e} {4.0*t_per:.6e})

* Drivers
Mda_p a a_raw vdd vdd CMOSP W=0.72u L=0.18u
Mda_n a a_raw gnd gnd CMOSN W=0.36u L=0.18u

Mdb_p b b_raw vdd vdd CMOSP W=0.72u L=0.18u
Mdb_n b b_raw gnd gnd CMOSN W=0.36u L=0.18u

Mdc_p cin c_raw vdd vdd CMOSP W=0.72u L=0.18u
Mdc_n cin c_raw gnd gnd CMOSN W=0.36u L=0.18u

* Module 1: Inverter on B
M_binv_p b_bar b vdd vdd CMOSP W={{wp}} L={{l_ch}}
M_binv_n b_bar b gnd gnd CMOSN W={{wn}} L={{l_ch}}

* Module 1: XOR / XNOR generation
M1_p1 mid_h a a vdd CMOSP W={{wp}} L={{l_ch}}
M1_n1 mid_h a b_bar gnd CMOSN W={{wn}} L={{l_ch}}
M1_p2 h a mid_h vdd CMOSP W={{wp}} L={{l_ch}}

M1_p3 mid_hb a b_bar vdd CMOSP W={{wp}} L={{l_ch}}
M1_n2 mid_hb a a gnd CMOSN W={{wn}} L={{l_ch}}
M1_n3 h_bar a mid_hb gnd CMOSN W={{wn}} L={{l_ch}}

M_fb_n h h_bar gnd gnd CMOSN W={{wn}} L={{l_ch}}
M_fb_p h_bar h vdd vdd CMOSP W={{wp}} L={{l_ch}}

* Module 2: Sum
M2_p1 sum cin h vdd CMOSP W={{wp}} L={{l_ch}}
M2_n1 sum cin h_bar gnd CMOSN W={{wn}} L={{l_ch}}
M2_p2 sum h cin vdd CMOSP W={{wp}} L={{l_ch}}
M2_n2 sum h_bar cin gnd CMOSN W={{wn}} L={{l_ch}}

* Module 3: Cout
M3_p1 cout h cin vdd CMOSP W={{wp}} L={{l_ch}}
M3_n1 cout h a gnd CMOSN W={{wn}} L={{l_ch}}
M3_p2 cout h_bar a vdd CMOSP W={{wp}} L={{l_ch}}
M3_n2 cout h_bar cin gnd CMOSN W={{wn}} L={{l_ch}}

Cload_s sum 0 {{c_load}}
Cload_c cout 0 {{c_load}}

.TRAN 0 {16*t_per:.6e} 0 {t_per/50:.6e}

.MEAS TRAN avg_pwr AVG -V(vdd)*I(Vdd) FROM {8*t_per:.6e} TO {16*t_per:.6e}

* A -> Sum transition
.MEAS TRAN t_in_a1  WHEN V(a)=0.9 FALL=1 TD={10.0*t_per:.6e}
.MEAS TRAN t_out_s1 WHEN V(sum)=0.9 TD={10.0*t_per:.6e}
.MEAS TRAN t_pd_sum PARAM abs(t_out_s1 - t_in_a1)

* Cin -> Cout transition
.MEAS TRAN t_in_c1   WHEN V(cin)=0.9 FALL=1 TD={12.0*t_per:.6e}
.MEAS TRAN t_out_c1  WHEN V(cout)=0.9 TD={12.0*t_per:.6e}
.MEAS TRAN t_pd_cout PARAM abs(t_out_c1 - t_in_c1)

* Worst-case delay
.MEAS TRAN t_pd PARAM max(t_pd_sum, t_pd_cout)
.MEAS TRAN pdp  PARAM avg_pwr*t_pd

.MEAS TRAN v_oh_sum  MAX V(sum)  FROM {8*t_per:.6e} TO {16*t_per:.6e}
.MEAS TRAN v_ol_sum  MIN V(sum)  FROM {8*t_per:.6e} TO {16*t_per:.6e}
.MEAS TRAN v_oh_cout MAX V(cout) FROM {8*t_per:.6e} TO {16*t_per:.6e}
.MEAS TRAN v_ol_cout MIN V(cout) FROM {8*t_per:.6e} TO {16*t_per:.6e}

.BACKANNO
.END
"""

def parse_log_measurements(log_path: Path) -> Dict[str, float]:
    if not log_path.exists():
        return {}
    with open(log_path, 'r', errors='ignore') as f:
        content = f.read()
    
    measurements = {}
    lines = content.splitlines()
    for line in lines:
        line = line.strip()
        if not line or "FAIL'ed" in line:
            continue
        # Format: key: ... = val [FROM ...] or key = val
        if ':' in line and '=' in line:
            key = line.split(':')[0].strip().lower()
            val_part = line.split('=')[-1].strip().split()[0]
            try:
                measurements[key] = float(val_part)
            except ValueError:
                pass
        elif '=' in line:
            key = line.split('=')[0].strip().lower()
            val_part = line.split('=')[1].strip().split()[0]
            try:
                measurements[key] = float(val_part)
            except ValueError:
                pass
    return measurements

def run_simulation(circuit_type: str, wn_um: float, wp_um: float, l_um: float, 
                   f_clk_mhz: float, cl_ff: float, sim_id: int = 0) -> Optional[Dict[str, Any]]:
    """Runs a single simulation deck, verifies validity, and returns extracted metrics."""
    if circuit_type == 'inverter':
        deck_content = build_inverter_netlist(wn_um, wp_um, l_um, f_clk_mhz, cl_ff)
    elif circuit_type == 'mux2to1':
        deck_content = build_mux_netlist(wn_um, wp_um, l_um, f_clk_mhz, cl_ff)
    elif circuit_type == 'full_adder':
        deck_content = build_full_adder_netlist(wn_um, wp_um, l_um, f_clk_mhz, cl_ff)
    else:
        raise ValueError(f"Unknown circuit {circuit_type}")
        
    with tempfile.TemporaryDirectory(prefix="ltspice_batch_") as tmp_dir:
        batch_dir = Path(tmp_dir)
        deck_file = batch_dir / f"run_{circuit_type}_{sim_id}.sp"
        log_file = batch_dir / f"run_{circuit_type}_{sim_id}.log"

        with open(deck_file, "w") as f:
            f.write(deck_content)

        cmd = [LTSPICE_EXE, "-b", str(deck_file)]
        subprocess.run(cmd, capture_output=True, text=True, cwd=batch_dir)

        metrics = parse_log_measurements(log_file)
            
    # Check validity (avg_pwr and t_pd must be present and positive)
    if 'avg_pwr' not in metrics or 't_pd' not in metrics:
        return None
    
    power = abs(metrics['avg_pwr'])
    delay = abs(metrics['t_pd'])
    
    # Validation filters:
    # 1. Delay must be realistic (between 1 ps and 50 ns)
    if delay < 1e-12 or delay > 50e-9:
        return None
    # 2. Power must be positive and non-zero
    if power <= 0:
        return None
        
    v_oh = metrics.get('v_oh', metrics.get('v_oh_sum', 1.8))
    v_ol = metrics.get('v_ol', metrics.get('v_ol_sum', 0.0))
    
    # Voltage drop check: if output doesn't reach at least 0.9V, it's invalid
    if v_oh < 0.9:
        return None
        
    return {
        'circuit': circuit_type,
        'Wn_um': wn_um,
        'Wp_um': wp_um,
        'L_um': l_um,
        'f_clk_MHz': f_clk_mhz,
        'C_load_fF': cl_ff,
        'Power_uW': power * 1e6,
        'Delay_ps': delay * 1e12,
        'PDP_fJ': power * delay * 1e15,
        'v_oh': v_oh,
        'v_ol': v_ol
    }

if __name__ == "__main__":
    print("Testing runner on conventional reference designs...")
    for ckt in ['inverter', 'mux2to1', 'full_adder']:
        res = run_simulation(ckt, wn_um=0.36, wp_um=0.72, l_um=0.18, f_clk_mhz=50.0, cl_ff=20.0, sim_id=999)
        print(f"[{ckt}] Result:", res)
