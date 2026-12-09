amat_neuron
###########

amat_neuron - Non-resetting leaky integrate-and-fire neuron with exponential PSCs and a multi-timescale adaptive threshold augmented with a voltage-dependency term


Description
+++++++++++

The AMAT model extends the MAT model by adding a voltage-dependent term to the adaptive threshold, as proposed by Yamauchi, Kim & Shinomoto (2011). The threshold is now the sum of three components on top of the resting value :math:`\omega`:

  1. V_th_alpha_1, V_th_alpha_2: the original two-timescale spike-history adaptation terms, unchanged from mat2_psc_exp. Each own spike adds alpha_1/alpha_2 and the terms decay with time constants tau_1/tau_2.

  2. V_th_v: a new term driven continuously by dV/dt (NOT by spikes). It is the convolution of dV/dt with an alpha-function kernel :math:`K(s) = s \cdot exp(-s / tau_V)`, scaled by :math:`\beta`. This convolution is implemented exactly as a pair of coupled linear ODEs (V_th_v, V_th_v_aux), derived via the Laplace-transform/alpha-kernel decomposition described in Yamauchi et al. (2011).

The sign of :math:`\beta` determines the qualitative effect of the voltage-dependent term [4]_:

- :math:`\beta = 0`: V_th_v stays at 0, and the model is identical to the original mat2_psc_exp.
- :math:`\beta < 0`: phasic, latency and rebound-type behaviour.
- :math:`\beta > 0`: resonator, subthreshold-oscillation and inhibition-induced firing behaviour.

References
++++++++++

.. [1] Rotter S and Diesmann M (1999). Exact simulation of time-invariant linear systems with applications to neuronal modeling. Biological Cybernetics 81:381-402. DOI: https://doi.org/10.1007/s004220050570

.. [2] Diesmann M, Gewaltig M-O, Rotter S, Aertsen A (2001). State space analysis of synchronous spiking in cortical neural networks. Neurocomputing 38-40:565-571. DOI:https://doi.org/10.1016/S0925-2312(01)00409-X

.. [3] Kobayashi R, Tsubo Y and Shinomoto S (2009). Made-to-order spiking neuron model equipped with a multi-timescale adaptive threshold. Frontiers in Computational Neuroscience 3:9.DOI: https://doi.org/10.3389/neuro.10.009.2009

.. [4] Yamauchi S, Kim H and Shinomoto S (2011). Elemental spiking neuron model for reproducing diverse firing patterns and predicting precise firing times. Frontiers in Computational Neuroscience 5:42. DOI: https://doi.org/10.3389/fncom.2011.00042

Copyright statement
+++++++++++++++++++

This file is part of NEST.

Copyright (C) 2004 The NEST Initiative

NEST is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 2 of the License, or
(at your option) any later version.

NEST is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with NEST.  If not, see <http://www.gnu.org/licenses/>.


Parameters
++++++++++
.. csv-table::
    :header: "Name", "Physical unit", "Default value", "Description"
    :widths: auto

    
    "tau_m", "ms", "10 ms", "Membrane time constant"    
    "C_m", "pF", "200 pF", "Capacitance of the membrane"    
    "refr_T", "ms", "2 ms", "Duration of absolute refractory period"    
    "E_L", "mV", "-70 mV", "Resting potential"    
    "tau_syn_exc", "ms", "1 ms", "Time constant of postsynaptic excitatory currents"    
    "tau_syn_inh", "ms", "3 ms", "Time constant of postsynaptic inhibitory currents"    
    "tau_1", "ms", "10 ms", "Decay time constant of short-timescale adaptive threshold (V_th_alpha_1)"    
    "tau_2", "ms", "200 ms", "Decay time constant of long-timescale adaptive threshold (V_th_alpha_2)"    
    "alpha_1", "mV", "10 mV", "Amplitude of short time threshold adaptation (amount V_th_alpha_1 jumps by on each own spike) [3]"    
    "alpha_2", "mV", "0 mV", "Amplitude of long time threshold adaptation (amount V_th_alpha_2 jumps by on each own spike) [4]"    
    "omega", "mV", "-65 mV", "Resting spike threshold (absolute, not relative to E_L)"    
    "tau_v", "ms", "5 ms", "Timescale of the voltage-dependency kernel :math:`K(s) = s*exp(-s/tau_V)` [4]"    
    "beta", "1 / ms", "1 ms**-1", "Strength and sign of the voltage dependency of the threshold [4]"    
    "I_e", "pA", "0 pA", "constant external input current"



State variables
+++++++++++++++

.. csv-table::
    :header: "Name", "Physical unit", "Default value", "Description"
    :widths: auto

    
    "V_th_alpha_1", "mV", "0 mV", "Short-timescale component of the spike-history threshold, theta_1(t) in the paper."    
    "V_th_alpha_2", "mV", "0 mV", "Long-timescale component of the spike-history threshold, theta_2(t) in the paper."    
    "V_th_v", "mV", "0 mV", "Voltage-dependent threshold component, theta_V(t) in the paper. Driven continuously by dV/dt, never jumps at a spike."    
    "V_th_v_aux", "mV / ms", "0 mV/ms", "Auxiliary variable :math:`w = dV_th_v/dt + V_th_v/tau_V`. Needed because the alpha-kernel convolution defining V_th_v is mathematically a *second*-order ODE; introducing w splits it into two coupled *first*-order ODEs, which is what the simulator can actually integrate."    
    "V_m", "mV", "E_L", "Membrane potential, absolute (not relative to E_L). Not reset on spike -- only the threshold moves."    
    "refr_t", "ms", "0 ms", "Countdown timer for the absolute refractory period. Counts down from refr_T to 0 after each spike."




Equations
+++++++++



.. math::
   \frac{ dV_{th,\alpha,1} } { dt }= \frac{ -V_{th,\alpha,1} } { \tau_{1} }

.. math::
   \frac{ dV_{th,\alpha,2} } { dt }= \frac{ -V_{th,\alpha,2} } { \tau_{2} }

.. math::
   \frac{ dV_{m} } { dt }= (\frac{ -(V_{m} - E_{L}) } { \tau_{m} } + \frac 1 { C_{m} } \left( { ((((unit_{psc} \cdot I_{kernel,exc,,X,,exc,spikes})) + ((-unit_{psc} \cdot I_{kernel,inh,,X,,inh,spikes}))) + I_{e} + I_{stim}) } \right) )

.. math::
   \frac{ dV_{th,v,aux} } { dt }= \frac{ -V_{th,v,aux} } { \tau_{v} } + \beta \cdot (\frac{ -(V_{m} - E_{L}) } { \tau_{m} } + \frac 1 { C_{m} } \left( { ((((unit_{psc} \cdot I_{kernel,exc,,X,,exc,spikes})) + ((-unit_{psc} \cdot I_{kernel,inh,,X,,inh,spikes}))) + I_{e} + I_{stim}) } \right) )

.. math::
   \frac{ dV_{th,v} } { dt }= \frac{ -V_{th,v} } { \tau_{v} } + V_{th,v,aux}

.. math::
   \frac{ drefr_{t} } { dt }= -1



Source code
+++++++++++

The model source code can be found in the NESTML models repository here: `amat_neuron <https://github.com/nest/nestml/tree/main/models/neurons/amat_neuron.nestml>`_.

.. include:: amat_neuron_characterisation.rst


.. footer::

   Generated at 2026-12-09 15:42:33.472479