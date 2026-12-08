"""Test the onReceive uniqueness check with parsed scalar and vector ports."""

import unittest

from antlr4 import CommonTokenStream, InputStream

from pynestml.cocos.co_co_each_block_defined_at_most_once import CoCoEachBlockDefinedAtMostOnce
from pynestml.generated.PyNestMLLexer import PyNestMLLexer
from pynestml.generated.PyNestMLParser import PyNestMLParser
from pynestml.symbols.predefined_types import PredefinedTypes
from pynestml.symbols.predefined_units import PredefinedUnits
from pynestml.utils.logger import Logger, LoggingLevel
from pynestml.visitors.ast_builder_visitor import ASTBuilderVisitor


class TestOnReceiveCoCo(unittest.TestCase):
    def check_handlers(self, ports, expected_errors):
        source = """model Example:
    state:
        x integer = 0
    input:
        a[2] <- spike
        b <- spike
    output:
        spike
"""
        for port in ports:
            source += f"    onReceive({port}):\n        x += 1\n"

        Logger.init_logger(LoggingLevel.NO)
        PredefinedUnits.register_units()
        PredefinedTypes.register_types()
        stream = CommonTokenStream(PyNestMLLexer(InputStream(source)))
        stream.fill()
        parser = PyNestMLParser(stream)
        model = ASTBuilderVisitor(stream.tokens).visit(parser.model())

        self.assertEqual(parser.getNumberOfSyntaxErrors(), 0)
        CoCoEachBlockDefinedAtMostOnce.check_co_co(model)
        self.assertEqual(len(Logger.get_messages(model, LoggingLevel.ERROR)), expected_errors)

    def test_single_handler(self):
        self.check_handlers(["b"], 0)

    def test_distinct_vector_indices(self):
        self.check_handlers(["a[0]", "a[1]"], 0)

    def test_duplicate_scalar_handler(self):
        self.check_handlers(["b", "b"], 1)

    def test_duplicate_vector_index(self):
        self.check_handlers(["a[0]", "a[1]", "a[0]"], 1)
