# -*- coding: utf-8 -*-
#
# test_nestml_printer.py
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

import math
import os
import sys
import pytest

from pynestml.codegeneration.printers.constant_printer import ConstantPrinter
from pynestml.codegeneration.printers.nestml_printer import NESTMLPrinter
from pynestml.symbol_table.symbol_table import SymbolTable
from pynestml.symbols.predefined_functions import PredefinedFunctions
from pynestml.symbols.predefined_types import PredefinedTypes
from pynestml.symbols.predefined_units import PredefinedUnits
from pynestml.symbols.predefined_variables import PredefinedVariables
from pynestml.utils.ast_source_location import ASTSourceLocation
from pynestml.utils.logger import LoggingLevel, Logger
from pynestml.utils.model_parser import ModelParser


class TestNESTMLPrinter:
    """
    Tests if NESTMLPrinter works as intended.
    """

    @pytest.fixture(scope="module", autouse=True)
    def setUp(self):
        PredefinedUnits.register_units()
        PredefinedTypes.register_types()
        PredefinedFunctions.register_functions()
        PredefinedVariables.register_variables()
        SymbolTable.initialize_symbol_table(ASTSourceLocation(start_line=0, start_column=0, end_line=0, end_column=0))
        Logger.init_logger(LoggingLevel.INFO)

    def test_block_with_variables_with_comments(self):
        block = "    # pre1\n" \
                "    state: # in\n" \
                "        # real pre\n" \
                "        # real pre2\n" \
                "        r real = 0\n"
        model = ModelParser.parse_model_body(block)
        model_printer = NESTMLPrinter()
        assert block == model_printer.print(model)

    def test_block_with_variables_with_in_comments(self):
        block = "    # pre1\n" \
                "    state:\n" \
                "        r real = 0 # in comment\n"
        model = ModelParser.parse_model_body(block)
        model_printer = NESTMLPrinter()
        assert block == model_printer.print(model)

    def test_block_with_variables_without_comments(self):
        block = "state:\n" \
                "    r real = 0\n"
        model = ModelParser.parse_block_with_variables(block)
        model_printer = NESTMLPrinter()
        assert block == model_printer.print(model)

    def test_block_with_variables_with_decorators(self):
        block = "parameters:\n" \
                "    a real = 0 @nest::delay\n" \
                "    b real = 0 @mechanism::channel\n"
        model = ModelParser.parse_block_with_variables(block)
        model_printer = NESTMLPrinter()
        assert block == model_printer.print(model)

    def test_assignment_with_comments(self):
        assignment = "# pre\n" \
                     "a = b # in\n"
        model = ModelParser.parse_stmts_body(assignment)
        model_printer = NESTMLPrinter()
        assert assignment == model_printer.print(model)

    def test_assignment_without_comments(self):
        assignment = "a = b\n"
        model = ModelParser.parse_assignment(assignment)
        model_printer = NESTMLPrinter()
        assert assignment == model_printer.print(model)

    def test_function_with_comments(self):
        t_function = "    # pre func\n" \
                     "    function test(Tau_1 ms) real: # in func\n" \
                     "        # decl pre\n" \
                     "        exact_integration_adjustment real = ((1 / Tau_2) - (1 / Tau_1)) * ms # decl in\n" \
                     "        return normalisation_factor\n"
        model = ModelParser.parse_model_body(t_function)
        model_printer = NESTMLPrinter()
        assert t_function == model_printer.print(model)

    def test_function_without_comments(self):
        t_function = "function test(Tau_1 ms) real:\n" \
                     "    exact_integration_adjustment real = ((1 / Tau_2) - (1 / Tau_1)) * ms\n" \
                     "    return normalisation_factor\n"
        model = ModelParser.parse_function(t_function)
        model_printer = NESTMLPrinter()
        assert t_function == model_printer.print(model)

    def test_function_call_with_comments(self):
        function_call = "# pre\n" \
                        "min(1, 2) # in\n"
        model = ModelParser.parse_stmts_body(function_call)
        model_printer = NESTMLPrinter()
        assert function_call == model_printer.print(model)

    def test_function_call_without_comments(self):
        function_call = "min(1, 2)\n"
        model = ModelParser.parse_stmt(function_call)
        model_printer = NESTMLPrinter()
        assert function_call == model_printer.print(model)

    def test_neuron_with_comments(self):
        neuron = "# pre\n" \
                 "model test: # in\n" \
                 "    parameters:\n" \
                 "        foo integer = 0\n"
        model = ModelParser.parse_nestml_compilation_unit(neuron)
        model_printer = NESTMLPrinter()
        assert neuron == model_printer.print(model)

    def test_neuron_with_docstring(self):
        neuron = "# hello, world\n" \
                 "# \n" \
                 "# 3.141592653589793\n" \
                 "model test:\n" \
                 "    parameters:\n" \
                 "        foo integer = 0\n"
        model = ModelParser.parse_nestml_compilation_unit(neuron)
        model_printer = NESTMLPrinter()
        assert neuron == model_printer.print(model)

    def test_declaration_with_comments(self):
        declaration = "# pre\n" \
                      "test mV = 10 mV # in\n"
        model = ModelParser.parse_stmts_body(declaration)
        model_printer = NESTMLPrinter()
        assert declaration == model_printer.print(model)

    def test_declaration_without_comments(self):
        declaration = "test mV = 10 mV\n"
        model = ModelParser.parse_declaration(declaration)
        model_printer = NESTMLPrinter()
        assert declaration == model_printer.print(model)

    def test_equations_block_with_comments(self):
        block = "    # pre\n" \
                "    equations: # in\n" \
                "        # pre1 v\n" \
                "        # pre2 v\n" \
                "        v' = -v / t\n"
        model = ModelParser.parse_model_body(block)
        model_printer = NESTMLPrinter()
        assert block == model_printer.print(model)

    def test_equations_block_without_comments(self):
        block = "equations:\n" \
                "    v' = -v / t\n"
        model = ModelParser.parse_equations_block(block)
        model_printer = NESTMLPrinter()
        assert block == model_printer.print(model)

    def test_for_stmt_with_comments(self):
        stmt = "# pre\n" \
               "for i in 10 - 3.14...10 + 3.14 step -1: # in\n" \
               "    j = j + 1\n"
        model = ModelParser.parse_stmts_body(stmt)
        model_printer = NESTMLPrinter()
        assert stmt == model_printer.print(model)

    def test_for_stmt_without_comments(self):
        stmt = "for i in 10 - 3.14...10 + 3.14 step -1: # in\n" \
               "    j += 1\n"
        model = ModelParser.parse_for_stmt(stmt)
        model_printer = NESTMLPrinter()
        assert stmt == model_printer.print(model)

    def test_while_stmt_with_comments(self):
        stmt = "# pre\n" \
               "while true: # in\n" \
               "    i += 1\n"
        model = ModelParser.parse_stmts_body(stmt)
        model_printer = NESTMLPrinter()
        assert stmt == model_printer.print(model)

    def test_while_stmt_without_comments(self):
        stmt = "while true:\n" \
               "    i -= 0.5\n"
        model = ModelParser.parse_while_stmt(stmt)
        model_printer = NESTMLPrinter()
        assert stmt == model_printer.print(model)

    def test_update_block_with_comments(self):
        block = "    # pre\n" \
                "    update: # in\n" \
                "        j = 0\n"
        model = ModelParser.parse_model_body(block)
        model_printer = NESTMLPrinter()
        assert block == model_printer.print(model)

    def test_update_block_without_comments(self):
        block = "update:\n" \
                "    j = 3\n"
        model = ModelParser.parse_update_block(block)
        model_printer = NESTMLPrinter()
        assert block == model_printer.print(model)

    def test_variable(self):
        var = "V_m"
        model = ModelParser.parse_variable(var)
        model_printer = NESTMLPrinter()
        assert var == model_printer.print(model)

    def test_unit_type(self):
        unit = "1/(mV*kg**2)"
        model = ModelParser.parse_unit_type(unit)
        model_printer = NESTMLPrinter()
        assert unit == model_printer.print(model)

    def test_unit_type_frac_float_exponent(self):
        unit = "1/(mV*kg**0.5)"
        model = ModelParser.parse_unit_type(unit)
        model_printer = NESTMLPrinter()
        assert unit == model_printer.print(model)

    def test_unit_type_frac_float_negative_exponent(self):
        unit = "1/(mV*kg**-0.5)"
        model = ModelParser.parse_unit_type(unit)
        model_printer = NESTMLPrinter()
        assert unit == model_printer.print(model)

    def test_unit_type_frac_exponent(self):
        unit = "1/(mV*kg**(1/2))"
        model = ModelParser.parse_unit_type(unit)
        model_printer = NESTMLPrinter()
        assert unit == model_printer.print(model)

    def test_unit_type_negative_frac_exponent(self):
        unit = "1/(mV*kg**-(1/2))"
        model = ModelParser.parse_unit_type(unit)
        model_printer = NESTMLPrinter()
        assert unit == model_printer.print(model)

    def test_unary_operator(self):
        ops = ["-", "+", "~"]
        for op in ops:
            model = ModelParser.parse_unary_operator(op)
            model_printer = NESTMLPrinter()
            assert op == model_printer.print(model)

    @pytest.mark.parametrize("value", [0.1,
                                       1. / 3.,
                                       math.pi,
                                       1E-6,
                                       0.1 + 0.2,
                                       1. + sys.float_info.epsilon,
                                       123456789.123456789,
                                       6.02214076E23,
                                       1E16,
                                       1.,
                                       100.,
                                       sys.float_info.min,    # smallest normal double
                                       5E-324,    # smallest subnormal double
                                       sys.float_info.max])
    def test_float_constant_round_trip(self, value: float):
        r"""Test that floating-point constants keep their full precision in a round trip from Python to NESTML and back"""
        model_printer = NESTMLPrinter()

        # Python float -> NESTML source text
        printed = ConstantPrinter().print_constant(value)

        # NESTML source text -> AST
        expr = ModelParser.parse_simple_expression(printed)
        assert expr.is_numeric_literal()
        assert isinstance(expr.get_numeric_literal(), float)
        assert expr.get_numeric_literal() == value

        # AST -> NESTML source text -> AST
        reprinted = model_printer.print(expr)
        assert reprinted == printed
        assert ModelParser.parse_simple_expression(reprinted).get_numeric_literal() == value
