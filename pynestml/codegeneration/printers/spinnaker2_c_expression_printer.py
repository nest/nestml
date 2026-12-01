# -*- coding: utf-8 -*-
#
# spinnaker2_c_expression_printer.py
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

from pynestml.codegeneration.printers.cpp_expression_printer import CppExpressionPrinter
from pynestml.meta_model.ast_expression_node import ASTExpressionNode
from pynestml.meta_model.ast_function_call import ASTFunctionCall
from pynestml.meta_model.ast_node_factory import ASTNodeFactory
from pynestml.meta_model.ast_simple_expression import ASTSimpleExpression
from pynestml.symbols.integer_type_symbol import IntegerTypeSymbol
from pynestml.utils.ast_source_location import ASTSourceLocation


class SpiNNaker2CExpressionPrinter(CppExpressionPrinter):
    r"""
    Expression printer for C code running on SpiNNaker2.

    Differs from the C++ expression printer in that all floating point arithmetic is done in single precision (``REAL``, which is ``float`` on SpiNNaker2), because double-precision arithmetic is emulated in software on the SpiNNaker2 ARM cores.
    """

    def _print_arithmetic_operator_expression(self, node: ASTExpressionNode) -> str:
        op = node.get_binary_operator()

        if op.is_pow_op:
            rhs_node = node.get_rhs()
            if isinstance(rhs_node, ASTSimpleExpression) and rhs_node.is_numeric_literal():
                exponent = rhs_node.get_numeric_literal()
                if isinstance(exponent, float) and exponent.is_integer():
                    exponent = int(exponent)

                if isinstance(exponent, int) and 0 <= exponent <= 4:
                    if exponent == 0:
                        return "1.0f"

                    lhs = "(" + self.print(node.get_lhs()) + ")"
                    return "(" + " * ".join(exponent * [lhs]) + ")"

            # make a dummy ASTFunctionCall so we can delegate this to the FunctionCallPrinter
            dummy_ast_function_call: ASTFunctionCall = ASTNodeFactory.create_ast_function_call(callee_name="pow", args=(node.get_lhs(), node.get_rhs()), source_position=ASTSourceLocation.get_added_source_position())
            return self._simple_expression_printer._function_call_printer.print(dummy_ast_function_call)

        if op.is_div_op:
            lhs = self.print(node.get_lhs())
            rhs = self.print(node.get_rhs())
            if isinstance(node.get_rhs(), ASTSimpleExpression) and node.get_rhs().is_numeric_literal() and type(node.get_rhs().get_numeric_literal()) in [int, float]:
                # make sure that division is always a floating point division, not C-style int division
                return lhs + " / ((REAL)(" + rhs + "))"

            return lhs + " / " + rhs

        if op.is_modulo_op:
            lhs = self.print(node.get_lhs())
            rhs = self.print(node.get_rhs())
            if isinstance(getattr(node.get_lhs(), "type", None), IntegerTypeSymbol) and isinstance(getattr(node.get_rhs(), "type", None), IntegerTypeSymbol):
                return lhs + " % " + rhs

            # ``%`` is only defined for integer types in C; use ``fmodf()`` for floating point operands
            return "fmodf(" + lhs + ", " + rhs + ")"

        return super()._print_arithmetic_operator_expression(node)
