SpiNNaker2 target
-----------------

*NESTML features supported:* :doc:`neurons </nestml_language/neurons_in_nestml>`

Introduction
~~~~~~~~~~~~

SpiNNaker2 is a neuromorphic computing platform consisting of chips with many ARM processing elements (PEs), each of which simulates a group of neurons in real time. NESTML generates code for SpiNNaker2 that runs on top of the py-spinnaker2 software stack.

NESTML code generation support for SpiNNaker2 currently covers neuron models (not synapse models). Linear dynamics are solved exactly using propagators; ODEs that cannot be solved analytically are integrated with a fixed-timestep fourth-order Runge-Kutta (default) or forward Euler method.

Please see the tests in https://github.com/nest/nestml/tree/main/tests/spinnaker2_tests for usage examples.


Generating code
~~~~~~~~~~~~~~~

.. code-block:: python

   from pynestml.frontend.pynestml_frontend import generate_spinnaker2_target

   generate_spinnaker2_target(input_path="models/neurons/iaf_psc_exp_neuron.nestml",
                              target_path="spinnaker2_target",
                              suffix="_nestml")

For each neuron model, the following is generated into the target directory:

- ``<model_name>/``: a py-spinnaker2 C application, consisting of ``CMakeLists.txt``, ``neuron_model_impl.h``, ``neuron_model_impl.c`` and ``neuron_impl_nestml.h``. The application reuses the shared ``neuron.c`` and ``c_main.c`` of py-spinnaker2 (in ``spiking_neuron_models/shared``), but replaces the standard neuron implementation with a NESTML-specific one (selected through ``NEURON_IMPL_H`` in ``CMakeLists.txt``). This way, the ``onCondition`` block of the NESTML model decides when the neuron spikes and records the spike itself, instead of py-spinnaker2's threshold types being used.
- ``<model_name>.py``: a Python module that contains the py-spinnaker2 application class for the model, which describes the memory layout, the parameters and their default values, and the recordable state variables. The module also contains a ``register()`` function, which makes the model known to py-spinnaker2.

No build step is performed by NESTML. py-spinnaker2 supports applications that live outside its own source tree (through ``EXTRA_APP_DIRS``), and compiles the generated C sources when a network that contains the model is run (``Hardware.run()``).


Running a simulation
~~~~~~~~~~~~~~~~~~~~

Add the target directory to the Python path, import the generated module and call its ``register()`` function. The model can then be used like any other py-spinnaker2 neuron model:

.. code-block:: python

   import sys
   sys.path.append("spinnaker2_target")

   import iaf_psc_exp_neuron_nestml
   iaf_psc_exp_neuron_nestml.register()

   from spinnaker2 import hardware, snn

   stim = snn.Population(size=1, neuron_model="spike_list", params={0: [10, 20, 30]}, name="stim")
   pop = snn.Population(size=1,
                        neuron_model="iaf_psc_exp_neuron_nestml",
                        params={"I_e": 200.},
                        name="pop",
                        record=["spikes", "v", "I_syn_exc"])
   proj = snn.Projection(pre=stim, post=pop, connections=[[0, 0, 500, 1]])    # [pre, post, weight, delay]

   net = snn.Network("my_network")
   net.add(stim, pop, proj)

   hw = hardware.SpiNNaker2Chip(eth_ip="192.168.1.17")
   hw.run(net, 100)    # number of timesteps

   spikes = pop.get_spikes()
   V_m = pop.get_voltages()
   I_syn_exc = pop.get_variable("I_syn_exc")

Parameters are passed by their NESTML name.

The initial values of state variables are computed on the chip from their declaring expressions in the model, so they follow the parameters (for example, ``V_m mV = E_L`` initialises ``V_m`` to the value of ``E_L`` that was passed for the population).


How the generated code works
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- **Order of operations.** In each timestep, each neuron runs its ``update`` block(s), then its ``onReceive`` block(s) (if spikes arrived in this timestep), then its ``onCondition`` block(s). This is the same order as for the NEST target.
- **ODE solvers.** Linear ODEs are solved exactly using propagators. Non-linear ODEs (for example, those of the Izhikevich model) are integrated with a fixed-step fourth-order Runge-Kutta (default) or forward Euler method, optionally with several solver steps per timestep (see the ``numeric_solver_substeps`` option).
- **Single precision.** The PEs only have a single-precision floating point unit; double-precision arithmetic would be emulated in software, which is very slow. All arithmetic in the generated code is therefore done in single precision (``float``): floating point literals have an ``f`` suffix, and mathematical functions are mapped onto their single-precision variants (``expf()``, ``fmaxf()``, and so on).
- **Recording.** Every state variable can be recorded by its NESTML name (for instance, ``record=["I_syn_exc"]`` and ``Population.get_variable("I_syn_exc")``). Each recordable state variable has its own memory region, appended after the standard regions of py-spinnaker2. The membrane potential (see the ``membrane_potential_variable`` option) can additionally be recorded as ``"v"`` (``Population.get_voltages()``); in the C code, it shares its memory with the ``V_membrane`` field that the shared neuron code of py-spinnaker2 uses for recording. Appending ``"_last"`` to the name (for example, ``"v_last"``) records only the value in the last timestep.
- **Timing of recordings.** A spike that is emitted in timestep *k* is recorded with time *k*. Recorded state variables in timestep *k* hold the values after the update of timestep *k*.
- **Timestep.** The duration of one timestep in model time (``resolution()`` in NESTML) is 1 ms by default. It is passed to the chip as part of the global parameters, and can be changed with the ``timestep`` code generator option, or after code generation by setting the ``resolution`` attribute of the generated application class. Note that this is independent of how fast the simulation runs in wall-clock time, which is set by the ``sys_tick_in_s`` argument of ``Hardware.run()``.


Limitations
~~~~~~~~~~~

- **Spike input.** On SpiNNaker2, the weights of all spikes that arrive at a neuron in the same timestep are accumulated, separately for excitatory (positive weight) and inhibitory (negative weight) synapses. The model can have at most one spike input port. Its value, and the return value of ``get_weight()``, is the sum of the weights of all spikes that arrived in the current timestep (excitatory minus inhibitory). An ``onReceive`` block is therefore executed at most once per timestep. For models in which the effect of incoming spikes is linear in the weight (as is the case for most models), this is equivalent to processing the spikes one by one.
- **Weights** are stored in the synaptic words as unsigned integers. With the default settings (32-bit synaptic words, 256 neurons per core, 3 delay bits), 20 bits are available for the weight.
- **Continuous-time input ports** are not connected on SpiNNaker2, and always read zero. Use a parameter (such as ``I_e``) for a constant input current.
- **Not supported (yet):** synapse models, vectors, delay differential equations, user-defined functions, ``random_poisson()``, and more than one spike input port.


Code generator options
~~~~~~~~~~~~~~~~~~~~~~

- **membrane_potential_variable**: Name of the state variable that is recorded as ``"v"`` (default: ``"V_m"``).
- **timestep**: Default duration of one timestep in model time, in ms (default: 1.0).
- **numeric_solver**: ``"rk4"`` (default) or ``"forward_euler"``; used for ODEs that cannot be solved analytically.
- **numeric_solver_substeps**: Number of numeric solver steps per timestep (default: 1). Increase this for stiff dynamics.
- **max_neurons_per_core**: Maximum number of neurons simulated on one PE (default: 256).
- **synapse_delay_bits**: Number of bits in the synaptic word that encode the delay (default: 3).
- **error_log_address**, **data_specs_address**: Addresses in the memory of the PE where the error log and data specification start. By default, these are computed from the size of the state of one neuron (see :ref:`spinnaker2-troubleshooting`).
- **solver**, **preserve_expressions**, **simplify_expression**: Options for ODE-toolbox, see :doc:`NEST target </running/running_nest>`.


.. _spinnaker2-troubleshooting:

Troubleshooting
~~~~~~~~~~~~~~~

- **Build fails because sections overlap.** The default values of ``ERROR_LOG_ADDRESS`` and ``DATA_SPECS_ADDRESS`` are an estimate, scaled up from those of the hand-written Izhikevich application in py-spinnaker2 according to the size of the state of one neuron. If linking the generated application fails because memory sections overlap, increase the ``error_log_address`` code generator option, or decrease ``max_neurons_per_core``.
- **Inaccurate dynamics with the numeric solver.** With a fixed timestep of 1 ms, the Runge-Kutta solver overshoots during fast transients, such as the upstroke of a spike in the Izhikevich model. Spikes are still detected, but quantities that are integrated during the upstroke (such as the recovery variable ``U_m``) can deviate from a solution with an adaptive solver, as used by the NEST target. If more accuracy is needed, increase ``numeric_solver_substeps``.


Running the tests
~~~~~~~~~~~~~~~~~

The tests in ``tests/spinnaker2_tests`` come in three levels. Each level is skipped automatically if its requirements are not met:

1. **Checks on the generated code** (requires NESTML and py-spinnaker2). These check that the order of the parameters in the C struct matches the ``default_params`` of the Python application class, that the order of the recording flags in the global parameters matches the order of the extra recording regions, that the default parameter values are correct, that no double-precision arithmetic is generated, and that the ODE right-hand side function of the Izhikevich model reads the state from the state vector of the numeric solver.
2. **Compilation** of the generated application through py-spinnaker2 (additionally requires the ARM GCC toolchain, ``arm-none-eabi-gcc``, to be on the path).
3. **Simulations on SpiNNaker2 hardware** (additionally requires the environment variable ``SPINNAKER2_ETH_IP`` to be set to the IP address of a SpiNNaker2 board):

   - iaf_psc_exp: spike times and membrane potential with a constant input current, compared to an exact double-precision reference implementation;
   - iaf_psc_exp: synaptic currents and postsynaptic potentials, compared to the exact solution;
   - Izhikevich: no spikes at rest, firing rate increasing with input current, and reset of ``V_m`` to ``c`` after each spike;
   - Izhikevich: an incoming spike changes ``V_m`` by exactly the weight.

.. code-block:: bash

   export SPINNAKER2_ETH_IP=192.168.1.17    # optional, for the simulation tests
   python3 -m pytest tests/spinnaker2_tests
