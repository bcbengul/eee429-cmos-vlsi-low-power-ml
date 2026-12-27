* Fig 3 Full Adder Functional Test
.INCLUDE "generic180.mod"

.PARAM supply_voltage=1.8
.PARAM wn=0.36u
.PARAM wp=0.72u
.PARAM l_ch=0.18u
.PARAM c_load=20fF
.PARAM t_per=20n
.PARAM t_rf=50ps

Vdd vdd 0 DC {supply_voltage}
Vss gnd 0 DC 0

* Inputs covering all 8 combinations
Va a_raw 0 PULSE(0 {supply_voltage} 1n {t_rf} {t_rf} {t_per*0.5} {t_per})
Vb b_raw 0 PULSE(0 {supply_voltage} 1n {t_rf} {t_rf} {t_per}     {2*t_per})
Vc c_raw 0 PULSE(0 {supply_voltage} 1n {t_rf} {t_rf} {2*t_per}   {4*t_per})

* Drivers
Mda_p a a_raw vdd vdd CMOSP W=0.72u L=0.18u
Mda_n a a_raw gnd gnd CMOSN W=0.36u L=0.18u

Mdb_p b b_raw vdd vdd CMOSP W=0.72u L=0.18u
Mdb_n b b_raw gnd gnd CMOSN W=0.36u L=0.18u

Mdc_p cin c_raw vdd vdd CMOSP W=0.72u L=0.18u
Mdc_n cin c_raw gnd gnd CMOSN W=0.36u L=0.18u

* Module 1: Inverter on B
M_binv_p b_bar b vdd vdd CMOSP W={wp} L={l_ch}
M_binv_n b_bar b gnd gnd CMOSN W={wn} L={l_ch}

* Module 1: XOR / XNOR generation
* Top branch (H = A xor B)
M1_p1 mid_h a a vdd CMOSP W={wp} L={l_ch}
M1_n1 mid_h a b_bar gnd CMOSN W={wn} L={l_ch}
M1_p2 h a mid_h vdd CMOSP W={wp} L={l_ch}

* Bottom branch (H_bar = ~(A xor B))
M1_p3 mid_hb a b_bar vdd CMOSP W={wp} L={l_ch}
M1_n2 mid_hb a a gnd CMOSN W={wn} L={l_ch}
M1_n3 h_bar a mid_hb gnd CMOSN W={wn} L={l_ch}

* Feedback loop (level restoration)
M_fb_n h h_bar gnd gnd CMOSN W={wn} L={l_ch}
M_fb_p h_bar h vdd vdd CMOSP W={wp} L={l_ch}

* Module 2: Sum
M2_p1 sum cin h vdd CMOSP W={wp} L={l_ch}
M2_n1 sum cin h_bar gnd CMOSN W={wn} L={l_ch}
M2_p2 sum h cin vdd CMOSP W={wp} L={l_ch}
M2_n2 sum h_bar cin gnd CMOSN W={wn} L={l_ch}

* Module 3: Cout
M3_p1 cout h cin vdd CMOSP W={wp} L={l_ch}
M3_n1 cout h a gnd CMOSN W={wn} L={l_ch}
M3_p2 cout h_bar a vdd CMOSP W={wp} L={l_ch}
M3_n2 cout h_bar cin gnd CMOSN W={wn} L={l_ch}

Cload_s sum 0 {c_load}
Cload_c cout 0 {c_load}

.TRAN 10ps 80n 0 10ps

.MEAS TRAN avg_pwr AVG -V(vdd)*I(Vdd) FROM 40n TO 80n
.MEAS TRAN v_oh_sum MAX V(sum) FROM 40n TO 80n
.MEAS TRAN v_ol_sum MIN V(sum) FROM 40n TO 80n
.MEAS TRAN v_oh_cout MAX V(cout) FROM 40n TO 80n
.MEAS TRAN v_ol_cout MIN V(cout) FROM 40n TO 80n

.BACKANNO
.END
