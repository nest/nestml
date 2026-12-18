# -*- coding: utf-8 -*-
#
# test_precise_spike_timing_utils.py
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

import pytest

import odetoolbox

from pynestml.codegeneration.nest_precise_spike_timing_utils import NESTPreciseSpikeTimingUtils
from pynestml.meta_model.ast_model import ASTModel
from pynestml.symbol_table.symbol_table import SymbolTable
from pynestml.symbols.predefined_functions import PredefinedFunctions
from pynestml.symbols.predefined_types import PredefinedTypes
from pynestml.symbols.predefined_units import PredefinedUnits
from pynestml.symbols.predefined_variables import PredefinedVariables
from pynestml.utils.ast_source_location import ASTSourceLocation
from pynestml.utils.logger import Logger, LoggingLevel
from pynestml.utils.model_parser import ModelParser
from pynestml.visitors.ast_symbol_table_visitor import ASTSymbolTableVisitor


@pytest.fixture(scope="module", autouse=True)
def setup_predefined():
    SymbolTable.initialize_symbol_table(ASTSourceLocation(start_line=0, start_column=0, end_line=0, end_column=0))
    PredefinedUnits.register_units()
    PredefinedTypes.register_types()
    PredefinedVariables.register_variables()
    PredefinedFunctions.register_functions()
    Logger.init_logger(LoggingLevel.ERROR)


def parse_model(model_str: str) -> ASTModel:
    model = ModelParser.parse_model(model_str)
    model.accept(ASTSymbolTableVisitor())
    return model


def analytic_solver(dynamics, disable_cse=False):
    r"""Run ODE-toolbox on the given list of ODEs (with initial value zero) and return the analytic solver, using the same options as NESTML"""
    indict = {"dynamics": [{"expression": expr, "initial_value": "0"} for expr in dynamics]}
    solvers = odetoolbox.analysis(indict, disable_stiffness_check=True, disable_singularity_detection=True, disable_singularity_mitigation=True,
                                  disable_cse=disable_cse, preserve_expressions=True, simplify_expression="sympy.logcombine(sympy.powsimp(sympy.expand(expr)))",
                                  output_timestep_symbol="__h")
    analytic_solvers = [solver for solver in solvers if solver["solver"] == "analytical"]
    assert len(analytic_solvers) == 1

    return analytic_solvers[0]


class TestPreciseSpikeTimingOption:
    r"""Test the interpretation of the ``precise_spike_timing`` code generator option."""

    @pytest.mark.parametrize("option_value, expected", [(False, False),
                                                        (None, False),
                                                        ([], False),
                                                        (True, True),
                                                        (["iaf_psc_exp_neuron"], True),
                                                        (["amat_neuron"], False),
                                                        ("iaf_psc_exp_neuron", True),
                                                        ("amat_neuron", False)])
    def test_option_values(self, option_value, expected):
        assert NESTPreciseSpikeTimingUtils.is_precise_spike_timing_neuron(option_value, "iaf_psc_exp_neuron") == expected

    def test_option_with_suffix(self):
        r"""Model names can be given with or without the suffix that is appended to generated model names"""
        assert NESTPreciseSpikeTimingUtils.is_precise_spike_timing_neuron(["iaf_psc_exp_neuron"], "iaf_psc_exp_neuron_nestml", "iaf_psc_exp_neuron")
        assert NESTPreciseSpikeTimingUtils.is_precise_spike_timing_neuron(["iaf_psc_exp_neuron_nestml"], "iaf_psc_exp_neuron_nestml", "iaf_psc_exp_neuron")
        assert not NESTPreciseSpikeTimingUtils.is_precise_spike_timing_neuron(["amat_neuron"], "iaf_psc_exp_neuron_nestml", "iaf_psc_exp_neuron")


class TestTimerVariables:
    r"""Test the detection of timer variables (variables with a negative, constant rate of change) from the output of ODE-toolbox."""

    @pytest.mark.parametrize("disable_cse", [True, False])
    def test_timer_in_iaf_psc_exp(self, disable_cse):
        solver = analytic_solver(["I_syn_exc' = -I_syn_exc / tau_syn_exc",
                                  "I_syn_inh' = -I_syn_inh / tau_syn_inh",
                                  "V_m' = -(V_m - E_L) / tau_m + (I_syn_exc - I_syn_inh + I_e) / C_m",
                                  "refr_t' = -1"], disable_cse=disable_cse)
        assert NESTPreciseSpikeTimingUtils.get_timer_variables(solver) == {"refr_t": -1.}

    @pytest.mark.parametrize("disable_cse", [True, False])
    def test_timer_in_amat(self, disable_cse):
        r"""The ODEs of the AMAT neuron, including a coupled second-order threshold and a timer"""
        solver = analytic_solver(["V_th_alpha_1' = -V_th_alpha_1 / tau_1",
                                  "V_th_alpha_2' = -V_th_alpha_2 / tau_2",
                                  "V_m' = -(V_m - E_L) / tau_m + I_e / C_m",
                                  "V_th_v_aux' = -V_th_v_aux / tau_v + beta * (-(V_m - E_L) / tau_m + I_e / C_m)",
                                  "V_th_v' = -V_th_v / tau_v + V_th_v_aux",
                                  "refr_t' = -1"], disable_cse=disable_cse)
        assert NESTPreciseSpikeTimingUtils.get_timer_variables(solver) == {"refr_t": -1.}

    def test_timer_rate(self):
        solver = analytic_solver(["x' = -2.5", "y' = -x / tau"])
        assert NESTPreciseSpikeTimingUtils.get_timer_variables(solver) == {"x": -2.5}

    @pytest.mark.parametrize("dynamics", [["x' = 1"],                  # counting up: no expiry at zero
                                          ["x' = -1 / tau"],           # rate depends on a parameter
                                          ["x' = -x / tau"],           # exponential decay
                                          ["x' = -1 + y", "y' = -y / tau"]])   # rate depends on another state variable
    def test_not_a_timer(self, dynamics):
        solver = analytic_solver(dynamics)
        assert NESTPreciseSpikeTimingUtils.get_timer_variables(solver) == {}

    def test_no_analytic_solver(self):
        assert NESTPreciseSpikeTimingUtils.get_timer_variables(None) == {}


class TestTimestepDependentInternals:
    r"""Test the detection of internals that depend on the timestep, and that therefore have to be recomputed for each interval between events."""

    def test_dependencies(self):
        model = parse_model("""model test_neuron:
    parameters:
        tau ms = 10 ms

    internals:
        __h ms = resolution()
        a real = exp(-__h / tau)
        b real = a * 2
        c real = tau / 1 ms
        d real = c + b
        e ms = timestep()
        f real = c * 3
""")
        assert NESTPreciseSpikeTimingUtils.get_timestep_dependent_internals(model) == ["a", "b", "d", "e"]

    def test_no_internals(self):
        model = parse_model("""model test_neuron:
    parameters:
        tau ms = 10 ms
""")
        assert NESTPreciseSpikeTimingUtils.get_timestep_dependent_internals(model) == []


class TestUnsupportedFeatures:
    r"""Test the detection of model features that are not supported with precise spike timing (on the level of the model; see ``tests/nest_tests/test_precise_spike_timing.py`` for the checks during code generation)."""

    supported_model = """model test_neuron:
    state:
        V_m mV = 0 mV
        refr_t ms = 0 ms

    parameters:
        tau ms = 10 ms
        refr_T ms = 2 ms

    internals:
        __h ms = resolution()

    input:
        spikes <- spike

    output:
        spike

    update:
        if refr_t > 0 ms:
            integrate_odes(refr_t)
        else:
            integrate_odes(V_m)

    onReceive(spikes):
        V_m += 1 mV * get_weight(spikes, t)

    onCondition(refr_t <= 0 ms and V_m >= 10 mV):
        refr_t = refr_T
        V_m = 0 mV
        emit_spike()
"""

    def get_errors(self, model_str, **kwargs):
        model = parse_model(model_str)
        args = {"uses_numeric_solver": False, "propagators_are_state_dependent": False, "gap_junctions_enabled": False}
        args.update(kwargs)
        return NESTPreciseSpikeTimingUtils.get_unsupported_features(model, {}, **args)

    def test_supported(self):
        assert self.get_errors(self.supported_model) == []

    @pytest.mark.parametrize("kwarg, expected", [("uses_numeric_solver", "numeric solver"),
                                                 ("propagators_are_state_dependent", "depend on state variables"),
                                                 ("gap_junctions_enabled", "gap junctions")])
    def test_unsupported_settings(self, kwarg, expected):
        errors = self.get_errors(self.supported_model, **{kwarg: True})
        assert len(errors) == 1
        assert expected in errors[0]

    @pytest.mark.parametrize("replace, by, expected", [("    update:\n", "    update:\n        emit_spike()\n", "emit_spike()"),
                                                       ("    update:\n", "    update:\n        V_m = random_normal(0 mV, 1 mV)\n", "random_normal()"),
                                                       ("        __h ms = resolution()\n", "        __h ms = resolution()\n        refr_counts integer = steps(refr_T)\n", "steps()"),
                                                       ("        refr_t = refr_T\n", "        refr_t = resolution()\n", "resolution()"),
                                                       ("        spikes <- spike\n", "        spikes[2] <- spike\n", "vector")])
    def test_unsupported_features(self, replace, by, expected):
        assert replace in self.supported_model
        errors = self.get_errors(self.supported_model.replace(replace, by))
        assert len(errors) >= 1
        assert any(expected in error for error in errors), errors

    def test_unsupported_spike_updates(self):
        model = parse_model(self.supported_model)
        errors = NESTPreciseSpikeTimingUtils.get_unsupported_features(model, {"delta_factors": {("V_m", "spikes"): "1"}}, uses_numeric_solver=False, propagators_are_state_dependent=False, gap_junctions_enabled=False)
        assert len(errors) == 1
        assert "appear directly in ODEs" in errors[0]
