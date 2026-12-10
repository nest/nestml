# -*- coding: utf-8 -*-
#
# spinnaker2_c_variable_printer.py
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

from __future__ import annotations

from pynestml.codegeneration.nest_unit_converter import NESTUnitConverter
from pynestml.codegeneration.printers.cpp_variable_printer import CppVariablePrinter
from pynestml.codegeneration.printers.expression_printer import ExpressionPrinter
from pynestml.meta_model.ast_external_variable import ASTExternalVariable
from pynestml.meta_model.ast_variable import ASTVariable
from pynestml.symbols.predefined_variables import PredefinedVariables
from pynestml.symbols.symbol import SymbolKind
from pynestml.symbols.unit_type_symbol import UnitTypeSymbol
from pynestml.symbols.variable_symbol import BlockType, VariableSymbol


class SpiNNaker2CVariablePrinter(CppVariablePrinter):
    r"""
    Variable printer for C code running on SpiNNaker2.

    The generated code keeps the per-neuron data in the following C variables (see the templates in ``resources_spinnaker2``):

    - ``neuron``: pointer to the ``neuron_t`` struct, which holds the state variables and the internal variables of one neuron,
    - ``neuron_params``: pointer to the ``neuron_params_t`` struct, which holds the parameters of one neuron (written by the host),
    - ``input``: pointer to the ``nestml_input_t`` struct, which holds the values of the input ports in the current timestep,
    - ``ode_state``: the state vector of the numeric ODE solver (only inside the right-hand side function of the ODE system).

    Parameters
    ----------
    with_origin
        If True, prefix variables with the struct they live in (for example, ``neuron->V_m``).
    print_numeric_state_as_ode_state
        If True, state variables that are integrated by the numeric solver are printed as elements of the ``ode_state[]`` array. Use this for printing the right-hand side of the ODEs.
    """

    STATE_ORIGIN = "neuron->"
    INTERNALS_ORIGIN = "neuron->"
    PARAMETERS_ORIGIN = "neuron_params->"
    INPUT_ORIGIN = "input->"

    def __init__(self, expression_printer: ExpressionPrinter, with_origin: bool = True, print_numeric_state_as_ode_state: bool = False) -> None:
        super().__init__(expression_printer)
        self.with_origin = with_origin
        self.print_numeric_state_as_ode_state = print_numeric_state_as_ode_state

    @classmethod
    def ode_state_index_name(cls, variable_name: str) -> str:
        r"""Name of the C enum constant that holds the index of a state variable in the ``ode_state[]`` array of the numeric solver."""
        return "NESTML_ODE_IDX_" + CppVariablePrinter._print_cpp_name(variable_name)

    def print_variable(self, variable: ASTVariable) -> str:
        assert isinstance(variable, ASTVariable)

        if isinstance(variable, ASTExternalVariable):
            raise Exception("The SpiNNaker2 target does not support external variables (variable \"" + str(variable) + "\")")

        if variable.get_name() == PredefinedVariables.E_CONSTANT:
            return "2.71828183f"

        if variable.get_name() == PredefinedVariables.PI_CONSTANT:
            return "3.14159265f"

        if variable.get_name() == PredefinedVariables.TIME_CONSTANT:
            # time at the start of the current timestep in ms; ``systicks`` counts the timesteps, starting at 0
            return "((REAL) systicks * global_neuron_params.resolution)"

        symbol = variable.get_scope().resolve_to_symbol(variable.get_complete_name(), SymbolKind.VARIABLE)
        assert symbol is not None, "Could not resolve symbol for variable \"" + str(variable) + "\""

        if variable.is_delay_variable() or symbol.has_delay_parameter():
            raise Exception("The SpiNNaker2 target does not support delay variables (variable \"" + str(variable) + "\")")

        if variable.has_vector_parameter() or symbol.has_vector_parameter():
            raise Exception("The SpiNNaker2 target does not support vector variables (variable \"" + str(variable) + "\")")

        if symbol.is_buffer() or symbol.is_input():
            return self._print_buffer_value(variable, symbol)

        if symbol.is_inline_expression:
            raise Exception("Inline expression \"" + str(variable) + "\" should have been expanded before code generation")

        assert not symbol.is_kernel(), "Cannot print kernel; kernel should have been converted during code generation"

        variable_name = CppVariablePrinter._print_cpp_name(variable.get_complete_name())

        if self.print_numeric_state_as_ode_state and symbol.is_state() and "_is_numeric" in dir(variable) and variable._is_numeric:
            # ``ode_state[]`` here is the state vector supplied by the numeric solver, not the state of the neuron
            return "ode_state[" + SpiNNaker2CVariablePrinter.ode_state_index_name(variable.get_complete_name()) + "]"

        if not self.with_origin:
            return variable_name

        return self._print_origin(symbol) + variable_name

    def _print_origin(self, symbol: VariableSymbol) -> str:
        if symbol.block_type == BlockType.STATE:
            return SpiNNaker2CVariablePrinter.STATE_ORIGIN

        if symbol.block_type in [BlockType.PARAMETERS, BlockType.COMMON_PARAMETERS]:
            return SpiNNaker2CVariablePrinter.PARAMETERS_ORIGIN

        if symbol.block_type == BlockType.INTERNALS:
            return SpiNNaker2CVariablePrinter.INTERNALS_ORIGIN

        # local variables (declared inside update, onReceive, onCondition blocks or functions)
        return ""

    def _print_buffer_value(self, variable: ASTVariable, symbol: VariableSymbol) -> str:
        r"""Print the value of an input port in the current timestep."""
        s = SpiNNaker2CVariablePrinter.INPUT_ORIGIN + CppVariablePrinter._print_cpp_name(symbol.get_symbol_name())

        if symbol.is_continuous_input_port() and isinstance(symbol.get_type_symbol(), UnitTypeSymbol):
            units_conversion_factor = NESTUnitConverter.get_factor(symbol.get_type_symbol().unit.unit)
            if not units_conversion_factor == 1:
                s = "(" + self._expression_printer._simple_expression_printer._constant_printer.print_constant(float(units_conversion_factor)) + " * " + s + ")"

        return s
