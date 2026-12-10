# -*- coding: utf-8 -*-
#
# spinnaker2_python_parameter_variable_printer.py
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

from pynestml.codegeneration.printers.variable_printer import VariablePrinter
from pynestml.meta_model.ast_variable import ASTVariable
from pynestml.symbols.predefined_variables import PredefinedVariables
from pynestml.symbols.symbol import SymbolKind


class SpiNNaker2PythonParameterVariablePrinter(VariablePrinter):
    r"""
    Variable printer for the Python (host) side of the SpiNNaker2 target.

    Used to print the default values of parameters, which may refer to other parameters. Parameters are printed as entries of a dictionary named ``params``, for example, ``params["E_L"]``.
    """

    def print_variable(self, variable: ASTVariable) -> str:
        assert isinstance(variable, ASTVariable)

        if variable.get_name() == PredefinedVariables.E_CONSTANT:
            return "math.e"

        if variable.get_name() == PredefinedVariables.PI_CONSTANT:
            return "math.pi"

        symbol = variable.get_scope().resolve_to_symbol(variable.get_complete_name(), SymbolKind.VARIABLE)
        if symbol is None or not symbol.is_parameters():
            raise Exception("Default value of a parameter can only refer to other parameters (variable \"" + str(variable) + "\")")

        return "params[\"" + variable.get_complete_name() + "\"]"
