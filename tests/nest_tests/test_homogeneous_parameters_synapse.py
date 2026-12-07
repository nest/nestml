# -*- coding: utf-8 -*-
#
# test_homogeneous_parameters_synapse.py
#
# This file is part of NEST.
#
# Copyright (C) 2004 The NEST Initiative
#
# NEST is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 2 of the License, or
# (at your option) any later version.
#
# NEST is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with NEST.  If not, see <http://www.gnu.org/licenses/>.

import numpy as np
import os
import pytest

# try to import matplotlib; set the result in the flag TEST_PLOTS
try:
    import matplotlib as mpl
    mpl.use("agg")
    import matplotlib.pyplot as plt
    TEST_PLOTS = True
except BaseException:
    TEST_PLOTS = False

import nest

from pynestml.codegeneration.nest_tools import NESTTools
from pynestml.frontend.pynestml_frontend import generate_nest_target


@pytest.mark.skipif(NESTTools.detect_nest_version().startswith("v2"),
                    reason="This test does not support NEST 2")
class TestHomogeneousParametersSynapse:
    r"""Test code generation and basic functionality of synapse with homogeneous parameters.

    The parameters ``w`` and ``a`` of the synapse are marked as homogeneous using the ``homogeneous_parameters`` code generator option; ``b`` remains heterogeneous.
    """

    synapse_model_name = "static_synapse_nestml"
    neuron_model_name = "iaf_psc_exp_neuron_nestml"

    @pytest.fixture(scope="module", autouse=True)
    def setUp(self):
        r"""generate code for neuron and synapse and build NEST user module"""
        files = [os.path.join("models", "neurons", "iaf_psc_exp_neuron.nestml"),
                 os.path.join("tests", "nest_tests", "resources", "homogeneous_parameters_synapse.nestml"),
                 os.path.join("tests", "nest_tests", "resources", "homogeneous_parameters_internals_synapse.nestml"),
                 os.path.join("tests", "nest_tests", "resources", "homogeneous_parameters_state_synapse.nestml"),
                 os.path.join("tests", "nest_tests", "resources", "homogeneous_parameters_vector_size_synapse.nestml")]
        input_path = [os.path.realpath(os.path.join(os.path.dirname(__file__), os.path.join(
            os.pardir, os.pardir, s))) for s in files]
        generate_nest_target(input_path=input_path,
                             logging_level="DEBUG",
                             module_name="nestmlmodule",
                             suffix="_nestml",
                             codegen_opts={"weight_variable": {"static_synapse": "w",
                                                               "homogeneous_internals_synapse": "w",
                                                               "homogeneous_state_synapse": "w",
                                                               "homogeneous_vector_size_synapse": "w"},
                                           "homogeneous_parameters": {"static_synapse": ["w", "a"],
                                                                      "homogeneous_internals_synapse": ["w", "a"],
                                                                      "homogeneous_state_synapse": ["w", "a"],
                                                                      "homogeneous_vector_size_synapse": ["w", "N"]}})

    def _reset_kernel_and_create_neurons(self, n_spikes: int):
        r"""Reset the kernel and create a parrot neuron, which emits ``n_spikes`` spikes, and a postsynaptic neuron."""
        nest.ResetKernel()
        NESTTools.set_nest_verbosity("ALL")
        nest.SetKernelStatus({"resolution": .1})
        try:
            nest.Install("nestmlmodule")
        except Exception:
            # ResetKernel() does not unload modules
            pass

        self.pre_sg = nest.Create("spike_generator",
                                  params={"spike_times": 10. * (1 + np.arange(n_spikes))})
        self.pre_neuron = nest.Create("parrot_neuron")
        self.post_neuron = nest.Create(self.neuron_model_name)
        nest.Connect(self.pre_sg, self.pre_neuron, "one_to_one")

    def _connect_and_simulate(self, synapse_model_name: str, n_spikes: int):
        r"""Connect the parrot neuron to the postsynaptic neuron using the given synapse model, and simulate. Returns the connection."""
        nest.Connect(self.pre_neuron, self.post_neuron, "all_to_all", syn_spec={"synapse_model": synapse_model_name})
        conn = nest.GetConnections(source=self.pre_neuron, synapse_model=synapse_model_name)
        assert len(conn) == 1

        nest.Simulate(10. * (n_spikes + 1))

        return conn

    def _create_network(self, sim_time: float):
        nest.ResetKernel()
        NESTTools.set_nest_verbosity("ALL")
        nest.SetKernelStatus({"resolution": .1})
        try:
            nest.Install("nestmlmodule")
        except Exception:
            # ResetKernel() does not unload modules
            pass

        nest.CopyModel(self.synapse_model_name, "my_synapse_model", {"w": 1., "a": 42.})

        # create spike_generators with these times
        pre_sg = nest.Create("spike_generator",
                             params={"spike_times": 10. * (1 + np.arange(sim_time))})

        pre_neuron = nest.Create("parrot_neuron")
        post_neuron = nest.Create(self.neuron_model_name)

        nest.Connect(pre_sg, pre_neuron, "one_to_one")
        nest.Connect(pre_neuron, post_neuron, "all_to_all", syn_spec={"synapse_model": "my_synapse_model"})

        return post_neuron

    def test_homogeneous_parameters_synapse(self):
        sim_time = 50.
        post_neuron = self._create_network(sim_time)

        # homogeneous parameters are part of the synapse model defaults
        syn_defaults = nest.GetDefaults("my_synapse_model")
        assert syn_defaults["a"] == 42.

        # heterogeneous parameters can be set on individual synapses
        syn = nest.GetConnections(synapse_model="my_synapse_model")
        syn.set({"b": 100.})
        assert syn.get("b") == 100.

        V_m_before_sim = post_neuron.V_m

        nest.Simulate(sim_time)

        V_m_after_sim = post_neuron.V_m

        assert V_m_after_sim > V_m_before_sim

    @pytest.mark.xfail(strict=True, raises=nest.NESTErrors.KernelException)
    def test_set_homogeneous_parameter_on_single_synapse(self):
        r"""Homogeneous parameters can only be set for the synapse model as a whole, not for individual synapses after they have been created."""
        self._create_network(sim_time=50.)

        syn = nest.GetConnections(synapse_model="my_synapse_model")
        assert len(syn) == 1
        syn[0].set({"a": 123.})

    def test_homogeneous_parameter_in_internals(self):
        r"""Test a homogeneous parameter that is used to initialise an internal variable (``b = 3 * a``)."""
        n_spikes = 3
        synapse_model_name = "homogeneous_internals_synapse_nestml"

        # default value of the homogeneous parameter
        self._reset_kernel_and_create_neurons(n_spikes)
        conn = self._connect_and_simulate(synapse_model_name, n_spikes)
        np.testing.assert_allclose(conn.get("b_last"), 3 * 2.)

        # homogeneous parameter set via CopyModel()
        self._reset_kernel_and_create_neurons(n_spikes)
        nest.CopyModel(synapse_model_name, "my_synapse_model", {"a": 42.})
        conn = self._connect_and_simulate("my_synapse_model", n_spikes)
        np.testing.assert_allclose(conn.get("b_last"), 3 * 42.)

        # homogeneous parameter changed via SetDefaults() after the connection has been created
        nest.SetDefaults("my_synapse_model", {"a": 10.})
        self.pre_sg.spike_times = [nest.biological_time + 10.]
        nest.Simulate(20.)
        np.testing.assert_allclose(conn.get("b_last"), 3 * 10.)

    def test_homogeneous_parameter_in_state_initial_value(self):
        r"""Test a homogeneous parameter that is used to initialise a state variable (``x = a``)."""
        n_spikes = 3
        synapse_model_name = "homogeneous_state_synapse_nestml"

        self._reset_kernel_and_create_neurons(n_spikes)
        nest.Connect(self.pre_neuron, self.post_neuron, "all_to_all", syn_spec={"synapse_model": synapse_model_name})
        conn = nest.GetConnections(source=self.pre_neuron, synapse_model=synapse_model_name)
        np.testing.assert_allclose(conn.get("x"), 2.)    # the default value of homogeneous parameter ``a``

        V_m_before_sim = self.post_neuron.V_m
        nest.Simulate(10. * (n_spikes + 1))
        np.testing.assert_allclose(conn.get("x"), 2. + n_spikes)
        assert self.post_neuron.V_m > V_m_before_sim

    def test_homogeneous_parameter_as_vector_size(self):
        r"""Test a homogeneous parameter that is used as the size of a vector (``x[N]``)."""
        n_spikes = 3
        synapse_model_name = "homogeneous_vector_size_synapse_nestml"

        # default value of the homogeneous parameter
        self._reset_kernel_and_create_neurons(n_spikes)
        conn = self._connect_and_simulate(synapse_model_name, n_spikes)
        np.testing.assert_allclose(conn.get("x"), [1., 1., 1. + n_spikes])

        # setting a vector of the wrong size should fail
        with pytest.raises(nest.NESTErrors.BadProperty):
            conn.set({"x": [1., 2.]})

        conn.set({"x": [4., 5., 6.]})
        np.testing.assert_allclose(conn.get("x"), [4., 5., 6.])

        # the homogeneous parameter cannot be changed once connections exist, as these cannot be resized
        with pytest.raises(nest.NESTErrors.BadProperty):
            nest.SetDefaults(synapse_model_name, {"N": 5})

        assert nest.GetDefaults(synapse_model_name)["N"] == 3

        # homogeneous parameter set via CopyModel()
        self._reset_kernel_and_create_neurons(n_spikes)
        nest.CopyModel(synapse_model_name, "my_synapse_model", {"N": 5})
        np.testing.assert_allclose(nest.GetDefaults("my_synapse_model")["x"], 5 * [1.])
        conn = self._connect_and_simulate("my_synapse_model", n_spikes)
        np.testing.assert_allclose(conn.get("x"), [1., 1., 1., 1., 1. + n_spikes])
