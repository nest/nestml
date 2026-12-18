# -*- coding: utf-8 -*-
#
# messages.py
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

from __future__ import annotations

from typing import List, Tuple, Union

from collections.abc import Iterable
from enum import Enum

from pynestml.meta_model.ast_inline_expression import ASTInlineExpression
from pynestml.meta_model.ast_expression import ASTExpression
from pynestml.meta_model.ast_function import ASTFunction
from pynestml.meta_model.ast_function_call import ASTFunctionCall
from pynestml.meta_model.ast_simple_expression import ASTSimpleExpression
from pynestml.symbols.type_symbol import TypeSymbol


class MessageCode(Enum):
    """
    A mapping between codes and the corresponding messages.
    """
    START_PROCESSING_FILE = 0
    FUNCTION_CALL_TYPE_ERROR = 2
    TYPE_NOT_DERIVABLE = 3
    IMPLICIT_CAST = 4
    CAST_NOT_POSSIBLE = 5
    TYPE_DIFFERENT_FROM_EXPECTED = 6
    ADD_SUB_TYPE_MISMATCH = 7
    NO_VARIABLE_FOUND = 9
    SPIKE_INPUT_PORT_TYPE_NOT_DEFINED = 10
    MODEL_CONTAINS_ERRORS = 11
    START_PROCESSING_MODEL = 12
    CODE_SUCCESSFULLY_GENERATED = 13
    MODULE_SUCCESSFULLY_GENERATED = 14
    NO_CODE_GENERATED = 15
    VARIABLE_USED_BEFORE_DECLARATION = 16
    VARIABLE_DEFINED_RECURSIVELY = 17
    VALUE_ASSIGNED_TO_BUFFER = 18
    ARG_NOT_SPIKE_INPUT = 20
    NUMERATOR_NOT_ONE = 21
    ORDER_NOT_DECLARED = 22
    BLOCK_NOT_CORRECT = 24
    VARIABLE_NOT_IN_STATE_BLOCK = 25
    WRONG_NUMBER_OF_ARGS = 26
    NO_RHS = 27
    SEVERAL_LHS = 28
    FUNCTION_REDECLARED = 29
    FUNCTION_NOT_DECLARED = 30
    NO_ODE = 31
    NO_INIT_VALUE = 32
    MODEL_REDECLARED = 33
    NEST_COLLISION = 34
    KERNEL_OUTSIDE_CONVOLVE = 35
    NAME_COLLISION = 36
    TYPE_NOT_SPECIFIED = 37
    NO_TYPE_ALLOWED = 38
    NO_ASSIGNMENT_ALLOWED = 39
    NOT_A_VARIABLE = 40
    MULTIPLE_KEYWORDS = 41
    VECTOR_IN_NON_VECTOR = 42
    VARIABLE_REDECLARED = 43
    SOFT_INCOMPATIBILITY = 44
    HARD_INCOMPATIBILITY = 45
    NO_RETURN = 46
    NOT_LAST_STATEMENT = 47
    SYMBOL_NOT_RESOLVED = 48
    SYNAPSE_SOLVED_BY_GSL = 49
    TYPE_MISMATCH = 50
    NEURON_SOLVED_BY_GSL = 52
    NO_UNIT = 53
    NOT_NEUROSCIENCE_UNIT = 54
    INTERNAL_WARNING = 55
    OPERATION_NOT_DEFINED = 56
    INPUT_PATH_NOT_FOUND = 58
    LEXER_ERROR = 59
    PARSER_ERROR = 60
    UNKNOWN_TARGET = 61
    VARIABLE_WITH_SAME_NAME_AS_UNIT = 62
    ANALYSING_TRANSFORMING_MODEL = 63
    ODE_NEEDS_CONSISTENT_UNITS = 64
    TEMPLATED_ARG_TYPES_INCONSISTENT = 65
    MODULE_NAME_INFO = 66
    TARGET_PATH_INFO = 67
    ODE_FUNCTION_NEEDS_CONSISTENT_UNITS = 68
    DELTA_FUNCTION_CANNOT_BE_MIXED = 69
    UNKNOWN_TYPE = 70
    ASTDATATYPE_TYPE_SYMBOL_COULD_NOT_BE_DERIVED = 71
    KERNEL_WRONG_TYPE = 72
    KERNEL_IV_WRONG_TYPE = 73
    EMIT_SPIKE_FUNCTION_BUT_NO_OUTPUT_PORT = 74
    NO_FILES_IN_INPUT_PATH = 75
    STATE_VARIABLES_NOT_INITIALZED = 76
    EQUATIONS_DEFINED_BUT_INTEGRATE_ODES_NOT_CALLED = 77
    TEMPLATE_ROOT_PATH_CREATED = 78
    VECTOR_PARAMETER_WRONG_BLOCK = 79
    VECTOR_PARAMETER_WRONG_TYPE = 80
    VECTOR_PARAMETER_WRONG_SIZE = 81
    PRIORITY_DEFINED_FOR_ONLY_ONE_EVENT_HANDLER = 82
    REPEATED_PRIORITY_VALUE = 83
    DELAY_VARIABLE = 84
    INPUT_PORT_SIZE_NOT_INTEGER = 86
    INPUT_PORT_SIZE_NOT_GREATER_THAN_ZERO = 87
    INSTALL_PATH_INFO = 88
    CREATING_INSTALL_PATH = 89
    CREATING_TARGET_PATH = 90
    INTEGRATE_ODES_WRONG_ARG = 91
    ASSIGNING_TO_INLINE = 92
    CM_NO_GATING_VARIABLES = 100
    CM_FUNCTION_MISSING = 101
    CM_VARIABLES_NOT_DECLARED = 102
    CM_FUNCTION_BAD_NUMBER_ARGS = 103
    CM_FUNCTION_BAD_RETURN_TYPE = 104
    CM_VARIABLE_NAME_MULTI_USE = 105
    CM_NO_VALUE_ASSIGNMENT = 106
    SYNS_BAD_BUFFER_COUNT = 107
    CM_NO_V_COMP = 108
    MECHS_DICTIONARY_INFO = 109
    VOID_FUNCTION_ON_RHS = 110
    NON_CONSTANT_EXPONENT = 111
    RESOLUTION_FUNC_USED = 112
    TIMESTEP_FUNCTION_LEGALLY_USED = 113
    RANDOM_FUNCTIONS_LEGALLY_USED = 114
    EXPONENT_MUST_BE_INTEGER = 115
    EMIT_SPIKE_OUTPUT_PORT_TYPE_DIFFERS = 116
    CONTINUOUS_OUTPUT_PORT_MAY_NOT_HAVE_ATTRIBUTES = 117
    INTEGRATE_ODES_ARG_HIGHER_ORDER = 118
    DELAY_VARIABLE_NOT_SPECIFIED = 119
    WEIGHT_VARIABLE_NOT_SPECIFIED = 120
    DELAY_VARIABLE_NOT_FOUND = 121
    WEIGHT_VARIABLE_NOT_FOUND = 122
    CM_VAR_MULTIUSE = 123
    CM_INVALID_CONVOLUTION_BUFFER = 124
    UNKNOWN_NEURON_SYNAPSE_PAIR_MODEL = 125
    CM_UNRESOLVED_FUNCTION_DEPENDENCY = 126
    CM_UNRESOLVED_VARIABLE_DEPENDENCY = 127
    CONVOLVE_NEEDS_BUFFER_PARAMETER = 128
    CM_INTEGRATE_ODES_IGNORED = 129
    CM_FASTEXP_ACCURACY_WARNING = 130
    NOT_ALLOWED_TO_ASSIGN_TO_A_UNIT_TYPE = 131
    VARIABLE_USED_AS_A_UNIT = 132
    NO_SOLITARY_PHYSICAL_UNITS = 133
    SPIKING_INPUT_PORT_NAME_ILLEGALLY_USED = 134
    NEST_RANDOM_FUNCTIONS_LEGALLY_USED = 135
    VARIABLE_DEFINITION_IN_PARAMETERS_BLOCK_NOT_ALLOWED_TO_REFER_TO_STATE_BLOCK = 136
    VARIABLE_DEFINITION_IN_PARAMETERS_BLOCK_NOT_ALLOWED_TO_REFER_TO_INTERNALS_BLOCK = 137
    VARIABLE_DEFINITION_IN_INTERNALS_BLOCK_NOT_ALLOWED_TO_REFER_TO_STATE_BLOCK = 138
    HOMOGENEOUS_PARAMETER_NOT_FOUND = 139
    NEST_T_SPIKE_VARIABLE = 140
    PRECISE_SPIKE_TIMING = 141
    PRECISE_SPIKE_TIMING_UNSUPPORTED = 142


class Messages:
    """
    This class contains a collection of error messages which enables a centralized maintaining and modifications of
    those.
    """

    @classmethod
    def get_start_processing_file(cls, file_path: str) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that processing of a file has started
        :param file_path: the path to the file
        :return: message code tuple
        """
        message = "Start processing \"" + file_path + "\"!"
        return MessageCode.START_PROCESSING_FILE, message

    @classmethod
    def get_input_path_not_found(cls, path) -> Tuple[MessageCode, str]:
        message = "Input path (\"%s\") not found!" % (path)
        return MessageCode.INPUT_PATH_NOT_FOUND, message

    @classmethod
    def get_unknown_target_platform(cls, target: str) -> Tuple[MessageCode, str]:
        message = "Unknown target: \"" + target + "\""
        return MessageCode.UNKNOWN_TARGET, message

    @classmethod
    def get_no_code_generated(cls) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that no code will be generated on this run.
        :return: a message
        """
        message = "No target specified: no code will be generated"
        return MessageCode.NO_CODE_GENERATED, message

    @classmethod
    def get_lexer_error(cls, msg) -> Tuple[MessageCode, str]:
        message = "Error occurred during lexing: " + msg
        return MessageCode.LEXER_ERROR, message

    @classmethod
    def get_parser_error(cls, msg) -> Tuple[MessageCode, str]:
        message = "Error occurred during parsing: " + msg
        return MessageCode.PARSER_ERROR, message

    @classmethod
    def get_binary_operation_not_defined(cls, lhs, operator, rhs) -> Tuple[MessageCode, str]:
        message = "Operation %s %s %s is not defined!" % (lhs, operator, rhs)
        return MessageCode.OPERATION_NOT_DEFINED, message

    @classmethod
    def get_binary_operation_type_could_not_be_derived(
            cls, lhs, operator, rhs, lhs_type, rhs_type) -> Tuple[MessageCode, str]:
        message = "The type of the expression (left-hand side = \"%s\"; binary operator = \"%s\"; right-hand side = \"%s\") could not be derived: left-hand side has type \"%s\" whereas right-hand side has type \"%s\"!" % (
            lhs, operator, rhs, lhs_type, rhs_type)
        return MessageCode.TYPE_MISMATCH, message

    @classmethod
    def get_unary_operation_not_defined(cls, operator, term) -> Tuple[MessageCode, str]:
        message = "Operation %s%s is not defined!" % (operator, term)
        return MessageCode.OPERATION_NOT_DEFINED, message

    @classmethod
    def get_convolve_needs_buffer_parameter(cls) -> Tuple[MessageCode, str]:
        message = "Convolve requires a buffer variable as second parameter!"
        return MessageCode.CONVOLVE_NEEDS_BUFFER_PARAMETER, message

    @classmethod
    def get_implicit_magnitude_conversion(cls, lhs, rhs, conversion_factor) -> Tuple[MessageCode, str]:
        message = "Implicit magnitude conversion from %s to %s with factor %s " % (
            lhs.print_symbol(), rhs.print_symbol(), conversion_factor)
        return MessageCode.IMPLICIT_CAST, message

    @classmethod
    def get_function_call_implicit_cast(
            cls,
            arg_nr: int,
            function_call,
            expected_type,
            got_type,
            castable: bool = False) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that an implicit cast has been performed.
        :param arg_nr: the number of the argument which is cast
        :param function_call: a single function call
        :param expected_type: the expected type
        :param got_type: the got-type
        :param castable: is the type castable
        :return: a message
        """
        if not castable:
            message = str(arg_nr) + ". argument of function-call \"%s\" at is wrongly typed! Expected \"%s\"," \
                                    " found \"%s\"!" % (function_call.get_name(), got_type.print_symbol(),
                                                        expected_type.print_symbol())
        else:
            message = str(arg_nr) + ". argument of function-call \"%s\" is wrongly typed! " \
                                    "Implicit cast from \"%s\" to \"%s\"." % (function_call.get_name(),
                                                                              got_type.print_symbol(),
                                                                              expected_type.print_symbol())
        return MessageCode.FUNCTION_CALL_TYPE_ERROR, message

    @classmethod
    def get_type_could_not_be_derived(cls, rhs: Union[ASTExpression, ASTSimpleExpression]) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that the type of the rhs rhs could not be derived.
        :param rhs: an rhs
        :return: a message
        """
        message = "Type of \"%s\" could not be derived!" % rhs
        return MessageCode.TYPE_NOT_DERIVABLE, message

    @classmethod
    def get_implicit_cast_rhs_to_lhs(cls, rhs_type: str, lhs_type: str) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that the type of the lhs does not correspond to the one of the rhs, but the rhs
        can be cast down to lhs type.
        :param rhs_type: the type of the rhs
        :param lhs_type: the type of the lhs
        :return: a message
        """
        message = "Implicit casting from (compatible) type \"%s\" to \"%s\"." % (
            rhs_type, lhs_type)
        return MessageCode.IMPLICIT_CAST, message

    @classmethod
    def get_different_type_rhs_lhs(
            cls,
            rhs_expression: Union[ASTExpression, ASTSimpleExpression],
            lhs_expression: Union[ASTExpression, ASTSimpleExpression],
            rhs_type: TypeSymbol,
            lhs_type: TypeSymbol) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that the type of the lhs does not correspond to the one of the rhs and can not
        be cast down to a common type.
        :param rhs_expression: the rhs rhs
        :param lhs_expression: the lhs rhs
        :param rhs_type: the type of the rhs
        :param lhs_type: the type of the lhs
        :return: a message
        """
        message = "Type of lhs \"%s\" does not correspond to rhs \"%s\"! LHS: \"%s\", RHS: \"%s\"!" % (
            lhs_expression, rhs_expression, lhs_type.print_symbol(), rhs_type.print_symbol())
        return MessageCode.CAST_NOT_POSSIBLE, message

    @classmethod
    def get_type_different_from_expected(cls, expected_type, got_type) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that the received type is different from the expected one.
        :param expected_type: the expected type
        :param got_type: the actual type
        :return: a message
        """
        message = "Actual type different from expected. Expected: \"%s\", got: \"%s\"!" % (
            expected_type.print_symbol(), got_type.print_symbol())
        return MessageCode.TYPE_DIFFERENT_FROM_EXPECTED, message

    @classmethod
    def get_no_variable_found(cls, variable_name: str) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that a variable has not been found.
        :param variable_name: the name of the variable
        :return: a message
        """
        message = "No variable \"%s\" found!" % variable_name
        return MessageCode.NO_VARIABLE_FOUND, message

    @classmethod
    def get_input_port_type_not_defined(cls, input_port_name: str) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that a input_port type has not been defined, thus nS is assumed.
        :param input_port_name: a input_port name
        :return: a message
        """
        message = "No type declared for spiking input port \"%s\"!" % input_port_name
        return MessageCode.SPIKE_INPUT_PORT_TYPE_NOT_DEFINED, message

    @classmethod
    def get_model_contains_errors(cls, model_name: str) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that a model contains errors thus no code is generated.
        :param model_name: the name of the model
        :return: a message
        """
        message = "Model \"" + model_name + "\" contains errors. No code generated!"
        return MessageCode.MODEL_CONTAINS_ERRORS, message

    @classmethod
    def get_start_processing_model(cls, model_name: str) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that the processing of a model is started.
        :param model_name: the name of the model
        :return: a message
        """
        message = "Starts processing of the model \"" + model_name + "\""
        return MessageCode.START_PROCESSING_MODEL, message

    @classmethod
    def get_code_generated(cls, model_name: str, path: str) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that code has been successfully generated for a model in a certain path.
        :param model_name: the name of the model.
        :param path: the path to the file
        :return: a message
        """
        message = "Successfully generated code for the model: \"" + model_name + "\" in: \"" + path + "\" !"
        return MessageCode.CODE_SUCCESSFULLY_GENERATED, message

    @classmethod
    def get_module_generated(cls, path: str) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that a module has been successfully generated.
        :param path: the path to the generated file
        :return: a message
        """
        message = "Successfully generated NEST module code in \"" + path + "\" !"
        return MessageCode.MODULE_SUCCESSFULLY_GENERATED, message

    @classmethod
    def get_variable_used_before_declaration(cls, variable_name: str) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that a variable is used before declaration.
        :param variable_name: a variable name
        :return: a message
        """
        message = "Variable \"%s\" used before declaration!" % variable_name
        return MessageCode.VARIABLE_USED_BEFORE_DECLARATION, message

    @classmethod
    def get_variable_not_defined(cls, variable_name: str) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that a variable is not defined .
        :param variable_name: a variable name
        :return: a message
        """
        message = "Variable \"%s\" not defined!" % variable_name
        return MessageCode.NO_VARIABLE_FOUND, message

    @classmethod
    def get_variable_defined_recursively(cls, variable_name: str) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that a variable is defined recursively.
        :param variable_name: a variable name
        :return: a message
        """
        message = "Variable \"%s\" defined recursively!" % variable_name
        return MessageCode.VARIABLE_DEFINED_RECURSIVELY, message

    @classmethod
    def get_value_assigned_to_buffer(cls, buffer_name: str) -> Tuple[MessageCode, str]:
        """
        Returns a message indicating that a value has been assigned to a buffer.
        :param buffer_name: a buffer name
        :return: a message
        """
        message = "Value assigned to buffer \"%s\"!" % buffer_name
        return MessageCode.VALUE_ASSIGNED_TO_BUFFER, message

    @classmethod
    def get_first_arg_not_kernel_or_equation(cls, func_name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that the first argument of an rhs is not an equation or kernel.
        :param func_name: the name of the function
        :return: a message
        """
        message = "First argument of \"%s\" not a kernel or equation!" % func_name
        return MessageCode.ARG_NOT_KERNEL_OR_EQUATION, message

    @classmethod
    def get_second_arg_not_a_spike_port(cls, func_name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that the second argument of the NESTML convolve() call is not a spiking input port.
        :param func_name: the name of the function
        :return: a message
        """
        message = "Second argument of \"%s\" not a spiking input port!" % func_name
        return MessageCode.ARG_NOT_SPIKE_INPUT, message

    @classmethod
    def get_wrong_numerator(cls, unit: str) -> Tuple[MessageCode, str]:
        """
        Indicates that the numerator of a unit is not 1.
        :param unit: the name of the unit
        :return: a message
        """
        message = "Numeric numerator of unit \"%s\" not 1!" % unit
        return MessageCode.NUMERATOR_NOT_ONE, message

    @classmethod
    def get_order_not_declared(cls, lhs: str) -> Tuple[MessageCode, str]:
        """
        Indicates that the order has not been declared.
        :param lhs: the name of the variable
        :return: a message
        """
        message = "Order of differential equation for %s is not declared!" % lhs
        return MessageCode.ORDER_NOT_DECLARED, message

    @classmethod
    def get_block_not_defined_correctly(cls, block: str, missing: bool) -> Tuple[MessageCode, str]:
        """
        Indicates that a given block has been defined several times or non.
        :param block: the name of the block which is not defined or defined multiple times.
        :param missing: True if missing, False if multiple times.
        :return: a message
        """
        if missing:
            message = block + " block not defined!"
        else:
            message = block + " block defined more than once!"

        return MessageCode.BLOCK_NOT_CORRECT, message

    @classmethod
    def get_equation_var_not_in_state_block(cls, variable_name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that a variable in the equations block is not defined in the state block.
        :param variable_name: the name of the variable of an equation which is not defined in an equations block
        :return: a message
        """
        message = "ODE left-hand side variable \"%s\" not defined in state block!" % variable_name
        return MessageCode.VARIABLE_NOT_IN_STATE_BLOCK, message

    @classmethod
    def get_wrong_number_of_args(cls, function_call: str, expected: int, got: int) -> Tuple[MessageCode, str]:
        """
        Indicates that a wrong number of arguments has been provided to the function call.
        :param function_call: a function call name
        :param expected: the expected number of arguments
        :param got: the given number of arguments
        :return: a message
        """
        message = "Wrong number of arguments in function-call \"%s\"! Expected \"%s\", found \"%s\"." % (function_call, expected, got)
        return MessageCode.WRONG_NUMBER_OF_ARGS, message

    @classmethod
    def get_no_rhs(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that no right-hand side has been declared for the given variable.
        :param name: the name of the rhs variable
        :return: a message
        """
        message = "Function variable \"%s\" has no right-hand side!" % name
        return MessageCode.NO_RHS, message

    @classmethod
    def get_several_lhs(cls, names: List[str]) -> Tuple[MessageCode, str]:
        """
        Indicates that several left hand sides have been defined.
        :param names: a list of variables
        :return: a message
        """
        message = "Function declared with several variables (%s)!" % names
        return MessageCode.SEVERAL_LHS, message

    @classmethod
    def get_function_redeclared(cls, name: str, predefined: bool) -> Tuple[MessageCode, str]:
        """
        Indicates that a function has been redeclared.
        :param name: the name of the function which has been redeclared.
        :param predefined: True if function is predefined, otherwise False.
        :return: a message
        """
        if predefined:
            message = "Predefined function \"%s\" redeclared!" % name
        else:
            message = "Function \"%s\" redeclared!" % name

        return MessageCode.FUNCTION_REDECLARED, message

    @classmethod
    def get_no_ode(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that no ODE has been defined for a variable inside the state block.
        :param name: the name of the variable which does not have a defined ode
        :return: a message
        """
        message = "Variable \"%s\" not provided with an ODE!" % name
        return MessageCode.NO_ODE, message

    @classmethod
    def get_no_init_value(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that no initial value has been provided for a given variable.
        :param name: the name of the variable which does not have a initial value
        :return: a message
        """
        message = "Initial value of ode variable \"%s\" not provided!" % name
        return MessageCode.NO_INIT_VALUE, message

    @classmethod
    def get_model_redeclared(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that a model has been redeclared.
        :param name: the name of the model which has been redeclared.
        :return: a message
        """
        message = "Model \"%s\" redeclared!" % name
        return MessageCode.MODEL_REDECLARED, message

    @classmethod
    def get_nest_collision(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that a collision between a user defined function and a nest function occurred.
        :param name: the name of the function which collides to nest
        :return: a message
        """
        message = "Function \"%s\" collides with NEST namespace!" % name
        return MessageCode.NEST_COLLISION, message

    @classmethod
    def get_kernel_outside_convolve(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that a kernel variable has been used outside a convolve call.
        :param name: the name of the kernel
        :return: message
        """
        message = "Kernel \"%s\" used outside convolve!" % name
        return MessageCode.KERNEL_OUTSIDE_CONVOLVE, message

    @classmethod
    def get_compilation_unit_name_collision(cls, name: str, art1: str, art2: str) -> Tuple[MessageCode, str]:
        """
        Indicates that a name collision with the same model inside two artifacts.
        :param name: the name of the model which leads to collision
        :param art1: the first artifact name
        :param art2: the second artifact name
        :return: a message
        """
        message = "Name collision of \"%s\" in \"%s\" and \"%s\"!" % (
            name, art1, art2)
        return MessageCode.NAME_COLLISION, message

    @classmethod
    def get_data_type_not_specified(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that for a given element no type has been specified.
        :param name: the name of the variable for which a type has not been specified.
        :return: a message
        """
        message = "Data type of \"%s\" at not specified!" % name
        return MessageCode.TYPE_NOT_SPECIFIED, message

    @classmethod
    def get_not_type_allowed(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that a type for the given element is not allowed.
        :param name: the name of the element for which a type is not allowed.
        :return: a message
        """
        message = "No data type allowed for \"%s\"!" % name
        return MessageCode.NO_TYPE_ALLOWED, message

    @classmethod
    def get_assignment_not_allowed(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that an assignment to the given element is not allowed.
        :param name: the name of variable to which an assignment is not allowed.
        :return: a message
        """
        message = "Assignment to \"%s\" not allowed!" % name
        return MessageCode.NO_ASSIGNMENT_ALLOWED, message

    @classmethod
    def get_not_a_variable(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that a given name does not represent a variable.
        :param name: the name of the variable
        :return: a message
        """
        message = "\"%s\" not a variable!" % name
        return MessageCode.NOT_A_VARIABLE, message

    @classmethod
    def get_multiple_keywords(cls, keyword: str) -> Tuple[MessageCode, str]:
        """
        Indicates that a buffer has been declared with multiple keywords of the same type, e.g., inhibitory inhibitory
        :param keyword: the keyword which has been used multiple times
        :return: a message
        """
        message = "Buffer specified with multiple \"%s\" keywords!" % keyword
        return MessageCode.MULTIPLE_KEYWORDS, message

    @classmethod
    def get_vector_in_non_vector(cls, vector: str, non_vector: str) -> Tuple[MessageCode, str]:
        """
        Indicates that a vector has been used in a non-vector declaration.
        :param vector: the vector variable
        :param non_vector: the non-vector lhs
        :return: a message
        """
        message = "Vector value \"%s\" used in a non-vector declaration of variables \"%s\"!" % (
            vector, non_vector)
        return MessageCode.VECTOR_IN_NON_VECTOR, message

    @classmethod
    def get_variable_redeclared(cls, name: str, predefined: bool) -> Tuple[MessageCode, str]:
        """
        Indicates that a given variable has been redeclared. A redeclaration can happen with user defined
        functions or with predefined functions (second parameter).
        :param name: the name of the variable
        :param predefined: True if a pre-defined variable has been redeclared, otherwise False.
        :return: a message
        """
        if predefined:
            message = "Predefined variable \"%s\" redeclared!" % name
        else:
            message = "Variable \"%s\" redeclared !" % name

        return MessageCode.VARIABLE_REDECLARED, message

    @classmethod
    def get_no_return(cls) -> Tuple[MessageCode, str]:
        """
        Indicates that a given function has no return statement although required.
        :return: a message
        """
        message = "Return statement expected!"
        return MessageCode.NO_RETURN, message

    @classmethod
    def get_not_last_statement(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that given statement is not the last statement in a block, e.g., in the case that a return
        statement is not the last statement.
        :param name: the statement.
        :return: a message
        """
        message = "\"%s\" not the last statement!" % name
        return MessageCode.NOT_LAST_STATEMENT, message

    @classmethod
    def get_function_not_declared(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that a function, which is not declared, has been used.
        :param name: the name of the function.
        :return: a message
        """
        message = "Function \"%s\" is not declared!" % name
        return MessageCode.FUNCTION_NOT_DECLARED, message

    @classmethod
    def get_could_not_resolve(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that the handed over name could not be resolved to a symbol.
        :param name: the name which could not be resolved
        :return: a message
        """
        message = "Could not resolve symbol \"%s\"!" % name
        return MessageCode.SYMBOL_NOT_RESOLVED, message

    @classmethod
    def get_unit_does_not_exist(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that a unit does not exist.
        :param name: the name of the unit.
        :return: a new code,message tuple
        """
        message = "Unit does not exist (%s)." % name
        return MessageCode.NO_UNIT, message

    @classmethod
    def get_not_neuroscience_unit_used(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that a non-neuroscientific unit, e.g., kg, has been used. Those units can not be converted to
        a corresponding representation in the simulation and are therefore represented by the factor 1.
        :param name: the name of the variable
        :return: a nes code,message tuple
        """
        message = "Not convertible unit \"%s\" used, 1 assumed as factor!" % name
        return MessageCode.NOT_NEUROSCIENCE_UNIT, message

    @classmethod
    def get_ode_needs_consistent_units(cls, name: str, differential_order: int, lhs_type, rhs_type) -> Tuple[MessageCode, str]:
        message = "ODE definition for \""
        if differential_order > 1:
            message += "d^" + str(differential_order) + " " + \
                name + " / dt^" + str(differential_order) + "\""
        if differential_order > 0:
            message += "d " + name + " / dt\""
        else:
            message += "\"" + str(name) + "\""
        message += " has inconsistent units: expected \"" + \
            lhs_type.print_symbol() + "\", got \"" + rhs_type.print_symbol() + "\""
        return MessageCode.ODE_NEEDS_CONSISTENT_UNITS, message

    @classmethod
    def get_ode_function_needs_consistent_units(cls, name: str, declared_type, expression_type) -> Tuple[MessageCode, str]:
        message = "ODE function definition for \"" + name + "\" has inconsistent units: expected \"" + \
            declared_type.print_symbol() + "\", got \"" + expression_type.print_symbol() + "\""
        return MessageCode.ODE_FUNCTION_NEEDS_CONSISTENT_UNITS, message

    @classmethod
    def get_variable_with_same_name_as_type(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that a variable has been declared with the same name as a physical unit, e.g. "V mV"
        :param name: the name of the variable
        :return: a tuple containing message code and message text
        """
        message = "Variable \"%s\" has the same name as a physical unit!" % name
        return MessageCode.VARIABLE_WITH_SAME_NAME_AS_UNIT, message

    @classmethod
    def get_start_code_generation(cls, name: str) -> Tuple[MessageCode, str]:
        """
        Indicates start of code generation
        :param name: the name of the model
        :return: a code, message tuple
        """
        message = "Starting code generation for model \"%s\"" % name
        return MessageCode.ANALYSING_TRANSFORMING_MODEL, message

    @classmethod
    def get_assigning_to_inline(cls) -> Tuple[MessageCode, str]:
        """
        Cannot assign to inline expression
        :return: a code, message tuple
        """
        message = "Cannot assign to inline expression."
        return MessageCode.ASSIGNING_TO_INLINE, message

    @classmethod
    def templated_arg_types_inconsistent(cls, function_name, failing_arg_idx, other_args_idx, failing_arg_type_str, other_type_str) -> Tuple[MessageCode, str]:
        """
        For templated function arguments, indicates inconsistency between (formal) template argument types and actual derived types.
        :param name: the name of the model
        :return: a code, message tuple
        """
        message = "In function \"" + function_name + "\": actual derived type of templated parameter " + \
            str(failing_arg_idx + 1) + " is \"" + failing_arg_type_str + "\", which is inconsistent with that of parameter(s) " + \
            ", ".join([str(_ + 1) for _ in other_args_idx]) + \
            ", which has/have type \"" + other_type_str + "\""
        return MessageCode.TEMPLATED_ARG_TYPES_INCONSISTENT, message

    @classmethod
    def delta_function_cannot_be_mixed(cls) -> Tuple[MessageCode, str]:
        """
        Delta function cannot be mixed with expressions.
        """
        message = "delta function cannot be mixed with expressions"
        return MessageCode.DELTA_FUNCTION_CANNOT_BE_MIXED, message

    @classmethod
    def delta_function_one_arg(cls, deltafunc: ASTFunctionCall) -> Tuple[MessageCode, str]:
        """
        Delta function takes exactly one argument.
        :param deltafunc: the delta function node
        """
        message = "delta function takes exactly one argument (time *t*); instead found " + ", ".join([
            str(arg) for arg in deltafunc.get_args()])
        return MessageCode.DELTA_FUNCTION_CANNOT_BE_MIXED, message

    @classmethod
    def unknown_type(cls, provided_type_str: str) -> Tuple[MessageCode, str]:
        """
        Unknown type or unit literal.
        :param provided_type_str: the provided type as a string
        """
        message = "Unknown type or unit literal: \"" + provided_type_str + "\""
        return MessageCode.UNKNOWN_TYPE, message

    @classmethod
    def astdatatype_type_symbol_could_not_be_derived(cls) -> Tuple[MessageCode, str]:
        """
        Type symbol could not be derived.
        """
        message = "ASTDataType type symbol could not be derived"
        return MessageCode.ASTDATATYPE_TYPE_SYMBOL_COULD_NOT_BE_DERIVED, message

    @classmethod
    def get_emit_spike_function_but_no_output_port(cls) -> Tuple[MessageCode, str]:
        """
        Indicates that an emit_spike() function was called, but no spiking output port has been defined.
        :return: a (code, message) tuple
        """
        message = "emit_spike() function was called, but no spiking output port has been defined!"
        return MessageCode.EMIT_SPIKE_FUNCTION_BUT_NO_OUTPUT_PORT, message

    @classmethod
    def get_kernel_wrong_type(cls,
                              kernel_name: str,
                              differential_order: int,
                              actual_type: str) -> Tuple[MessageCode,
                                                         str]:
        """
        Returns a message indicating that the type of a kernel is wrong.
        :param kernel_name: the name of the kernel
        :param differential_order: differential order of the kernel left-hand side, e.g. 2 if the kernel is g""
        :param actual_type: the name of the actual type that was found in the model
        """
        if differential_order == 0:
            expected_type_str = "real or int"
        else:
            assert differential_order > 0
            expected_type_str = "s**-%d" % differential_order

        message = "Kernel \"%s\" was found to be of type \"%s\" (should be %s)!" % (kernel_name, actual_type, expected_type_str)

        return MessageCode.KERNEL_WRONG_TYPE, message

    @classmethod
    def get_kernel_iv_wrong_type(cls,
                                 iv_name: str,
                                 actual_type: str,
                                 expected_type: str) -> Tuple[MessageCode,
                                                              str]:
        """
        Returns a message indicating that the type of a kernel initial value is wrong.
        :param iv_name: the name of the state variable with an initial value
        :param actual_type: the name of the actual type that was found in the model
        :param expected_type: the name of the type that was expected
        """
        message = "Initial value \"%s\" was found to be of type \"%s\" (should be %s)!" % (
            iv_name, actual_type, expected_type)
        return MessageCode.KERNEL_IV_WRONG_TYPE, message

    @classmethod
    def get_no_files_in_input_path(cls, path: str) -> Tuple[MessageCode, str]:
        message = "No files found matching \"*.nestml\" in provided input path \"" + path + "\""
        return MessageCode.NO_FILES_IN_INPUT_PATH, message

    @classmethod
    def get_state_variables_not_initialized(cls, var_name: str) -> Tuple[MessageCode, str]:
        message = "The variable \"%s\" is not initialized." % var_name
        return MessageCode.STATE_VARIABLES_NOT_INITIALZED, message

    @classmethod
    def get_equations_defined_but_integrate_odes_not_called(cls) -> Tuple[MessageCode, str]:
        message = "Equations defined but integrate_odes() not called"
        return MessageCode.EQUATIONS_DEFINED_BUT_INTEGRATE_ODES_NOT_CALLED, message

    @classmethod
    def get_template_root_path_created(cls, templates_root_dir: str) -> Tuple[MessageCode, str]:
        message = "Given template root path is not an absolute path. " \
                  "Creating the absolute path with default templates directory \"" + \
            templates_root_dir + "\""
        return MessageCode.TEMPLATE_ROOT_PATH_CREATED, message

    @classmethod
    def get_vector_parameter_wrong_block(cls, var, block) -> Tuple[MessageCode, str]:
        message = "The vector parameter \"" + var + "\" is declared in the wrong block \"" + block + "\". " \
                  "The vector parameter can only be declared in parameters or internals block."
        return MessageCode.VECTOR_PARAMETER_WRONG_BLOCK, message

    @classmethod
    def get_vector_parameter_wrong_type(cls, var) -> Tuple[MessageCode, str]:
        message = "The vector parameter \"" + var + "\" is of the wrong type. " \
                  "The vector parameter can be only of type integer."
        return MessageCode.VECTOR_PARAMETER_WRONG_TYPE, message

    @classmethod
    def get_vector_parameter_wrong_size(cls, var, value) -> Tuple[MessageCode, str]:
        message = "The vector parameter \"" + var + "\" has value \"" + value + "\" " \
                  "which is less than or equal to 0."
        return MessageCode.VECTOR_PARAMETER_WRONG_SIZE, message

    @classmethod
    def get_priority_defined_for_only_one_receive_block(cls, event_handler_port_name: str) -> Tuple[MessageCode, str]:
        message = "Priority defined for only one event handler (" + event_handler_port_name + ")"
        return MessageCode.PRIORITY_DEFINED_FOR_ONLY_ONE_EVENT_HANDLER, message

    @classmethod
    def get_repeated_priorty_value(cls) -> Tuple[MessageCode, str]:
        message = "Priority values for event handlers need to be unique"
        return MessageCode.REPEATED_PRIORITY_VALUE, message

    @classmethod
    def get_function_is_delay_variable(cls, func) -> Tuple[MessageCode, str]:
        message = "Function \"" + func + "\" is not a function but a delay variable."
        return MessageCode.DELAY_VARIABLE, message

    @classmethod
    def get_no_gating_variables(
            cls,
            cm_inline_expr: ASTInlineExpression,
            ion_channel_name: str) -> Tuple[MessageCode, str]:
        """
        Indicates that if you defined an inline expression inside the equations block
        that uses no kernels / has no convolution calls
        then then there must be at least one variable name that ends with _{x}
        For example an inline "Na" must have at least one variable ending with "_Na"
        :return: a message
        """

        message = "No gating variables found inside declaration of \"" + \
            cm_inline_expr.variable_name + "\", "
        message += "\nmeaning no variable ends with the suffix \"_" + \
            ion_channel_name + "\" here. "
        message += "This suffix indicates that a variable is a gating variable. "
        message += "At least one gating variable is expected to exist."

        return MessageCode.CM_NO_GATING_VARIABLES, message

    @classmethod
    def get_cm_inline_expression_variable_used_mulitple_times(
            cls,
            cm_inline_expr: ASTInlineExpression,
            bad_variable_name: str,
            ion_channel_name: str) -> Tuple[MessageCode, str]:
        message = "Variable name \"" + bad_variable_name + \
            "\" seems to be used multiple times"
        message += "\" inside inline expression \"" + cm_inline_expr.variable_name + "\". "
        message += "\nVariables are not allowed to occur multiple times here."

        return MessageCode.CM_VARIABLE_NAME_MULTI_USE, message

    @classmethod
    def get_expected_cm_function_missing(
            cls,
            ion_channel_name: str,
            variable_name: str,
            function_name: str) -> Tuple[MessageCode, str]:
        message = "Implementation of a function called \"" + function_name + "\" not found. "
        message += "It is expected because of variable \"" + \
            variable_name + "\" in the ion channel \"" + ion_channel_name + "\""
        return MessageCode.CM_FUNCTION_MISSING, message

    @classmethod
    def get_expected_cm_function_wrong_args_count(
            cls, ion_channel_name: str, variable_name, astfun: ASTFunction) -> Tuple[MessageCode, str]:
        message = "Function \"" + astfun.name + \
            "\" is expected to have exactly one Argument. "
        message += "It is related to variable \"" + variable_name + \
            "\" in the ion channel \"" + ion_channel_name + "\""
        return MessageCode.CM_FUNCTION_BAD_NUMBER_ARGS, message

    @classmethod
    def get_expected_cm_function_bad_return_type(
            cls, ion_channel_name: str, astfun: ASTFunction) -> Tuple[MessageCode, str]:
        message = "\"" + ion_channel_name + "\" channel function \"" + \
            astfun.name + "\" must return real. "
        return MessageCode.CM_FUNCTION_BAD_RETURN_TYPE, message

    @classmethod
    def get_expected_cm_variables_missing_in_blocks(cls,
                                                    missing_variable_to_proper_block: Iterable,
                                                    expected_variables_to_reason: dict) -> Tuple[MessageCode, str]:
        message = "The following variables not found:\n"
        for missing_var, proper_location in missing_variable_to_proper_block.items():
            message += "Variable with name \"" + missing_var
            message += "\" not found but expected to exist inside of " + \
                proper_location + " because of position "
            message += str(
                expected_variables_to_reason[missing_var].get_source_position()) + "\n"
        return MessageCode.CM_VARIABLES_NOT_DECLARED, message

    @classmethod
    def get_cm_variable_value_missing(cls, varname: str) -> Tuple[MessageCode, str]:
        message = "The following variable has no value assinged: " + varname + "\n"
        return MessageCode.CM_NO_VALUE_ASSIGNMENT, message

    @classmethod
    def get_v_comp_variable_value_missing(cls, neuron_name: str, missing_variable_name) -> Tuple[MessageCode, str]:
        message = "Missing state variable \"" + missing_variable_name
        message += "\" inside of neuron \"" + neuron_name + "\". "
        message += "When generating code for the NEST compartmental platform, such variable must be declared in the state block.\n"
        message += "This variable represents the dynamically calculated value of membrane potential "
        message += "and should be utilized in your equations for voltage activated ion channels."
        return MessageCode.CM_NO_V_COMP, message

    @classmethod
    def get_syns_bad_buffer_count(cls, buffers: set, synapse_name: str) -> Tuple[MessageCode, str]:
        message = "Synapse `\"%s\" uses the following input buffers: %s" % (
            synapse_name, buffers)
        message += " However exactly one spike input buffer aside the self_spikes buffer is allowed per synapse."
        return MessageCode.SYNS_BAD_BUFFER_COUNT, message

    @classmethod
    def get_input_port_size_not_integer(cls, port_name: str) -> Tuple[MessageCode, str]:
        message = "The size of the input port " + port_name + " is not of integer type."
        return MessageCode.INPUT_PORT_SIZE_NOT_INTEGER, message

    @classmethod
    def get_input_port_size_not_greater_than_zero(cls, port_name: str) -> Tuple[MessageCode, str]:
        message = "The size of the input port " + port_name + " must be greater than zero."
        return MessageCode.INPUT_PORT_SIZE_NOT_GREATER_THAN_ZERO, message

    @classmethod
    def get_target_path_info(cls, target_dir: str) -> Tuple[MessageCode, str]:
        message = "Target platform code will be generated in directory: \"" + target_dir + "\""
        return MessageCode.TARGET_PATH_INFO, message

    @classmethod
    def get_install_path_info(cls, install_path: str) -> Tuple[MessageCode, str]:
        message = "Target platform code will be installed in directory: \"" + install_path + "\""
        return MessageCode.INSTALL_PATH_INFO, message

    @classmethod
    def get_creating_target_path(cls, target_path: str) -> Tuple[MessageCode, str]:
        message = "Creating target directory: \"" + target_path + "\""
        return MessageCode.CREATING_TARGET_PATH, message

    @classmethod
    def get_creating_install_path(cls, install_path: str) -> Tuple[MessageCode, str]:
        message = "Creating installation directory: \"" + install_path + "\""
        return MessageCode.CREATING_INSTALL_PATH, message

    @classmethod
    def get_integrate_odes_wrong_arg(cls, arg: str) -> Tuple[MessageCode, str]:
        message = "Parameter provided to integrate_odes() function is not a state variable: \"" + arg + "\""
        return MessageCode.INTEGRATE_ODES_WRONG_ARG, message

    @classmethod
    def get_integrate_odes_arg_higher_order(cls, arg: str) -> Tuple[MessageCode, str]:
        message = "Parameter provided to integrate_odes() function is a state variable of higher order: \"" + arg + "\""
        return MessageCode.INTEGRATE_ODES_ARG_HIGHER_ORDER, message

    @classmethod
    def get_integrate_odes_ignored_in_compartmental(cls) -> Tuple[MessageCode, str]:
        message = "integrate_odes() has no effect for the NEST compartmental target; " \
                  "ODEs are integrated implicitly. The call is accepted for model " \
                  "compatibility and will be ignored."
        return MessageCode.CM_INTEGRATE_ODES_IGNORED, message

    @classmethod
    def get_cm_fastexp_accuracy_warning(cls) -> Tuple[MessageCode, str]:
        message = "The NEST compartmental fast exponential option uses a bounded exponential approximation. " \
                  "Spike shape is not necessarily preserved; see " \
                  "tests/nest_compartmental_tests/test__fastexp_accuracy.py \n" \
                  "For spike-time accuracy, benchmark your own model " \
                  "against a standard-exponential reference; see " \
                  "tests/nest_compartmental_tests/test__fastexp_spike_timing_sweep.py for an example."
        return MessageCode.CM_FASTEXP_ACCURACY_WARNING, message

    @classmethod
    def get_mechs_dictionary_info(cls, chan_info, recs_info, conc_info, con_in_info, syns_info, global_info) -> Tuple[MessageCode, str]:
        message = ""
        message += "chan_info:\n" + chan_info + "\n"
        message += "recs_info:\n" + recs_info + "\n"
        message += "conc_info:\n" + conc_info + "\n"
        message += "con_in_info:\n" + con_in_info + "\n"
        message += "syns_info:\n" + syns_info + "\n"
        message += "global_info:\n" + global_info + "\n"

        return MessageCode.MECHS_DICTIONARY_INFO, message

    @classmethod
    def cm_shared_variables_not_allowed(cls, varname: str, mech_names: list):
        message = "Multiple mechanisms ("
        it = iter(mech_names)
        for mech_name in mech_names:
            message += mech_name
            if mech_name == next(it, None):
                message += ", "
        message += ") are referencing the same variable: '" + varname + "'"

        return MessageCode.CM_VAR_MULTIUSE, message

    @classmethod
    def cm_non_self_spike_convolution_in_mech(cls, mech_name: str, mech_type: str):
        message = ("Only convolutions with buffer self_spikes are allowed in mechanisms of type '" + mech_type + "' but are contained in '" + mech_name + "'.")

        return MessageCode.CM_INVALID_CONVOLUTION_BUFFER, message

    @classmethod
    def get_fixed_timestep_func_used(cls) -> Tuple[MessageCode, str]:
        message = "Model contains a call to fixed-timestep functions (``resolution()`` and/or ``steps()``). This restricts the model to being compatible only with fixed-timestep simulators. Consider eliminating ``resolution()`` and ``steps()`` from the model, and using ``timestep()`` instead."
        return MessageCode.RESOLUTION_FUNC_USED, message

    @classmethod
    def get_void_function_on_rhs(cls, function_name: str) -> Tuple[MessageCode, str]:
        r"""
        Construct an error message indicating that a void function cannot be used on a RHS.
        :param function_name: the offending function
        :return: the error message
        """
        message = "Function " + function_name + " with the return-type \"void\" cannot be used in expressions."
        return MessageCode.VOID_FUNCTION_ON_RHS, message

    @classmethod
    def get_timestep_function_legally_used(cls) -> Tuple[MessageCode, str]:
        message = "``timestep()`` function may appear only inside the ``update`` block."
        return MessageCode.TIMESTEP_FUNCTION_LEGALLY_USED, message

    @classmethod
    def get_ternary_mismatch(cls, if_true_text: str, if_not_text: str) -> Tuple[MessageCode, str]:
        r"""
        construct an error message indicating that an a comparison operation has incompatible operands
        :param if_true_text: plain text of the positive branch of the ternary operator
        :param if_not_text: plain text of the negative branch of the ternary operator
        :return: the error message
        """
        message = "Mismatched conditional alternatives " + if_true_text + " and " + if_not_text + "-> Assuming real."

        return MessageCode.TYPE_DIFFERENT_FROM_EXPECTED, message

    @classmethod
    def get_mismatch(cls) -> Tuple[MessageCode, str]:
        r"""
        construct an error message indicating that an a comparison operation has incompatible operands
        :return: the error message
        """
        message = "The ternary operator condition must be boolean."

        return MessageCode.TYPE_DIFFERENT_FROM_EXPECTED, message

    @classmethod
    def get_comparison(cls, message_code: MessageCode) -> Tuple[MessageCode, str]:
        r"""
        construct an error message indicating that an a comparison operation has incompatible operands
        :return: the error message
        """
        message = "Operands of logical comparison operator not compatible."

        return message_code, message

    @classmethod
    def get_unit_base(cls) -> Tuple[MessageCode, str]:
        """
        construct an error message indicating that a non-int type was given as exponent to a unit type
        :return: the error message
        """
        message = "With a Unit base, the exponent must be an integer."

        return MessageCode.EXPONENT_MUST_BE_INTEGER, message

    @classmethod
    def get_non_constant_exponent(cls) -> Tuple[MessageCode, str]:
        """
        construct an error message indicating that the exponent given to a unit base is not a constant value
        :return: the error message
        """
        message = "Cannot calculate value of exponent. Must be a constant value!"

        return MessageCode.NON_CONSTANT_EXPONENT, message

    @classmethod
    def get_random_functions_legally_used(cls, name: str) -> Tuple[MessageCode, str]:
        message = "The function \"" + name + "\" can only be used in the update, onReceive, or onCondition blocks, or as part of initialisation expressions of state, parameters or internals."
        return MessageCode.RANDOM_FUNCTIONS_LEGALLY_USED, message

    @classmethod
    def get_nest_random_functions_legally_used(cls, name: str) -> Tuple[MessageCode, str]:
        message = "When generating code for NEST Simulator, the function \"" + name + "\" can only be used in the update, onReceive, or onCondition blocks."
        return MessageCode.NEST_RANDOM_FUNCTIONS_LEGALLY_USED, message

    @classmethod
    def get_nest_random_functions_legally_used(cls, name: str) -> Tuple[MessageCode, str]:
        message = "When generating code for NEST Simulator, the function \"" + name + "\" can only be used in the update, onReceive, or onCondition blocks."
        return MessageCode.NEST_RANDOM_FUNCTIONS_LEGALLY_USED, message

    @classmethod
    def get_nest_t_spike_variable(cls, name: str) -> Tuple[MessageCode, str]:
        message = "When generating code for NEST Simulator, variables in neuron models may not be named \"" + name + "\", as this name is reserved by NEST (it holds the time of the last spike emitted by a neuron). Please rename the variable."
        return MessageCode.NEST_T_SPIKE_VARIABLE, message

    @classmethod
    def get_continuous_output_port_cannot_have_attributes(cls) -> Tuple[MessageCode, str]:
        message = "continuous time output port may not have attributes."
        return MessageCode.CONTINUOUS_OUTPUT_PORT_MAY_NOT_HAVE_ATTRIBUTES, message

    @classmethod
    def get_weight_variable_not_specified(cls) -> Tuple[MessageCode, str]:
        message = "Weight variable is not specified for synapse model. Please see https://nestml.readthedocs.io/en/latest/running/running_nest.html#dendritic-delays"

        return MessageCode.WEIGHT_VARIABLE_NOT_SPECIFIED, message

    @classmethod
    def get_delay_variable_not_found(cls, variable_name: str) -> Tuple[MessageCode, str]:
        message = "Delay variable \"" + variable_name + "\" not found in synapse. Please see https://nestml.readthedocs.io/en/latest/running/running_nest.html#dendritic-delay-and-synaptic-weight"

        return MessageCode.DELAY_VARIABLE_NOT_FOUND, message

    @classmethod
    def get_weight_variable_not_found(cls, variable_name: str) -> Tuple[MessageCode, str]:
        message = "Weight variable \"" + variable_name + "\" not found in synapse. Please see https://nestml.readthedocs.io/en/latest/running/running_nest.html#dendritic-delay-and-synaptic-weight"

        return MessageCode.WEIGHT_VARIABLE_NOT_FOUND, message

    @classmethod
    def get_homogeneous_parameter_not_found(cls, variable_name: str) -> Tuple[MessageCode, str]:
        message = "Parameter \"" + variable_name + "\" was specified in the \"homogeneous_parameters\" code generator option, but was not found in the parameters block of the synapse. Please see https://nestml.readthedocs.io/en/latest/running/running_nest.html#homogeneous-synaptic-parameters"

        return MessageCode.HOMOGENEOUS_PARAMETER_NOT_FOUND, message

    @classmethod
    def get_not_allowed_to_assign_to_a_unit_type(cls, variable_name: str) -> Tuple[MessageCode, str]:
        message = "Not allowed to assign to unit type '" + variable_name + "'!"

        return MessageCode.NOT_ALLOWED_TO_ASSIGN_TO_A_UNIT_TYPE, message

    @classmethod
    def get_unknown_neuron_synapse_pair_model(cls, model_type: str, model_name: str) -> Tuple[MessageCode, str]:
        message = "Unknown " + model_type + " model \"" + model_name + "\" in neuron_synapse_pairs."

        return MessageCode.UNKNOWN_NEURON_SYNAPSE_PAIR_MODEL, message

    @classmethod
    def get_cm_unresolved_function_dependency(cls, function_name: str, context: str) -> Tuple[MessageCode, str]:
        message = "Could not resolve function dependency \"" + function_name + "\" while collecting " + context + "."

        return MessageCode.CM_UNRESOLVED_FUNCTION_DEPENDENCY, message

    @classmethod
    def get_cm_unresolved_variable_dependency(cls, variable_name: str, context: str) -> Tuple[MessageCode, str]:
        message = "Could not resolve variable dependency \"" + variable_name + "\" while collecting " + context + "."

        return MessageCode.CM_UNRESOLVED_VARIABLE_DEPENDENCY, message

    @classmethod
    def get_no_solitary_physical_units_allowed(cls, variable_name: str) -> Tuple[MessageCode, str]:
        message = "No free-standing physical units allowed (" + variable_name + ")"

        return MessageCode.NO_SOLITARY_PHYSICAL_UNITS, message

    @classmethod
    def get_spike_input_port_appears_outside_equation_rhs_and_event_handler(cls, name):
        message = "Spiking input port names (in this case '" + name + "') can only be used in the right-hand side of equations or in the ``get_weight()`` function inside an onReceive block!"
        return MessageCode.SPIKING_INPUT_PORT_NAME_ILLEGALLY_USED, message

    @classmethod
    def get_vector_input_ports_should_be_of_constant_size(cls):
        message = "Vector input ports should be of constant size (this is a limitation of NEST Simulator)"
        return MessageCode.VECTOR_INPUT_PORTS_SHOULD_BE_OF_CONSTANT_SIZE, message

    @classmethod
    def get_variable_definition_in_parameters_block_not_allowed_to_refer_to_state_block(cls, variable_name: str) -> Tuple[MessageCode, str]:
        message = "Definition of variable \"" + variable_name + "\" in ``parameters`` block is not allowed to refer to variables defined in the ``state`` block."

        return MessageCode.VARIABLE_DEFINITION_IN_PARAMETERS_BLOCK_NOT_ALLOWED_TO_REFER_TO_STATE_BLOCK, message

    @classmethod
    def get_variable_definition_in_parameters_block_not_allowed_to_refer_to_internals_block(cls, variable_name: str) -> Tuple[MessageCode, str]:
        message = "Definition of variable \"" + variable_name + "\" in ``parameters`` block is not allowed to refer to variables defined in the ``internals`` block."

        return MessageCode.VARIABLE_DEFINITION_IN_PARAMETERS_BLOCK_NOT_ALLOWED_TO_REFER_TO_INTERNALS_BLOCK, message

    @classmethod
    def get_variable_definition_in_internals_block_not_allowed_to_refer_to_state_block(cls, variable_name: str) -> Tuple[MessageCode, str]:
        message = "Definition of variable \"" + variable_name + "\" in ``internals`` block is not allowed to refer to variables defined in the ``state`` block."

        return MessageCode.VARIABLE_DEFINITION_IN_INTERNALS_BLOCK_NOT_ALLOWED_TO_REFER_TO_STATE_BLOCK, message

    @classmethod
    def get_precise_spike_timing_info(cls, neuron_name: str, timer_variables: List[str]) -> Tuple[MessageCode, str]:
        """
        Indicates that code for a neuron is generated with precise spike timing.
        :param neuron_name: the name of the neuron model
        :param timer_variables: the names of the variables that were recognised as timers
        :return: a code, message tuple
        """
        message = "Generating code with precise spike timing for neuron \"" + neuron_name + "\""
        if timer_variables:
            message += "; timer variables (their expiry is handled at the precise time): " + ", ".join(timer_variables)
        else:
            message += "; no timer variables found"

        return MessageCode.PRECISE_SPIKE_TIMING, message

    @classmethod
    def get_precise_spike_timing_unsupported(cls, neuron_name: str, reason: str) -> Tuple[MessageCode, str]:
        """
        Indicates that code for a neuron cannot be generated with precise spike timing.
        :param neuron_name: the name of the neuron model
        :param reason: a description of the feature of the model that is not supported
        :return: a code, message tuple
        """
        message = "Cannot generate code with precise spike timing for neuron \"" + neuron_name + "\": " + reason
        return MessageCode.PRECISE_SPIKE_TIMING_UNSUPPORTED, message
