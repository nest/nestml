# -*- coding: utf-8 -*-
#
# constant_printer.py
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


class ConstantPrinter:
    r"""
    """

    def print_constant(self, node: Union[str, float, int]) -> str:
        """
        Converts a single handed over constant.
        :param node: a constant.
        :return: the corresponding string representation
        """
        if isinstance(node, int):
            return str(node)

        if isinstance(node, float):
            # ``repr()`` yields the shortest string that round-trips to exactly the same double, so full precision is retained without spurious digits (e.g. 1E-6 is printed as "1e-06" rather than "9.9999999999999995e-07"). The result always contains a decimal point or an exponent, so it is parsed as a floating-point literal.
            return repr(node)

        raise Exception("Cannot print constant (" + str(node) + ") of unknown type")
