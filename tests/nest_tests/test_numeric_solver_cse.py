# -*- coding: utf-8 -*-
#
# test_numeric_solver_cse.py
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

import glob
import numpy as np
import os

import nest

from pynestml.codegeneration.nest_tools import NESTTools
from pynestml.frontend.pynestml_frontend import generate_nest_target


class TestNumericSolverCSE:
    r"""
    Check that common subexpression elimination (CSE) performed by ODE-toolbox on the update expressions of the numeric solver yields the same simulation results as when CSE is disabled.

    By default, ``preserve_expressions`` is set, which excludes the update expressions of the numeric solver from CSE; it is disabled here so that CSE helper variables are actually generated.
    """

    def _generate(self, target_path: str, module_name: str, suffix: str, disable_cse: bool):
        input_path = os.path.realpath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir, "models", "neurons", "hh_psc_alpha_neuron.nestml"))
        generate_nest_target(input_path,
                             target_path=target_path,
                             logging_level="INFO",
                             module_name=module_name,
                             suffix=suffix,
                             codegen_opts={"preserve_expressions": False,
                                           "disable_cse": disable_cse})

        generated_code = "".join(open(fn).read() for fn in glob.glob(os.path.join(target_path, "hh_psc_alpha_neuron" + suffix + ".*")))

        return "__cse_update_" in generated_code

    def test_numeric_solver_cse(self):
        NESTTools.set_nest_verbosity("ERROR")

        assert self._generate("target_numeric_solver_cse", "nestml_numeric_solver_cse_module", "_cse", disable_cse=False), "Expected CSE helper variables in generated code"
        assert not self._generate("target_numeric_solver_no_cse", "nestml_numeric_solver_no_cse_module", "_no_cse", disable_cse=True), "Expected no CSE helper variables in generated code"

        nest.ResetKernel()
        nest.Install("nestml_numeric_solver_cse_module")
        nest.Install("nestml_numeric_solver_no_cse_module")
        nest.resolution = 0.1

        # use spike generators (rather than Poisson generators) so that both neurons receive identical inputs
        rng = np.random.default_rng(123)
        sg_exc = nest.Create("spike_generator", params={"spike_times": np.round(np.sort(rng.uniform(1., 499., 1000)), 1)})
        sg_inh = nest.Create("spike_generator", params={"spike_times": np.round(np.sort(rng.uniform(1., 499., 500)), 1)})

        V_m = {}
        n_spikes = {}
        for suffix in ["_cse", "_no_cse"]:
            neuron = nest.Create("hh_psc_alpha_neuron" + suffix, params={"I_e": 800.})
            nest.Connect(sg_exc, neuron, syn_spec={"weight": 50., "receptor_type": 1})
            nest.Connect(sg_inh, neuron, syn_spec={"weight": 20., "receptor_type": 2})
            mm = nest.Create("multimeter", params={"record_from": ["V_m"], "interval": nest.resolution})
            sr = nest.Create("spike_recorder")
            nest.Connect(mm, neuron)
            nest.Connect(neuron, sr)
            V_m[suffix] = mm
            n_spikes[suffix] = sr

        nest.Simulate(500.)

        assert len(n_spikes["_cse"].events["times"]) > 0
        np.testing.assert_allclose(n_spikes["_cse"].events["times"], n_spikes["_no_cse"].events["times"])
        np.testing.assert_allclose(V_m["_cse"].events["V_m"], V_m["_no_cse"].events["V_m"], atol=1E-9)
