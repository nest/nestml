# -*- coding: utf-8 -*-
#
# co_co_on_receive_block_unique_per_port.py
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

from pynestml.cocos.co_co import CoCo
from pynestml.meta_model.ast_model import ASTModel
from pynestml.utils.logger import LoggingLevel, Logger
from pynestml.utils.messages import Messages


class CoCoOnReceiveBlockUniquePerPort(CoCo):
    r"""
    This context condition ensures that there is at most one ``onReceive`` block per input port. Each element of a vector input port counts as a separate port.

    Not allowed:

    .. code:: nestml

       onReceive(spikes):
           ...

       onReceive(spikes):
           ...
    """

    @classmethod
    def check_co_co(cls, node: ASTModel):
        ports = set()
        for block in node.get_on_receive_blocks():
            port = str(block.get_input_port_variable())
            if port in ports:
                code, message = Messages.get_on_receive_block_not_unique(port)
                Logger.log_message(code=code, message=message, node=node, error_position=block.get_source_position(), log_level=LoggingLevel.ERROR)
            ports.add(port)
