# -*- coding: utf-8 -*-
#
# co_co_each_block_defined_at_most_once.py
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

from typing import Any, Dict, Optional

try:
    # Available in the standard library starting with Python 3.12
    from typing import override
except ImportError:
    # Fallback for Python 3.8 - 3.11
    from typing_extensions import override

from pynestml.cocos.co_co import CoCo
from pynestml.meta_model.ast_model import ASTModel
from pynestml.meta_model.ast_node import ASTNode
from pynestml.utils.logger import Logger, LoggingLevel
from pynestml.utils.messages import Messages


class CoCoEachBlockDefinedAtMostOnce(CoCo):
    """
    This context condition ensures that each block is defined at most once.

    An onReceive handler must also be unique for its input port or vector index.

    Not allowed:

    .. code:: nestml

       state:
           ...
       ...
       state:
           ...
    """

    @classmethod
    @override
    def check_co_co(cls, node: ASTNode, metadata: Optional[Dict[str, Dict[str, Any]]] = None):
        """
        Checks whether each block is define at most once.
        :param node: a single model instance.
        """
        assert isinstance(node, ASTModel), "This coco can only be called on ASTModels!"

        receive_ports = set()
        for block in node.get_on_receive_blocks():
            variable = block.get_input_port_variable()
            port = variable.get_name()
            if variable.has_vector_parameter():
                port = f"{port}[{variable.get_vector_parameter()}]"
            if port in receive_ports:
                code, message = Messages.get_block_not_defined_correctly(f'onReceive({port})', False)
                Logger.log_message(code=code, message=message, node=node, error_position=block.get_source_position(),
                                   log_level=LoggingLevel.ERROR)
            receive_ports.add(port)

        if len(node.get_state_blocks()) > 1:
            code, message = Messages.get_block_not_defined_correctly("State", False)
            Logger.log_message(code=code, message=message, node=node, error_position=node.get_source_position(),
                               log_level=LoggingLevel.ERROR)
        # check that update block is defined at most once
        if len(node.get_update_blocks()) > 1:
            code, message = Messages.get_block_not_defined_correctly("Update", False)
            Logger.log_message(code=code, message=message, node=node, error_position=node.get_source_position(),
                               log_level=LoggingLevel.ERROR)
        # check that parameters block is defined at most once
        if len(node.get_parameters_blocks()) > 1:
            code, message = Messages.get_block_not_defined_correctly("Parameters", False)
            Logger.log_message(code=code, message=message, node=node, error_position=node.get_source_position(),
                               log_level=LoggingLevel.ERROR)
        # check that internals block is defined at most once
        if len(node.get_internals_blocks()) > 1:
            code, message = Messages.get_block_not_defined_correctly("Internals", False)
            Logger.log_message(code=code, message=message, node=node, error_position=node.get_source_position(),
                               log_level=LoggingLevel.ERROR)
        # check that equations block is defined at most once
        if len(node.get_equations_blocks()) > 1:
            code, message = Messages.get_block_not_defined_correctly("Equations", False)
            Logger.log_message(code=code, message=message, node=node, error_position=node.get_source_position(),
                               log_level=LoggingLevel.ERROR)
        # check that input block is defined at most once
        if len(node.get_input_blocks()) > 1:
            code, message = Messages.get_block_not_defined_correctly("Input", False)
            Logger.log_message(code=code, message=message, node=node, error_position=node.get_source_position(),
                               log_level=LoggingLevel.ERROR)
        elif len(node.get_input_blocks()) == 0:
            code, message = Messages.get_block_not_defined_correctly("Input", True)
            Logger.log_message(code=code, message=message, node=node, error_position=node.get_source_position(),
                               log_level=LoggingLevel.WARNING)
        # check that output block is defined at most once
        if len(node.get_output_blocks()) > 1:
            code, message = Messages.get_block_not_defined_correctly("Output", False)
            Logger.log_message(code=code, message=message, node=node, error_position=node.get_source_position(),
                               log_level=LoggingLevel.ERROR)
        elif len(node.get_output_blocks()) == 0:
            code, message = Messages.get_block_not_defined_correctly("Output", True)
            Logger.log_message(code=code, message=message, node=node, error_position=node.get_source_position(),
                               log_level=LoggingLevel.WARNING)
