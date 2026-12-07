# -*- coding: utf-8 -*-
#
# test_homogeneous_parameters.py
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

import os
import pytest

from pynestml.symbol_table.symbol_table import SymbolTable
from pynestml.symbols.predefined_functions import PredefinedFunctions
from pynestml.symbols.predefined_types import PredefinedTypes
from pynestml.symbols.predefined_units import PredefinedUnits
from pynestml.symbols.predefined_variables import PredefinedVariables
from pynestml.symbols.variable_symbol import BlockType
from pynestml.utils.ast_source_location import ASTSourceLocation
from pynestml.utils.ast_utils import ASTUtils
from pynestml.utils.logger import LoggingLevel, Logger
from pynestml.utils.model_parser import ModelParser
from pynestml.visitors.ast_parent_visitor import ASTParentVisitor
from pynestml.visitors.ast_symbol_table_visitor import ASTSymbolTableVisitor


class TestHomogeneousParameters:
    r"""Test that parameters specified as homogeneous are turned into common (homogeneous) parameters, also after the model has been cloned (as happens, for instance, during neuron/synapse co-generation)."""

    @pytest.fixture(scope="module", autouse=True)
    def setUp(self):
        PredefinedUnits.register_units()
        PredefinedTypes.register_types()
        PredefinedFunctions.register_functions()
        PredefinedVariables.register_variables()
        SymbolTable.initialize_symbol_table(ASTSourceLocation(start_line=0, start_column=0, end_line=0, end_column=0))
        Logger.init_logger(LoggingLevel.INFO)

    @pytest.mark.parametrize("clone", [False, True])
    def test_homogeneous_parameters(self, clone: bool):
        input_path = os.path.realpath(os.path.join(os.path.dirname(__file__), "nest_tests", "resources", "homogeneous_parameters_synapse.nestml"))
        model = ModelParser.parse_file(input_path).get_model_list()[0]

        if clone:
            model = model.clone()
            model.accept(ASTParentVisitor())
            model.accept(ASTSymbolTableVisitor())

        ASTUtils.update_blocktype_for_common_parameters(model, ["w", "a"])

        block_types = {sym.get_symbol_name(): sym.block_type for sym in model.get_parameter_symbols()}
        assert block_types == {"w": BlockType.COMMON_PARAMETERS,
                               "a": BlockType.COMMON_PARAMETERS,
                               "b": BlockType.PARAMETERS}

    def test_no_homogeneous_parameters(self):
        input_path = os.path.realpath(os.path.join(os.path.dirname(__file__), "nest_tests", "resources", "homogeneous_parameters_synapse.nestml"))
        model = ModelParser.parse_file(input_path).get_model_list()[0]

        ASTUtils.update_blocktype_for_common_parameters(model, [])

        block_types = {sym.get_symbol_name(): sym.block_type for sym in model.get_parameter_symbols()}
        assert block_types == {"w": BlockType.PARAMETERS,
                               "a": BlockType.PARAMETERS,
                               "b": BlockType.PARAMETERS}
