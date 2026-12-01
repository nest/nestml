# -*- coding: utf-8 -*-
#
# spinnaker2_c_function_call_printer.py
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

from typing import Tuple

from pynestml.codegeneration.printers.function_call_printer import FunctionCallPrinter
from pynestml.meta_model.ast_function_call import ASTFunctionCall
from pynestml.symbols.predefined_functions import PredefinedFunctions
from pynestml.utils.ast_utils import ASTUtils


class SpiNNaker2CFunctionCallPrinter(FunctionCallPrinter):
    r"""
    Printer for function calls in C syntax, for code running on SpiNNaker2.

    Mathematical functions are mapped onto their single-precision variants from ``<math.h>`` (for example, ``expf()`` instead of ``exp()``), as the SpiNNaker2 ARM cores only have a single-precision floating point unit.
    """

    def print_function_call(self, function_call: ASTFunctionCall) -> str:
        assert isinstance(function_call, ASTFunctionCall)
        function_name = function_call.get_name()

        if function_name == PredefinedFunctions.GET_WEIGHT:
            # On SpiNNaker2, the synaptic input to a neuron is accumulated per timestep (all spikes that arrive in the same timestep are summed). The weight is therefore the sum of the weights of all spikes that arrived at the port in the current timestep.
            return "(" + self._expression_printer.print(function_call.get_args()[0]) + ")"

        if function_name in [PredefinedFunctions.PRINT, PredefinedFunctions.PRINTLN]:
            return self._print_print_statement(function_call, newline=function_name == PredefinedFunctions.PRINTLN)

        format_string = self._print_function_call_format_string(function_call)

        if ASTUtils.needs_arguments(function_call):
            return format_string.format(*self._print_function_call_argument_list(function_call))

        return format_string

    def _print_function_call_format_string(self, function_call: ASTFunctionCall) -> str:
        function_name = function_call.get_name()

        if function_name in [PredefinedFunctions.TIME_RESOLUTION, PredefinedFunctions.TIME_TIMESTEP]:
            return "global_neuron_params.resolution"

        if function_name == PredefinedFunctions.TIME_STEPS:
            return "((int32_t) roundf(({!s}) / global_neuron_params.resolution))"

        if function_name == PredefinedFunctions.EMIT_SPIKE:
            return "nestml_emit_spike(neuron_index)"

        if function_name == PredefinedFunctions.RANDOM_NORMAL:
            return "(({0!s}) + ({1!s}) * gauss_randf())"

        if function_name == PredefinedFunctions.RANDOM_UNIFORM:
            return "(({0!s}) + (({1!s}) - ({0!s})) * uni_randf())"

        if function_name == PredefinedFunctions.RANDOM_POISSON:
            raise Exception("random_poisson() is not supported for the SpiNNaker2 target")

        if function_name == "Heaviside":    # Heaviside function is sometimes returned from sympy -- but is not a NESTML function
            return "((({0!s}) < 0) ? 0.0f : ((({0!s}) == 0) ? 0.5f : 1.0f))"

        if function_name == PredefinedFunctions.CLIP:
            # the arguments of this function must be swapped and are therefore [v_max, v_min, v]
            return "fminf({2!s}, fmaxf({1!s}, {0!s}))"

        if function_name == PredefinedFunctions.MAX:
            return "fmaxf({!s}, {!s})"

        if function_name == PredefinedFunctions.MIN:
            return "fminf({!s}, {!s})"

        if function_name == PredefinedFunctions.ABS:
            return "fabsf({!s})"

        if function_name == PredefinedFunctions.POW:
            return "powf({!s}, {!s})"

        if function_name == PredefinedFunctions.EXP:
            return "expf({!s})"

        if function_name == PredefinedFunctions.EXPM1:
            return "expm1f({!s})"

        if function_name == PredefinedFunctions.LN:
            return "logf({!s})"

        if function_name == PredefinedFunctions.LOG10:
            return "log10f({!s})"

        if function_name == PredefinedFunctions.COS:
            return "cosf({!s})"

        if function_name == PredefinedFunctions.SIN:
            return "sinf({!s})"

        if function_name == PredefinedFunctions.TAN:
            return "tanf({!s})"

        if function_name == PredefinedFunctions.COSH:
            return "coshf({!s})"

        if function_name == PredefinedFunctions.SINH:
            return "sinhf({!s})"

        if function_name == PredefinedFunctions.TANH:
            return "tanhf({!s})"

        if function_name == PredefinedFunctions.ERF:
            return "erff({!s})"

        if function_name == PredefinedFunctions.ERFC:
            return "erfcf({!s})"

        if function_name == PredefinedFunctions.CEIL:
            return "ceilf({!s})"

        if function_name == PredefinedFunctions.FLOOR:
            return "floorf({!s})"

        if function_name == PredefinedFunctions.ROUND:
            return "roundf({!s})"

        if function_name == "sqrt":    # not a predefined NESTML function, but can be returned by sympy
            return "sqrtf({!s})"

        if ASTUtils.needs_arguments(function_call):
            n_args = len(function_call.get_args())
            return function_name + "(" + ", ".join(["{!s}" for _ in range(n_args)]) + ")"

        return function_name + "()"

    def _print_function_call_argument_list(self, function_call: ASTFunctionCall) -> Tuple[str, ...]:
        return tuple([self._expression_printer.print(arg) for arg in function_call.get_args()])

    def _print_print_statement(self, function_call: ASTFunctionCall, newline: bool = False) -> str:
        r"""Print a ``print()`` or ``println()`` call as a call to ``log_info()``, which writes into the log region of the core (only if the population is run with debugging enabled). Variables referenced in the string (``{V_m}``) are not substituted."""
        stmt = function_call.get_args()[0].get_string()
        stmt = stmt[stmt.index("\"") + 1: stmt.rindex("\"")]    # remove the double quotes from the string
        stmt = stmt.replace("%", "%%")
        if newline:
            stmt += "\\n"

        return "log_info(\"" + stmt + "\")"
