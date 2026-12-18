# -*- coding: utf-8 -*-
#
# nest_precise_spike_timing_utils.py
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

from typing import Any, Dict, List, Mapping, Optional, Set, Union

import re

import sympy

from pynestml.meta_model.ast_function_call import ASTFunctionCall
from pynestml.meta_model.ast_model import ASTModel
from pynestml.meta_model.ast_node import ASTNode
from pynestml.meta_model.ast_variable import ASTVariable
from pynestml.symbols.predefined_functions import PredefinedFunctions
from pynestml.visitors.ast_higher_order_visitor import ASTHigherOrderVisitor


class NESTPreciseSpikeTimingUtils:
    r"""
    Analysis of a neuron model for code generation with precise (off-grid) spike timing.

    In precise spike timing mode, the generated neuron integrates its ODEs from event to event within each simulation timestep, rather than once per timestep. The events are: incoming spikes, at their precise (off-grid) times; and the times at which "timer" variables (see :py:meth:`get_timer_variables`) reach zero, such as the end of the refractory period. The ``update`` block is run once for each of these intervals (called "ministeps"), with the propagators of the analytic solver recomputed for the length of the ministep. At the end of each ministep, the conditions of the ``onCondition`` blocks are checked; if a condition became true during the ministep, the time at which this happened is located by bisection, and the ``onCondition`` block is run at that time. Outgoing spikes are emitted with their precise time.
    """

    TIMESTEP_SYMBOL = "__h"

    # function names in the ODE-toolbox output that should not be parsed as symbols
    _FUNCTION_NAMES = {"exp", "expm1", "log", "log10", "sin", "cos", "tan", "sinh", "cosh", "tanh", "asin", "acos", "atan", "erf", "erfc", "sqrt", "Abs", "Piecewise", "Min", "Max", "sign", "Heaviside"}
    _IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")

    @classmethod
    def is_precise_spike_timing_neuron(cls, option_value: Union[bool, List[str], None], neuron_name: str, neuron_name_without_suffix: Optional[str] = None) -> bool:
        r"""
        Determine whether code for the neuron with the given name should be generated with precise spike timing, based on the value of the ``precise_spike_timing`` code generator option (a boolean that applies to all neurons, or a list of neuron model names).
        """
        if not option_value:
            return False

        if isinstance(option_value, bool):
            return option_value

        if isinstance(option_value, str):
            option_value = [option_value]

        return neuron_name in option_value or (neuron_name_without_suffix is not None and neuron_name_without_suffix in option_value)

    @classmethod
    def _parse(cls, expr: str) -> sympy.Expr:
        local_dict = {name: sympy.Symbol(name) for name in cls._IDENTIFIER.findall(expr) if name not in cls._FUNCTION_NAMES}
        return sympy.parse_expr(expr, local_dict=local_dict)

    @classmethod
    def get_timer_variables(cls, analytic_solver: Optional[Mapping[str, Any]]) -> Dict[str, float]:
        r"""
        Find the "timer" variables in the analytic solver output from ODE-toolbox: state variables :math:`x` that are defined by an ODE with a negative constant right-hand side, such as ``refr_t' = -1``. Their solution is linear in time, :math:`x(t + h) = x(t) + c h` with :math:`c < 0`, so the time at which they reach zero is known in advance: :math:`-x(t) / c`.

        The variables are detected from the update expressions rather than from the model source, so that any way of writing a constant right-hand side is recognised: after substituting the propagators (and the helper expressions of common subexpression elimination), the update expression has to be of the form :math:`x + c h`, with :math:`c` a negative number.

        :return: a mapping from the name of each timer variable to its rate of change :math:`c`
        """
        if not analytic_solver:
            return {}

        definitions = {}
        cse = analytic_solver.get("cse", {})
        for name, expr in cse.get("propagators", {}).items():
            definitions[name] = cls._parse(expr)

        for name, expr in analytic_solver.get("propagators", {}).items():
            definitions[name] = cls._parse(expr)

        for name, expr in cse.get("update_expressions", {}).items():
            definitions[name] = cls._parse(expr)

        def substitute_definitions(expr: sympy.Expr) -> sympy.Expr:
            for _ in range(len(definitions) + 1):
                syms = [sym for sym in expr.free_symbols if sym.name in definitions]
                if not syms:
                    break

                expr = expr.xreplace({sym: definitions[sym.name] for sym in syms})

            return expr

        h = sympy.Symbol(cls.TIMESTEP_SYMBOL)
        timers = {}
        for var_name in analytic_solver["state_variables"]:
            x = sympy.Symbol(var_name)
            increment = substitute_definitions(cls._parse(analytic_solver["update_expressions"][var_name])) - x

            if not increment.free_symbols.issubset({h, x}):
                # depends on parameters or other state variables: not a timer (a cheap check before simplifying)
                continue

            increment = sympy.simplify(increment)
            if not increment.free_symbols.issubset({h}):
                continue

            rate = sympy.simplify(sympy.diff(increment, h))
            if not rate.is_number or sympy.simplify(increment - rate * h) != 0:
                continue

            rate = float(rate)
            if rate < 0.:
                timers[var_name] = rate

        return timers

    @classmethod
    def _collect_names(cls, node: ASTNode) -> Set[str]:
        r"""collect the names of all variables and called functions in an AST node (including inside function call arguments)"""
        names = set()

        def visit(_node):
            if isinstance(_node, ASTVariable):
                names.add(_node.get_complete_name())
            elif isinstance(_node, ASTFunctionCall):
                names.add(_node.get_name() + "()")

        node.accept(ASTHigherOrderVisitor(visit_funcs=visit))

        return names

    @classmethod
    def _collect_function_calls(cls, node: ASTNode) -> List[ASTFunctionCall]:
        calls = []

        def visit(_node):
            if isinstance(_node, ASTFunctionCall):
                calls.append(_node)

        node.accept(ASTHigherOrderVisitor(visit_funcs=visit))

        return calls

    @classmethod
    def get_timestep_dependent_internals(cls, model: ASTModel) -> List[str]:
        r"""
        Get the names of the internals that depend (directly, or via other internals) on the timestep ``__h``, in order of declaration. These are the propagators of the analytic solver and the helper expressions of common subexpression elimination that depend on ``__h``; they have to be recomputed for each ministep. The other internals, including the helper expressions that do not depend on ``__h``, are only computed once (when parameters change).
        """
        dependent = {cls.TIMESTEP_SYMBOL}
        names = []
        for block in model.get_internals_blocks():
            for decl in block.get_declarations():
                var_names = [var.get_complete_name() for var in decl.get_variables()]
                if cls.TIMESTEP_SYMBOL in var_names or decl.get_expression() is None:
                    continue

                used = cls._collect_names(decl.get_expression())
                if used & dependent or (PredefinedFunctions.TIME_TIMESTEP + "()") in used:
                    dependent.update(var_names)
                    names.extend(var_names)

        return names

    @classmethod
    def get_unsupported_features(cls, model: ASTModel, metadata: Mapping[str, Any], uses_numeric_solver: bool, propagators_are_state_dependent: bool, gap_junctions_enabled: bool) -> List[str]:
        r"""
        Check whether the model can be generated with precise spike timing.

        :return: a list of messages describing the features that are not supported (empty if the model is supported)
        """
        errors = []

        if uses_numeric_solver:
            errors.append("only ODEs that can be solved by the analytic solver (propagators) are supported, but the model requires a numeric solver")

        if propagators_are_state_dependent:
            errors.append("propagators that depend on state variables are not supported")

        if gap_junctions_enabled:
            errors.append("gap junctions are not supported")

        if model.has_delay_variables():
            errors.append("delay variables are not supported")

        if "paired_synapses" in metadata.keys() and metadata["paired_synapses"]:
            errors.append("neuron-synapse co-generation is not supported")

        if model.is_multisynapse_spikes() or any(port.has_vector_parameter() for port in model.get_spike_input_ports()):
            errors.append("vector (multisynapse) spiking input ports are not supported")

        if "delta_factors" in metadata.keys() and metadata["delta_factors"]:
            errors.append("spiking input ports that appear directly in ODEs (or convolutions with delta kernels) are not supported; use an onReceive block instead")

        for port_name, spike_updates in metadata.get("spike_updates", {}).items():
            for spike_update in spike_updates:
                if "__X__" not in spike_update.get_variable().get_name():
                    errors.append("spiking input port \"" + port_name + "\" updates the variable \"" + spike_update.get_variable().get_name() + "\" directly; use a convolution or an onReceive block instead")

        # the update block is run several times per timestep (once per ministep), and repeatedly for the same interval when locating the time of a threshold crossing, so it has to be free of side effects other than on the state variables
        for update_block in model.get_update_blocks():
            for call in cls._collect_function_calls(update_block):
                if call.get_name() == PredefinedFunctions.EMIT_SPIKE:
                    errors.append("emit_spike() cannot be called from the update block; move it to an onCondition block")
                elif call.get_name() in [PredefinedFunctions.RANDOM_NORMAL, PredefinedFunctions.RANDOM_UNIFORM, PredefinedFunctions.RANDOM_POISSON]:
                    errors.append("random number generating functions such as " + call.get_name() + "() cannot be called from the update block")

        # functions that refer to the simulation grid
        grid_calls = [call for call in cls._collect_function_calls(model) if call.get_name() in [PredefinedFunctions.TIME_RESOLUTION, PredefinedFunctions.TIME_STEPS]]
        for block in model.get_internals_blocks():
            for decl in block.get_declarations():
                if cls.TIMESTEP_SYMBOL in [var.get_complete_name() for var in decl.get_variables()] and decl.get_expression() is not None:
                    # the timestep symbol itself, added by NESTML
                    h_calls = cls._collect_function_calls(decl.get_expression())
                    grid_calls = [call for call in grid_calls if not any(call is h_call for h_call in h_calls)]

        for call in grid_calls:
            errors.append("the function " + call.get_name() + "() refers to the simulation grid, so it cannot be used; for instance, implement refractoriness by an ODE such as \"refr_t' = -1\" instead of counting steps")

        return list(dict.fromkeys(errors))    # remove duplicates, preserving order
