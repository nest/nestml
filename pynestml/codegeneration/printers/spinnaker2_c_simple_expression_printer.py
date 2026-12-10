# -*- coding: utf-8 -*-
#
# spinnaker2_c_simple_expression_printer.py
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

from pynestml.codegeneration.printers.c_simple_expression_printer import CSimpleExpressionPrinter
from pynestml.meta_model.ast_node import ASTNode


class SpiNNaker2CSimpleExpressionPrinter(CSimpleExpressionPrinter):
    r"""
    Printer for ASTSimpleExpressions in C syntax for SpiNNaker2.

    Compared to the base class, implicit unit conversion factors are printed using the constant printer, so that they become single-precision floating point literals.
    """

    def print(self, node: ASTNode) -> str:
        factor = node.get_implicit_conversion_factor()
        if factor and not factor == 1:
            return "(" + self._constant_printer.print_constant(float(factor)) + " * (" + self._print(node) + "))"

        return self._print(node)
