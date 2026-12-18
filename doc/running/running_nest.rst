NEST Simulator target
=====================

*NESTML features supported:* :doc:`neurons </nestml_language/neurons_in_nestml>`, :doc:`synapses </nestml_language/synapses_in_nestml>`, :ref:`vectors <Vectors>`, :ref:`delay differential equations <Delay Differential Equations>`, :ref:`guards <Guards>`

Generates code for NEST Simulator. For a list of supported versions and NEST installation instructions, see :ref:`Compatibility with different versions of NEST <nest_versions_compatibility>`.

After NESTML completes, the NEST extension module (by default called ``"nestmlmodule"``) can either be statically linked into NEST (see `Writing an extension module <https://nest-extension-module.readthedocs.io/>`_), or loaded dynamically using the ``Install`` API call in Python.

.. note::

   Several code generator options are available; for an overview see :class:`pynestml.codegeneration.nest_code_generator.NESTCodeGenerator`.


NEST workflow example
---------------------

A typical script for the NEST Simulator target could look like the following. First, import the function:

.. code-block:: python

   from pynestml.frontend.pynestml_frontend import generate_target

   generate_target(input_path="/home/nest/work/pynestml/models",
                   target_platform="NEST",
                   target_path="/tmp/nestml_target")

We can also use a shorthand function for each supported target platform (here, NEST):

.. code-block:: python

   from pynestml.frontend.pynestml_frontend import generate_nest_target

   generate_nest_target(input_path="/home/nest/work/pynestml/models",
                        target_path="/tmp/nestml_target")

To dynamically load a module with ``module_name`` equal to ``nestmlmodule`` (the default) in PyNEST can be done as follows:

.. code-block:: python

   nest.Install("nestmlmodule")

The NESTML models are then available for instantiation, for example as:

.. code-block:: python

   pre, post = nest.Create("neuron_nestml", 2)
   nest.Connect(pre, post, "one_to_one", syn_spec={"synapse_model": "synapse_nestml"})

For more details on how to generate code for synaptic plasticity models, please refer to the section :ref:`Generating code for plastic synapses <Generating code for plastic synapses>`.


Simulation loop
---------------

Note that NEST Simulator uses a hybrid integration strategy [Hanuschkin2010]_; see :numref:`fig_integration_order`, panel A for a graphical depiction.

At the start of a timestep, the value is the one "just before" the update due to incoming spikes. Then, the code is run corresponding to the NESTML ``update`` block, which makes appropriate calls to integrate the necessary ODEs. After that, incoming spikes are processed, that is, the code corresponding to ``onReceive`` blocks is run and the values of variables corresponding to convolutions are updated.


Event-based updating of synapses
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The synapse is allowed to contain an ``update`` block. Statements in the ``update`` block are executed whenever the internal state of the synapse is updated from one timepoint to the next; these updates are typically triggered by incoming spikes. The NESTML ``timestep()`` function will return the time that has elapsed since the last event was handled.

Synapses can have ODEs with linear and non-linear dynamics. In the case of linear dynamics, the ODEs are solved with the propagators provided by the ODE-toolbox; for non-linear dynamics, the ODEs are solved using a fourth order Runge-Kutta solver with adaptive timestep provided by `GSL <https://www.gnu.org/software/gsl/doc/html/ode-initval.html>`_. Tolerance values can be specified at runtime as parameters of the model instance.

.. code-block:: python

   neurons = nest.Create(neuron_model, 2)
   syn_spec = {"synapse_model": synapse_model, "gsl_abs_error_tol": 1E-12, "gsl_rel_error_tol": 1E-12}
   nest.Connect(neurons[0], neurons[1], syn_spec=syn_spec)

If ODE-toolbox is not successful in finding the propagator solver to a system of ODEs that is, however, solvable, the propagators may be entered "by hand" in the ``update`` block of the model. This block may contain any series of statements to update the state of the system from the current timestep to the next, for example, multiplications of state variables by the propagators.


Precise spike timing
~~~~~~~~~~~~~~~~~~~~

By default, neurons handle spikes on the grid of simulation timesteps: incoming spikes are processed at the end of the timestep in which they arrive, and outgoing spikes are emitted at the end of the timestep in which the threshold condition became true. Alternatively, neurons can be generated that handle spikes at their precise times, like the NEST Simulator models whose names end in ``_ps`` (such as ``iaf_psc_exp_ps``) [Morrison2007]_ [Hanuschkin2010]_. Set the ``precise_spike_timing`` code generator option to ``True`` for all neurons, or to a list of neuron model names:

.. code-block:: python

   generate_nest_target(input_path=["models/neurons/iaf_psc_exp_neuron.nestml", "models/neurons/amat_neuron.nestml"],
                        codegen_opts={"precise_spike_timing": ["iaf_psc_exp_neuron", "amat_neuron"]})

Neurons with precise spike timing and neurons with spikes on the grid can be generated into the same extension module. A neuron with precise spike timing tells NEST Simulator that it is "off-grid" (``is_off_grid()``), so that NEST switches to communicating spikes together with their offset within the timestep. Precise neurons can receive spikes from any source (such as ``spike_generator`` with ``precise_times=True``, ``poisson_generator_ps``, or other precise neurons); spikes from neurons on the grid arrive at the end of a timestep.

**How it works**

Within each timestep, the ODEs are integrated from "stop" to "stop". A stop is the next of:

- an incoming spike, at its precise time;
- the expiry of a timer variable (see below), such as the end of the refractory period;
- the end of the timestep.

For each interval between stops:

1. The propagators of the analytic solver are recomputed for the length of the interval, and the ``update`` block of the model is run, integrating the ODEs over the interval. The NESTML ``timestep()`` function returns the length of the interval.
2. The conditions of the ``onCondition`` blocks are checked at the end of the interval. If a condition became true during the interval (that is, it was false at the start and is true at the end), the time at which this happened is located by bisection, to a precision of :math:`10^{-14}` ms. The state is integrated up to that time, the ``onCondition`` block is run, and any spike emitted there carries the precise time (as an offset within the timestep). The remaining stops are then planned again from that time, as the ``onCondition`` block may have changed the state, for instance by starting a refractory period.
3. At an incoming spike, the ``onReceive`` block of the port is run, and the variables of convolutions with kernels are updated. At the expiry of a timer, the timer is set to exactly zero. In both cases, the ``onCondition`` blocks are then checked again, so that a neuron can fire at the exact time of an incoming spike or at the exact end of its refractory period.

Continuous-time input ports (such as currents from a ``step_current_generator``) are constant within each timestep, as for neurons on the grid.

**Timer variables**

A timer variable is a state variable defined by an ODE with a negative, constant right-hand side, such as ``refr_t' = -1``. Its value decreases linearly in time, so the time at which it reaches zero is known in advance and can be used as a stop. Timer variables are recognised automatically from the output of ODE-toolbox: after substituting the propagators, the update expression of the variable has the form :math:`x + c\,h`, with :math:`c` a negative number. The names of the variables that were recognised are printed during code generation (at logging level ``INFO``). As the timer is integrated over many intervals of different lengths, its value at the expiry time can be off from zero by a round-off error; it is therefore set to exactly zero at the expiry, so that conditions such as ``refr_t > 0 ms`` and ``refr_t <= 0 ms`` change at the precise time. This means that refractoriness ends at its precise time also if the duration of the refractory period is not a multiple of the simulation resolution.

**Propagators**

Only the internals that depend on the timestep ``__h`` (directly, or via other internals) are recomputed for each interval: the propagators, and the helper expressions of common subexpression elimination (CSE) that depend on ``__h``. Helper expressions that do not depend on ``__h`` (such as ``1 / tau_m``) are computed only once, when parameters change. The propagators are only recomputed when the length of the interval changes; in timesteps without incoming spikes or timer expiries, the interval is the full timestep, and the propagators of the previous timestep are reused. With precise spike timing, the propagators are therefore evaluated once for each incoming spike, rather than once per simulation, which makes the cost of evaluating them relevant for the overall runtime. Locating a threshold crossing by bisection takes about 45 evaluations of the propagators for each emitted spike.

**Requirements**

The model has to satisfy the following requirements; violations are reported as errors during code generation.

- All ODEs have to be solvable by the analytic solver (propagators); models requiring a numeric solver are not supported, and neither are propagators that depend on state variables.
- The functions ``resolution()`` and ``steps()`` refer to the grid of simulation timesteps, and cannot be used. Instead of counting the number of timesteps for refractoriness, use a timer variable:

  .. code-block:: nestml

     equations:
         refr_t' = -1    # refractoriness is implemented as an ODE, representing a timer counting back down to zero

     update:
         if refr_t > 0 ms:
             integrate_odes(I_syn_exc, I_syn_inh, refr_t)
         else:
             integrate_odes(I_syn_exc, I_syn_inh, V_m)

     onCondition(refr_t <= 0 ms and V_m >= V_th):
         refr_t = refr_T    # start of the refractory period
         V_m = V_reset
         emit_spike()

- As the ``update`` block is run several times per timestep (once for each interval between stops, and repeatedly for the same interval when locating the time at which an ``onCondition`` becomes true), it should only integrate the ODEs and make decisions based on the state of the neuron. It cannot emit spikes (do this in an ``onCondition`` block) or draw random numbers.
- Spiking input ports have to be handled by ``onReceive`` blocks or convolutions with kernels; spiking input ports that appear directly in ODEs (or in convolutions with delta kernels), and vector (multisynapse) spiking input ports, are not supported.
- Delay variables, gap junctions and neuron-synapse co-generation are not supported.

**Limitations**

- The conditions of the ``onCondition`` blocks are only checked at the end of each interval between stops. If a condition becomes true and then false again within a single interval, the crossing is missed. This limitation is shared with the NEST Simulator models ``iaf_psc_exp_ps`` and ``iaf_psc_alpha_ps``.
- A neuron whose initial state satisfies an ``onCondition`` (for instance, a membrane potential above threshold) fires at the end of the first interval, rather than exactly at the start of the simulation.
- The propagators generated by ODE-toolbox are expressed in terms of ``exp()`` (for instance, as a difference of two exponentials), rather than ``expm1()``. For very short intervals, which occur when incoming spikes arrive close together in time, this causes some loss of relative precision in the propagators, as differences of nearly equal numbers are taken. In practice, the effect on spike times is small (see below).

Apart from these limitations and small numerical errors, the spike times do not depend on the simulation resolution, as long as the input is the same.

**Validation**

The tests in ``tests/nest_tests/test_precise_spike_timing.py`` compare ``iaf_psc_exp_neuron`` with precise spike timing to the NEST Simulator model ``iaf_psc_exp_ps``, for random input (including simultaneous spikes and spikes on the grid), step current input, and in a network in which the NESTML neurons send precise spikes; spike times agree to about :math:`10^{-11}` ms, and membrane potentials to about :math:`10^{-11}` mV, at resolutions from 1 ms to 0.01 ms. NEST Simulator does not contain a precise version of ``amat_neuron``; this model is compared to an independent reference implementation in Python (which integrates the ODEs exactly using the matrix exponential, and locates threshold crossings with Brent's method), with spike times agreeing to about :math:`10^{-11}` ms. Furthermore, the tests check the firing of both models for constant input against analytically known spike times (including refractory periods that are not a multiple of the resolution), and check that spike times are independent of the simulation resolution.


Setting and retrieving model properties
---------------------------------------

All variables in the ``state`` and ``parameters`` blocks are added to the status dictionary of the neuron. Note that the numerical values given in the NESTML models are defaults, and can be overridden when constructing the network, or even between different simulation runs.

Values can be set using the PyNEST API call ``node_collection.<variable> = <value>`` where ``<variable>`` is the name of the corresponding NESTML variable. Values can be read using the PyNEST API call ``node_collection.<variable>``. This will return the value of the corresponding NESTML variable.


Recording values with devices
-----------------------------

All values in the ``state`` block are recordable by a ``multimeter`` in NEST.


Solver selection
----------------

Currently, there is support for GSL, forward Euler, and exact integration. ODEs that can be solved analytically are integrated to machine precision from one timestep to the next. To allow more precise values for analytically solvable ODEs *within* a timestep, the same ODEs are evaluated numerically by the GSL solver. In this way, the long-term dynamics obeys the "exact" equations, while the short-term (within one timestep) dynamics is evaluated to the precision of the numerical integrator.

In the case that the model is solved with the GSL integrator, desired absolute error of an integration step can be adjusted with the ``gsl_error_tol`` parameter in a ``SetStatus`` call. The default value of ``gsl_error_tol`` is ``1e-3``.


Data types
----------

- The NESTML data type ``real`` will be rendered as ``double``.
- The NESTML data type ``integer`` will be rendered as ``long``.


Manually building the extension module
--------------------------------------

Sometimes it can be convenient to directly edit the generated code. To manually build and install the NEST extension module, go into the target directory and run:

.. code-block:: bash

   cmake -Dwith-nest=<nest_install_dir>/bin/nest-config .
   make all
   make install

where ``<nest_install_dir>`` is the installation directory of NEST (e.g. ``/home/nest/work/nest-install``).


Gap junctions (electrical synapses)
-----------------------------------

Each neuron model can be endowed with gap junctions. The model does not need to be (necessarily) modified itself, but additional flags are passed during code generation that identify which model variables correspond to the membrane potential and the gap junction current. For instance, the code generator options can look as follows:

.. code-block:: python

   "gap_junctions": {
       "enable": True,
       "membrane_potential_variable": "V_m",
       "gap_current_port": "I_gap"
   }

For a full example, please see `test_gap_junction.py <https://github.com/nest/nestml/blob/main/tests/nest_tests/test_gap_junction.py>`_.


Multiple spiking input ports in NEST
------------------------------------

See :ref:`Multiple input ports` to specify multiple spiking input ports in a neuron.

After generating and building the model code, a ``receptor_types`` entry is available in the status dictionary, which maps spike port names to numeric port indices in NEST. The receptor type can then be selected in NEST during `connection setup <https://nest-simulator.readthedocs.io/en/latest/synapses/connection_management.html#receptor-types>`_:

.. code-block:: python

   neuron = nest.Create("iaf_psc_exp_multisynapse_neuron_nestml")

   receptor_types = nest.GetStatus(neuron, "receptor_types")[0]

   sg = nest.Create("spike_generator", params={"spike_times": [20., 80.]})
   nest.Connect(sg, neuron, syn_spec={"receptor_type" : receptor_types["SPIKES_1"], "weight": 1000.})

   sg2 = nest.Create("spike_generator", params={"spike_times": [40., 60.]})
   nest.Connect(sg2, neuron, syn_spec={"receptor_type" : receptor_types["SPIKES_2"], "weight": 1000.})

   sg3 = nest.Create("spike_generator", params={"spike_times": [30., 70.]})
   nest.Connect(sg3, neuron, syn_spec={"receptor_type" : receptor_types["SPIKES_3"], "weight": 500.})

Note that in multisynapse neurons, spiking receptor ports are numbered starting from 1.

We furthermore wish to record the synaptic currents ``I_kernel1``, ``I_kernel2`` and ``I_kernel3``. During code generation, one buffer is created for each combination of (kernel, spike input port) that appears in convolution statements. These buffers are named by joining together the name of the kernel with the name of the spike buffer using (by default) the string "__X__". The variables to be recorded are thus named as follows:

.. code-block:: python

   mm = nest.Create('multimeter', params={'record_from': ['I_kernel1__X__spikes_1',
                                                          'I_kernel2__X__spikes_2',
                                                          'I_kernel3__X__spikes_3'],
                                          'interval': .1})
   nest.Connect(mm, neuron)

The output shows the currents for each synapse (three bottom rows) and the net effect on the membrane potential (top row):

.. figure:: https://raw.githubusercontent.com/nest/nestml/main/doc/fig/nestml-multisynapse-example.png
   :alt: NESTML multisynapse example waveform traces

For a full example, please see `iaf_psc_exp_multisynapse.nestml <https://github.com/nest/nestml/blob/main/tests/nest_tests/resources/iaf_psc_exp_multisynapse.nestml>`_ for the full model and ``test_multisynapse`` in `tests/nest_tests/nest_multisynapse_test.py <https://github.com/nest/nestml/blob/main/tests/nest_tests/nest_multisynapse_test.py>`_ for the corresponding test harness that produced the figure above.


Multiple spiking input ports with vectors in NEST
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

See :ref:`Multiple input ports with vectors` for an example with input ports defined as vectors.

Each connection in NEST is denoted by a receiver port or ``rport`` number which is an integer that starts with 0. All default connections in NEST have the ``rport`` 0.

During the code generation for NEST, NESTML maintains an internal mapping between NEST ``rports`` and NESTML input ports. A list of port names defined in a model and their corresponding ``rport`` numbers can be queried from the status dictionary using the NEST API. For neurons with multiple input ports, the ``receptor_type`` values in the ``nest.Connect()`` call start from 1 as the default ``receptor_type`` 0 is excluded to avoid any accidental connections.

For the example mentioned :ref:`here <Multiple input ports with vectors>`, the ``receptor_types`` can be queried as shown below:

.. code-block:: python

   neuron = nest.Create("multi_synapse_vectors")
   receptor_types = nest.GetStatus(neuron, "receptor_types")

The name of the receptors of the input ports are denoted by suffixing the string ``__VEC_IDX__`` and the vector index (an integer) to the port name. For instance, the receptor name for ``foo[0]`` would be ``FOO__VEC_IDX__0``.

The above code querying for ``receptor_types`` gives a list of port names and NEST ``rport`` numbers as shown below:

.. list-table::
   :header-rows: 1

   * - Input port name
     - NEST ``rport``
   * - AMPA_spikes
     - 1
   * - GABA_spikes
     - 1
   * - NMDA_spikes
     - 2
   * - FOO__VEC_IDX__0
     - 3
   * - FOO__VEC_IDX__1
     - 4
   * - EXC_SPIKES__VEC_IDX__0
     - 5
   * - EXC_SPIKES__VEC_IDX__1
     - 6
   * - EXC_SPIKES__VEC_IDX__2
     - 7
   * - INH_SPIKES__VEC_IDX__0
     - 5
   * - INH_SPIKES__VEC_IDX__1
     - 6
   * - INH_SPIKES__VEC_IDX__2
     - 7

For a full example, please see `iaf_psc_exp_multisynapse_vectors.nestml <https://github.com/nest/nestml/blob/main/tests/nest_tests/resources/iaf_psc_exp_multisynapse_vectors.nestml>`_ for the neuron model and ``test_multisynapse_with_vector_input_ports`` in `tests/nest_tests/nest_multisynapse_test.py <https://github.com/nest/nestml/blob/main/tests/nest_tests/nest_multisynapse_test.py>`_ for the corresponding test.

Multiple continuous input ports in NEST
---------------------------------------

See :ref:`Multiple input ports` to specify multiple continuous input ports in a neuron.

After generating and building the model code, a ``continuous_inputs`` entry is available in the status dictionary, which maps continuous port names to numeric port indices in NEST. The receptor type can then be selected in NEST during `connection setup <https://nest-simulator.readthedocs.io/en/latest/synapses/connection_management.html#receptor-types>`_:

.. code-block:: python

   continuous_inputs = nest.GetStatus(neuron, "continuous_inputs")[0]

   dc1 = nest.Create("dc_generator", params={"amplitude": 150.0})
   nest.Connect(dc1, neuron, syn_spec={'receptor_type': continuous_inputs["I_STIM1"]})

   dc2 = nest.Create("dc_generator", params={"amplitude": 225.0})
   nest.Connect(dc2, neuron, syn_spec={'receptor_type': continuous_inputs["I_STIM2"]})

Note that the receptor ports for continuous input ports are numbered starting from 0.


Generating code
---------------

Generating code for plastic synapses
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Synaptic and neuronal models should ideally be formulated independently of each other, so that each neuron can be combined with each synapse for maximum flexibility. When a synaptic plasticity rule (such as STDP) is formulated as a computational model, the plasticity rule is often expressed as a function of the timing of pre- and postsynaptic spikes, which are used in the dynamics of the weight update for that particular rule. Note that as each neuron is typically connected to hundreds or thousands of other neurons via synapses on its dendritic arbor, each of those synapses will observe the same postsynaptic spike times, and store and numerically integrate them in exactly the same way, causing a very large redundancy in memory and computation.

To prevent this redundancy, these values should only be stored and computed once; ideally in the instances of the neuron models, where the spike timings are readily available. To achieve this, NESTML has the capability to process a synapse model as a pair together with the (postsynaptic) neuron model that it will connect to when the network is instantiated in the simulation. A list of these (neuron, synapse) pairs can be provided as code generator options when invoking the NESTML toolchain to generate code. During code generation, state variables that depend only on postsynaptic spike timing are then automatically identified and moved from the NESTML synapse model into the neuron model by the toolchain. In the generated code, at the points where the respective variables are used by the synapse (for instance, where they are used in calculating the change in synaptic strength), the variable references are replaced by function calls into the postsynaptic neuron instance. All parameters that are only used by these postsynaptic dynamics (for instance, time constants) are also moved to reduce the memory requirements for the synapse. Detecting and moving the state, parameters, and dynamics (ODEs) from synapse to neuron is carried out fully autonomously. We refer to this feature as the "co-generation" of neuron and synapse. It enables flexibility and separation of concerns in the model formalisations without compromising on performance.

When NESTML is invoked to generate code for plastic synapses, the synapses that will be co-generated with the postsynaptic neuron can be specified as a list of dictionaries of the form :code:`{"neuron": "neuron_model_name", "synapses": {"synapse_model_name": ...}}`, for example:

.. code-block:: python

   generate_target(...,
                   codegen_opts={...,
                                 "neuron_synapse_pairs": [{"neuron": "iaf_psc_exp_neuron",
                                                           "synapses": {"stdp_synapse": {}}}]})


.. note::

   In NEST, synapses derive from the C++ class ``Connection``, whereas neurons derive from ``Node``. To make it clear to the code generator whether a given NESTML model is a neuron or synapse model, the code generator option ``synapse_models`` can be used. If the model name ends with the string ``"synapse"`` (for instance, ``"stdp_synapse"``), the model is automatically interpreted as a synapse.

Additionally, if the synapse requires it, specify the ``"post_ports"`` entry to connect the input port on the synapse with the right variable of the postsynaptic neuron:

.. code-block:: python

   generate_target(...,
                   codegen_opts={...,
                                 "neuron_synapse_pairs": [{"neuron": "iaf_psc_exp_neuron",
                                                           "synapses": {"stdp_synapse": {"post_ports": ["post_spikes"]}}}]})

This specifies that the neuron ``iaf_psc_exp`` has to be generated paired with the synapse ``stdp_synapse``, and that the (spiking) input port ``post_spikes`` in the synapse is to be connected to the postsynaptic partner.

Owing to the "co-generation" of neuron and synapse models, NESTML generates the model names with the associated neuron and synapse names. For the example above, the neuron name is changed to ``"iaf_psc_exp__with_stdp_synapse"``, and similarly, the synapse name to ``"stdp_synapse__with_iaf_psc_exp"`` during the code generation. Note that the modified neuron and synapse model names must be used in the simulation script for creating neurons and connections.

Alternatively, the modified model names can also be obtained using ``NESTCodeGeneratorUtils.generate_code_for()``, which internally calls the ``generate_nest_target()`` function, and returns the modified model names. For example:

.. code-block:: python

   module_name, neuron_model_name, synapse_model_name = \
                    NESTCodeGeneratorUtils.generate_code_for("iaf_psc_exp_neuron.nestml",
                                                             "stdp_synapse.nestml",
                                                             post_ports=["post_spikes"],
                                                             logging_level="WARNING",
                                                             codegen_opts={...}})

.. note::

   This function will create temporary paths for the generated code. This is especially useful in a Jupyter notebook, where the same cell (that invokes the code generation) may be run over and over again. For more control over where the code is generated, please use the function :func:`pynestml.frontend.pynestml_frontend.generate_nest_target()`.

To prevent the NESTML code generator from moving specific variables from synapse into postsynaptic neuron, the code generation option ``strictly_synaptic_vars`` may be used (see :class:`pynestml.transformers.synapse_post_neuron_transformer.SynapsePostNeuronTransformer`).


Third-factor plasticity
~~~~~~~~~~~~~~~~~~~~~~~

A synapse model can also have a "third factor" (in addition to pre and post-synaptic spikes) influencing the plasticity of the synapse. For example, a third factor to a synapse could be the dendritic action potential of its post-synaptic partner.

During code generation, the third-factor variable of the synapse and its corresponding post-synaptic variable must be provided in the ``codegen_opts``. For example:

.. code-block:: python

   generate_target(...,
                   codegen_opts={...,
                                 "neuron_synapse_pairs": [{"neuron": "iaf_psc_exp_dend_neuron",
                                                           "synapses": {"third_factor_stdp_synapse": {"post_ports": [["I_post_dend", "I_dend"]]}}}]})

This specifies that the neuron ``iaf_psc_exp_dend_neuron`` has to be generated paired with the synapse ``third_factor_stdp_synapse``, and that the (continuous-time) input port ``I_post_dend`` in the synapse is to be connected to the postsynaptic partner. The corresponding variable in the (postsynaptic) neuron is called ``I_dend``. Note that inline expressions can also be used; in this example ``I_dend`` could equivalently have been an inline expression in the postsynaptic neuron.

When a continuous-time input port is defined in the synapse model which is connected to a postsynaptic neuron, a corresponding buffer is allocated in each neuron which retains the recent history of the needed state variables. Two options are available for how the buffer is implemented: a "continuous-time" based buffer, or a spike-based buffer (see the NEST code generator option ``continuous_state_buffering_method`` on :class:`pynestml.codegeneration.html#pynestml.codegeneration.nest_code_generator.NESTCodeGenerator`).

By default, the "continuous-time" based buffer is selected. This covers the most general case of different synaptic delay values and a discontinuous third-factor signal. The implementation corresponds to the event-based update scheme in Fig. 4b of [Stapmanns2021]_. There, the authors observe that the storage and management of such a buffer can be expensive in terms of memory and runtime. In each time step, the value of the current dendritic current (or membrane potential, or other third factor) is appended to the buffer. The maximum length of the buffer depends on the maximum inter-spike interval of any of the presynaptic neurons.

As a computationally more efficient alternative, a spike-based buffer can be selected. In this case, the third factor is not stored every timestep, but only upon the occurrence of postsynaptic (somatic) spikes. Because of the existence of a nonzero dendritic delay, the time at which the somatic spike is observed at the synapse is delayed, and the time at which the third factor is sampled should match the time of the spike at the synapse, rather than the soma. When the spike-based buffering method is used, the dendritic delay is therefore ignored, because the third factor is sampled instead at the time of the somatic spike. In the :doc:`Third-factor modulated STDP </tutorials/stdp_third_factor_active_dendrite/stdp_third_factor_active_dendrite>` tutorial, these options are explained in detail.

Simulation of volume-transmitted neuromodulation in NEST can be done using "volume transmitter" devices [5]_. These are event-based and should correspond to a "spike" type input port in NESTML. The code generator options keyword ``"vt_ports"`` can be used here.

.. code-block:: python

   generate_target(...,
                   codegen_opts={...,
                                 "neuron_synapse_pairs": [{"neuron": "iaf_psc_exp_dend_neuron",
                                                           "synapses": {"third_factor_stdp_synapse": {...}},
                                                           "vt_ports": ["dopa_spikes"]}]})

Multiple synapses
~~~~~~~~~~~~~~~~~

Any number of synapse models can be used in combination with one postsynaptic neuron model. Each synapse can be specified individually in the ``neuron_synapse_pairs`` code generator option, and for each synapse, any number of third factors as well as a volume transmitter port can optionally be specified, for instance as follows:

.. code-block:: python

   generate_nest_target(...,
                        codegen_opts={"neuron_synapse_pairs": [{"neuron": "iaf_psc_exp_neuron",
                                                                "synapses": {"stdp_nn_symm_vt_synapse": {"post_ports": ["post_spikes"],
                                                                                                         "vt_ports": ["mod_spikes"]},
                                                                             "stdp_nn_restr_symm_synapse": {"post_ports": ["post_spikes"]}},
                                                                ...}]})

For a full demonstration of this feature, please see `test_neuron_with_multiple_different_plastic_synapses.py <https://github.com/nest/nestml/blob/main/tests/nest_tests/test_neuron_with_multiple_different_plastic_synapses.py>`_.


Synaptic delay
~~~~~~~~~~~~~~

In NEST, all synapses are expected to specify a nonzero dendritic delay, that is, the delay between arrival of a spike at the dendritic spine and the time at which its effects are felt at the soma (or conversely, the delay between a somatic action potential and the arrival at the dendritic spine due to dendritic backpropagation). Dendritic delays are managed entirely by NEST and can in principle not be read from or written to from inside the NESTML model. However, in some cases it can be useful to read the delay from inside the synapse. This can be achieved by using the code generator option ``delay_variable``.

For example, given the following model:

.. code:: nestml

   model my_synapse:
       parameters:
           d ms = 1 ms

the variable might be specified as:

.. code-block:: python

   generate_target(...,
                   codegen_opts={...,
                                 "delay_variable": {"my_synapse": "d"}})

The parameter can then be set in NEST:

.. code-block:: python

   nest.Connect(pre, post, syn_spec={"delay": 2.5})

and subsequently read out from NESTML:

.. code:: nestml

   model my_synapse:
       onReceive(pre_spikes):
           print("dendritic delay = {d}")

This will print the string ``dendritic_delay = 2.5``.


Axonal delays
~~~~~~~~~~~~~

Recent versions of NEST Simulator (see `nest-simulator#2989 <https://github.com/nest/nest-simulator/pull/2989>`_) can split the transmission delay of a synapse into a dendritic and an axonal part. A presynaptic spike emitted at time :math:`t_\text{pre}` reaches the synapse after the axonal delay, at :math:`t_\text{pre} + d_\text{axonal}`, and the postsynaptic neuron after the total delay :math:`d_\text{axonal} + d_\text{dendritic}`; a postsynaptic spike emitted at time :math:`t_\text{post}` reaches the synapse after the dendritic delay, at :math:`t_\text{post} + d_\text{dendritic}`. For spike-timing dependent plasticity, what matters is the order in which pre- and postsynaptic spikes reach the synapse.

By default, generated synapses store a single delay (set using the ``delay`` parameter in NEST), which is interpreted as purely dendritic. To generate a synapse with separate dendritic and axonal delays, list it in the code generator option ``axonal_delay_synapses``:

.. code-block:: python

   generate_target(...,
                   codegen_opts={...,
                                 "axonal_delay_synapses": ["my_synapse"]})

Such synapses take the parameters ``dendritic_delay`` and ``axonal_delay`` *instead of* ``delay``; passing ``delay`` raises an error, because it is ambiguous how the total delay should be split. The total delay can still be read out as ``delay``. If a ``delay_variable`` is specified, it corresponds to the total delay and can only be read.

.. code-block:: python

   nest.Connect(pre, post, syn_spec={"synapse_model": "my_synapse_nestml",
                                     "dendritic_delay": 1.,
                                     "axonal_delay": 5.})

For synapses that are co-generated with a postsynaptic neuron (see :ref:`Generating code for plastic synapses`), the processing of pre- and postsynaptic spikes takes both delays into account. If the axonal delay is at least as large as the dendritic delay, a postsynaptic spike can occur after a presynaptic spike has already been delivered (and processed by the synapse), and yet reach the synapse before the presynaptic spike does. In this case, the synapse is retrospectively corrected: it is reverted to its state before the presynaptic spike, the processing of the presynaptic spike is repeated (taking the postsynaptic spike into account), and the weight of the spike that was already sent to the postsynaptic neuron is corrected. Some limitations apply to synapses with predominantly axonal delays (an axonal delay of at least the dendritic delay):

- The postsynaptic neuron needs to be derived from ``ArchivingNode`` (the default) or ``AxonalDelayArchivingNode`` (see the ``neuron_parent_class`` code generator option).
- Neuromodulated synapses (with ``vt_ports``) and synapses that buffer continuous-time postsynaptic state variables (``continuous_state_buffering_method = "continuous_time_buffer"``) are not supported.
- Structural plasticity is not supported, and connections cannot be changed after the simulation has started.
- If the synapse draws random numbers when processing a presynaptic spike, these will be drawn again when the processing is repeated, and the outcome can differ from the original one. If a spike was not emitted originally, it cannot be added retrospectively.

Generated neuron models derived from ``ArchivingNode`` or ``AxonalDelayArchivingNode`` can be the target of NESTML synapses with predominantly axonal delays. ``AxonalDelayArchivingNode`` provides only the mechanism for retrospective corrections, whereas ``ArchivingNode`` additionally keeps the postsynaptic spike history that is read by the NEST built-in STDP synapses. If the neuron is also connected to by NEST built-in synapses with predominantly axonal delays, such as ``stdp_pl_synapse_hom_ax_delay``, it needs to be derived from ``ArchivingNode``. If it is only the target of NESTML synapses, ``AxonalDelayArchivingNode`` can be used instead, which avoids keeping this additional spike history.


Synaptic weights
~~~~~~~~~~~~~~~~~

As synaptic weights are hard-wired into the NEST C++ base class for the NESTML synapse class, a special annotation must be made in the code generation options to indicate which state variable or parameter corresponds to the weight. To indicate the correspondence, use the code generator option ``weight_variable``. For example, given the following model:

.. code:: nestml

   model my_synapse:
       state:
           w real = 1.

the variable might be specified as:

.. code-block:: python

   generate_target(...,
                   codegen_opts={...,
                                 "weight_variable": {"my_synapse": "w"}})


Homogeneous synaptic parameters
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

By default, each connection (synapse instance) in NEST stores its own copy of each parameter, so that parameter values can differ between connections ("heterogeneous" parameters). To save memory, parameters that have the same value for all connections of a given synapse model can instead be declared as homogeneous, using the code generator option ``homogeneous_parameters``. Homogeneous parameters are stored once, in the common properties of the synapse model. For example, given the following model:

.. code:: nestml

   model my_synapse:
       parameters:
           w real = 1.
           tau_tr_pre ms = 20 ms
           tau_tr_post ms = 20 ms

the parameters ``tau_tr_pre`` and ``tau_tr_post`` can be made homogeneous as follows:

.. code-block:: python

   generate_target(...,
                   codegen_opts={...,
                                 "homogeneous_parameters": {"my_synapse": ["tau_tr_pre", "tau_tr_post"]}})

The keys of the dictionary are synapse model names (as given in the model file, without suffix); the values are either the name of a single parameter (as a string), or a list of parameter names.

Homogeneous parameters can only be set for the synapse model as a whole, for instance using ``nest.CopyModel()`` or ``nest.SetDefaults()``, and not for individual connections (for instance, via the ``syn_spec`` in ``nest.Connect()``, or using ``nest.SetStatus()`` on a connection).

Homogeneous parameters can be used in the same places as heterogeneous ones, with the following considerations:

- Internals that depend on homogeneous parameters are recomputed whenever the synapse is updated, so changes made using ``nest.CopyModel()`` or ``nest.SetDefaults()`` take effect, including for connections that already exist.
- Initial values of state variables are computed from the default values of the parameters, as given in the model. Changing a homogeneous parameter does not change the initial value of state variables that depend on it; this is the same as for heterogeneous parameters.
- A homogeneous parameter can be used as the size of a vector (for instance, ``x[N] real = 0.``). Because existing connections cannot be resized, such a parameter can only be changed while no connections of that synapse model exist; for instance, using ``nest.CopyModel()`` before calling ``nest.Connect()``.


Custom templates
~~~~~~~~~~~~~~~~

See :ref:`Running NESTML with custom templates`.


.. _nest_versions_compatibility:

Compatibility with different versions of NEST
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

To generate code that is compatible with particular versions of NEST Simulator, the code generator option  ``nest_version`` can be used. The option value is given as a string that corresponds to a git tag or git branch name. The following values are supported:

- The default is the empty string, which causes the NEST version to be automatically identified from the ``nest`` Python module.
- ``"main"``: Latest NEST GitHub main branch version (https://github.com/nest/nest-simulator/).
- ``"v3.0"``, ``"v3.1"``, ``"v3.2"``, etc.: NEST 3 release versions.

For a list of the corresponding NEST Simulator repository tags, please see https://github.com/nest/nest-simulator/tags.

.. warning::

   The pip installation of NEST is not supported. Please use an alternative way to install NEST. See `NEST installation instructions <https://nest-simulator.readthedocs.io/en/stable/installation/developer.html#dev-install>`_.


Random numbers
--------------

In case random numbers are needed inside the synapse, the random number generator belonging to the postsynaptic target is used.


Running with MPI
----------------

When running NEST simulation scripts via MPI, make sure to run the NESTML code generation step in a separate, single-process script first. This then produces a dynamic library (.so or .dll file) that can be used in the MPI context (using ``nest.Install()``). Running NESTML itself in the MPI context would result in compilation/build errors.

Performance optimisations
-------------------------

In neuron models, incoming spikes are by default buffered into a queue (a ``std::vector``) before being processed. This implementation is the most generic, allowing, for example, spikes with both positive and negative weights arriving at one and the same input port to be handled differently according to the sign. However, the queue can cause a degradation in runtime performance on the order of 10%. If no conditional processing of the incoming spikes is necessary, and all spikes are treated in the same, linear, time-invariant (LTI) manner, then no queue is necessary as all spike weights can be simply added together into a single floating-point variable. The code generator option ``linear_time_invariant_spiking_input_ports`` can be used to indicate for which ports the spikes can be treated in an LTI-manner.

For instance, if spikes arriving at the same port are handled differently according to sign of the weight:

.. code:: nestml

   internals:
       unit_psc pA = 1 pA        # Unitary postsynaptic current amplitude

   input:
       input_spikes <- spike

   onReceive(input_spikes):
       psc pA = unit_psc * get_weight(input_spikes, t)    # compute the magnitude of the postsynaptic response

       # route the incoming spike on the basis of the weight: less than zero means an inhibitory spike; greater than zero means an excitatory spike
       if psc > 0:
           I_syn_exc += psc
       else:
           I_syn_inh -= psc

then the system is not LTI and a queue is necessary.

However, if two separate ports are used (and weights are subsequently processed in an LTI manner), the model can be formulated in a mathematically equivalent way:

.. code:: nestml

   internals:
       unit_psc pA = 1 pA        # Unitary postsynaptic current amplitude

   input:
       input_spikes_exc <- spike
       input_spikes_inh <- spike

   onReceive(input_spikes_exc):
        I_syn_exc += unit_psc * get_weight(input_spikes_exc, t)

   onReceive(input_spikes_inh):
        I_syn_inh += unit_psc * get_weight(input_spikes_inh, t)

In this case, the ``linear_time_invariant_spiking_input_ports`` option can be used to specify that both ``input_spikes_exc`` and ``input_spikes_inh`` are LTI ports, for better runtime performance.




References
----------

.. [Morrison2007] Abigail Morrison, Sirko Straube, Hans Ekkehard Plesser and Markus Diesmann. Exact Subthreshold Integration with Continuous Spike Times in Discrete-Time Neural Network Simulations. Neural Computation, 2007, Vol. 19, No. 1, pp. 47-79

.. [Hanuschkin2010] Alexander Hanuschkin and Susanne Kunkel and Moritz Helias and Abigail Morrison and Markus Diesmann. A General and Efficient Method for Incorporating Precise Spike Times in Globally Time-Driven Simulations. Frontiers in Neuroinformatics, 2010, Vol. 4

.. [Stapmanns2021] Jonas Stapmanns, Jan Hahne, Moritz Helias, Matthias Bolten, Markus Diesmann and David Dahmen. Event-Based Update of Synapses in Voltage-Based Learning Rules. Frontiers in Neuroinformatics, Volume 15, 10 June 2021
