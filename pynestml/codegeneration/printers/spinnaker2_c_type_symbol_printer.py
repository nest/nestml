# -*- coding: utf-8 -*-
#
# spinnaker2_c_type_symbol_printer.py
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

from pynestml.codegeneration.printers.type_symbol_printer import TypeSymbolPrinter
from pynestml.symbols.boolean_type_symbol import BooleanTypeSymbol
from pynestml.symbols.error_type_symbol import ErrorTypeSymbol
from pynestml.symbols.integer_type_symbol import IntegerTypeSymbol
from pynestml.symbols.real_type_symbol import RealTypeSymbol
from pynestml.symbols.string_type_symbol import StringTypeSymbol
from pynestml.symbols.type_symbol import TypeSymbol
from pynestml.symbols.unit_type_symbol import UnitTypeSymbol
from pynestml.symbols.void_type_symbol import VoidTypeSymbol


class SpiNNaker2CTypeSymbolPrinter(TypeSymbolPrinter):
    r"""
    Returns a C type for a NESTML type, for C code running on SpiNNaker2.

    All types are mapped to 32-bit wide C types. This is required because the neuron parameters are written by the host (py-spinnaker2) as an array of 32-bit words, one word per parameter, so the layout of the C structs has to match.
    """

    def print(self, type_symbol: TypeSymbol) -> str:
        assert isinstance(type_symbol, TypeSymbol)

        if isinstance(type_symbol, (RealTypeSymbol, UnitTypeSymbol)):
            return "REAL"

        if isinstance(type_symbol, IntegerTypeSymbol):
            return "int32_t"

        if isinstance(type_symbol, BooleanTypeSymbol):
            return "uint32_t"    # not ``bool``, so that each parameter or state variable occupies exactly one 32-bit word

        if isinstance(type_symbol, VoidTypeSymbol):
            return "void"

        if isinstance(type_symbol, StringTypeSymbol):
            raise Exception("String type is not supported for the SpiNNaker2 target")

        if isinstance(type_symbol, ErrorTypeSymbol):
            return "ERROR"

        raise Exception("Unknown NESTML type: " + str(type_symbol))
