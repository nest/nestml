# -*- coding: utf-8 -*-
#
# spinnaker2_c_constant_printer.py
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

from typing import Union

import math

from pynestml.codegeneration.printers.constant_printer import ConstantPrinter


class SpiNNaker2CConstantPrinter(ConstantPrinter):
    r"""
    Constant printer for C code running on SpiNNaker2.

    The SpiNNaker2 ARM cores have a single-precision floating point unit; double-precision arithmetic is emulated in software and is therefore very slow. Floating point literals are hence printed as single-precision literals (with an ``f`` suffix), so that expressions are evaluated in single precision.
    """

    def print_constant(self, node: Union[str, float, int]) -> str:
        if isinstance(node, bool):
            return "1" if node else "0"

        if isinstance(node, float):
            if math.isnan(node):
                return "NAN"

            if math.isinf(node):
                return "INFINITY" if node > 0 else "(-INFINITY)"

            return super().print_constant(node) + "f"

        return super().print_constant(node)
