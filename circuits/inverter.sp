* CMOS Inverter Circuit for 180nm Power & Delay Characterization
.INCLUDE "generic180.mod"

.PARAM supply_voltage=1.8
.PARAM wn=0.5u
.PARAM wp=1.0u
.PARAM l_ch=0.18u
.PARAM c_load=15fF
.PARAM f_clk=50Meg
.PARAM t_per={1/f_clk}
.PARAM t_pw={t_per*0.5}
.PARAM t_rf=50ps

* Power supplies
Vdd vdd 0 DC {supply_voltage}
Vss gnd 0 DC 0

* Input pulse stimulus
Vin in 0 PULSE(0 {supply_voltage} 1n {t_rf} {t_rf} {t_pw} {t_per})

* CMOS Inverter Transistors
MP1 out in vdd vdd CMOSP W={wp} L={l_ch}
MN1 out in gnd gnd CMOSN W={wn} L={l_ch}

* Load capacitance
Cload out 0 {c_load}

* Transient Analysis
.TRAN 10ps {4*t_per} 0 10ps

* Measurements
.MEAS TRAN p_avg AVG -V(vdd)*I(Vdd) FROM {t_per} TO {3*t_per}
.MEAS TRAN t_phl TRIG V(in)  VAL={supply_voltage*0.5} RISE=2 TARG V(out) VAL={supply_voltage*0.5} FALL=2
.MEAS TRAN t_plh TRIG V(in)  VAL={supply_voltage*0.5} FALL=2 TARG V(out) VAL={supply_voltage*0.5} RISE=2
.MEAS TRAN t_pd  PARAM (t_phl+t_plh)/2
.MEAS TRAN pdp   PARAM p_avg*t_pd

.BACKANNO
.END
