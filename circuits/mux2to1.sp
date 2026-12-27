* CMOS 2:1 Multiplexer for 180nm Power & Delay Characterization
.INCLUDE "generic180.mod"

.PARAM supply_voltage=1.8
.PARAM wn=0.5u
.PARAM wp=1.0u
.PARAM l_ch=0.18u
.PARAM c_load=15fF
.PARAM f_clk=50Meg
.PARAM t_per={1/f_clk}
.PARAM t_rf=50ps

* Power supplies
Vdd vdd 0 DC {supply_voltage}
Vss gnd 0 DC 0

* Inputs: A, B, S (Select)
Va a 0 PULSE(0 {supply_voltage} 0.5n {t_rf} {t_rf} {t_per*0.5} {t_per})
Vb b 0 PULSE(0 {supply_voltage} 1.0n {t_rf} {t_rf} {t_per}     {2*t_per})
Vs s 0 PULSE(0 {supply_voltage} 2.0n {t_rf} {t_rf} {2*t_per}   {4*t_per})

* Inverter for S -> s_b
Mps_inv s_b s vdd vdd CMOSP W={wp} L={l_ch}
Mns_inv s_b s gnd gnd CMOSN W={wn} L={l_ch}

* Sub-block: Inverted MUX out_b = ~(A*s_b + B*s)
Mp1 mid_p1 a   vdd    vdd CMOSP W={wp} L={l_ch}
Mp2 out_b  s   mid_p1 vdd CMOSP W={wp} L={l_ch}
Mp3 mid_p2 b   vdd    vdd CMOSP W={wp} L={l_ch}
Mp4 out_b  s_b mid_p2 vdd CMOSP W={wp} L={l_ch}

Mn1 out_b  a   mid_n1 gnd CMOSN W={wn} L={l_ch}
Mn2 mid_n1 s_b gnd    gnd CMOSN W={wn} L={l_ch}
Mn3 out_b  b   mid_n2 gnd CMOSN W={wn} L={l_ch}
Mn4 mid_n2 s   gnd    gnd CMOSN W={wn} L={l_ch}

* Output buffer (inverter) out_b -> out
Mpo out out_b vdd vdd CMOSP W={wp} L={l_ch}
Mno out out_b gnd gnd CMOSN W={wn} L={l_ch}

* Load capacitance
Cload out 0 {c_load}

* Transient Analysis
.TRAN 10ps {8*t_per} 0 10ps

* Measurements
.MEAS TRAN p_avg AVG -V(vdd)*I(Vdd) FROM {t_per} TO {7*t_per}
.MEAS TRAN t_phl TRIG V(a) VAL={supply_voltage*0.5} TD=45n FALL=1 TARG V(out) VAL={supply_voltage*0.5} TD=45n FALL=1
.MEAS TRAN t_plh TRIG V(a) VAL={supply_voltage*0.5} TD=45n RISE=1 TARG V(out) VAL={supply_voltage*0.5} TD=45n RISE=1
.MEAS TRAN t_pd  PARAM (t_phl+t_plh)/2
.MEAS TRAN pdp   PARAM p_avg*t_pd

.BACKANNO
.END
