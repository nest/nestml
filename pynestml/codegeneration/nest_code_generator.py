# -*- coding: utf-8 -*-
#
# nest_code_generator.py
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

from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

try:
    # Available in the standard library starting with Python 3.12
    from typing import override
except ImportError:
    # Fallback for Python 3.8 - 3.11
    from typing_extensions import override

import datetime
import re

import pynestml

from pynestml.cocos.co_co_nest_no_t_spike_variable import CoCoNESTNoTSpikeVariable
from pynestml.cocos.co_co_nest_random_functions_legally_used import CoCoNestRandomFunctionsLegallyUsed
from pynestml.cocos.co_co_nest_synapse_delay_not_assigned_to import CoCoNESTSynapseDelayNotAssignedTo
from pynestml.cocos.co_cos_manager import CoCosManager
from pynestml.codegeneration.code_generator import CodeGenerator
from pynestml.codegeneration.code_generator_utils import CodeGeneratorUtils
from pynestml.codegeneration.nest_assignments_helper import NestAssignmentsHelper
from pynestml.codegeneration.nest_code_generator_utils import NESTCodeGeneratorUtils
from pynestml.codegeneration.nest_declarations_helper import NestDeclarationsHelper
from pynestml.codegeneration.nest_precise_spike_timing_utils import NESTPreciseSpikeTimingUtils
from pynestml.codegeneration.nest_tools import NESTTools
from pynestml.codegeneration.printers.cpp_simple_expression_printer import CppSimpleExpressionPrinter
from pynestml.codegeneration.printers.nest_cpp_type_symbol_printer import NESTCppTypeSymbolPrinter
from pynestml.codegeneration.printers.constant_printer import ConstantPrinter
from pynestml.codegeneration.printers.cpp_expression_printer import CppExpressionPrinter
from pynestml.codegeneration.printers.cpp_printer import CppPrinter
from pynestml.codegeneration.printers.gsl_variable_printer import GSLVariablePrinter
from pynestml.codegeneration.printers.nestml_printer import NESTMLPrinter
from pynestml.codegeneration.printers.nest_cpp_function_call_printer import NESTCppFunctionCallPrinter
from pynestml.codegeneration.printers.nest_variable_printer import NESTVariablePrinter
from pynestml.codegeneration.printers.nest_gsl_function_call_printer import NESTGSLFunctionCallPrinter
from pynestml.exceptions.code_generation_exception import CodeGenerationException
from pynestml.frontend.frontend_configuration import FrontendConfiguration
from pynestml.meta_model.ast_assignment import ASTAssignment
from pynestml.meta_model.ast_expression import ASTExpression
from pynestml.meta_model.ast_model import ASTModel
from pynestml.meta_model.ast_node_factory import ASTNodeFactory
from pynestml.meta_model.ast_ode_equation import ASTOdeEquation
from pynestml.symbol_table.symbol_table import SymbolTable
from pynestml.symbols.integer_type_symbol import IntegerTypeSymbol
from pynestml.symbols.predefined_variables import PredefinedVariables
from pynestml.symbols.real_type_symbol import RealTypeSymbol
from pynestml.symbols.unit_type_symbol import UnitTypeSymbol
from pynestml.symbols.symbol import SymbolKind
from pynestml.utils.ast_utils import ASTUtils
from pynestml.utils.logger import Logger
from pynestml.utils.logger import LoggingLevel
from pynestml.utils.messages import Messages
from pynestml.utils.model_parser import ModelParser
from pynestml.utils.ode_toolbox_utils import ODEToolboxUtils
from pynestml.utils.string_utils import removesuffix
from pynestml.visitors.ast_mark_delay_vars_visitor import ASTMarkDelayVarsVisitor
from pynestml.visitors.ast_set_vector_parameter_in_update_expressions import ASTSetVectorParameterInUpdateExpressionVisitor
from pynestml.visitors.ast_symbol_table_visitor import ASTSymbolTableVisitor
from pynestml.visitors.ast_random_number_generator_visitor import ASTRandomNumberGeneratorVisitor


def find_spiking_post_port(synapse, namespace, metadata):
    if "paired_neuron" in metadata[synapse.name].keys():
        for post_port_name in namespace["post_ports"]:
            if ASTUtils.get_input_port_by_name(synapse.get_input_blocks(), post_port_name).is_spike():
                return post_port_name
    return None


class NESTCodeGenerator(CodeGenerator):
    r"""
    Code generator for a NEST Simulator C++ extension module.

    Options:

    - **neuron_parent_class**: The C++ class from which the generated NESTML neuron class inherits. Examples: ``"ArchivingNode"``, ``"StructuralPlasticityNode"``. Default: ``"ArchivingNode"``.
    - **neuron_parent_class_include**: The C++ header filename to include that contains **neuron_parent_class**. Default: ``"archiving_node.h"``.
    - **neuron_synapse_pairs**: List of pairs of (neuron, synapse) model names.
    - **synapse_models**: List of synapse model names. Instructs the code generator that models with these names are synapse models.
    - **gap_junctions**:
        - **membrane_potential_variable**
        - **gap_current_port**
    - **templates**: Path containing jinja templates used to generate code for NEST simulator.
        - **path**: Path containing jinja templates used to generate code for NEST simulator.
        - **model_templates**: A list of the jinja templates or a relative path to a directory containing the neuron and synapse model templates.
            - **neuron**: A list of neuron model jinja templates.
            - **synapse**: A list of synapse model jinja templates.
        - **module_templates**: A list of the jinja templates or a relative path to a directory containing the templates related to generating the NEST module.
    - **nest_version**: A string identifying the version of NEST Simulator to generate code for. The string corresponds to the NEST Simulator git repository tag or git branch name, for instance, ``"v3.9"`` or ``"main"``. The default is the empty string, which causes the NEST version to be automatically identified from the ``nest`` Python module.
    - **gsl_adaptive_step_size_controller**: For the numeric (GSL) solver: how to interpret the absolute and relative tolerance values. Can be changed to trade off integration accuracy with numerical stability. The default value is ``"with_respect_to_solution"``. Can also be set to ``"with_respect_to_derivative"``. (Tolerance values can be specified at runtime as parameters of the model instance.) For further details, see https://www.gnu.org/software/gsl/doc/html/ode-initval.html#adaptive-step-size-control.
    - **numeric_solver**: A string identifying the preferred numeric ODE solver. Supported are ``"rk45"`` and ``"forward-Euler"``.
    - **continuous_state_buffering_method**: Which method to use for buffering state variables between neuron and synapse pairs. When a synapse has a "continuous" input port, connected to a postsynaptic neuron, either the value is obtained taking the synaptic (dendritic, that is, synapse-soma) delay into account, requiring a buffer to store the value at each timepoint (``continuous_state_buffering_method = "continuous_time_buffer"``); or the value is obtained at the times of the somatic spikes of the postsynaptic neuron, ignoring the synaptic delay (``continuous_state_buffering_method == "post_spike_based"``). The former is more physically accurate but requires a large buffer and can require a long time to simulate. The latter ignores the dendritic delay but is much more computationally efficient.
    - **delay_variable**: A mapping identifying, for each synapse (the name of which is given as a key), the variable or parameter in the model that corresponds with the NEST ``Connection`` class delay property. (Optional.)
    - **weight_variable**: Like ``delay_variable``, but for synaptic weight. (Required.)
    - **homogeneous_parameters**: A mapping identifying, for each synapse (the name of which is given as a key), the parameter (as a string) or parameters (as a list of strings) that are homogeneous, that is, shared between all connections (instances) of that synapse model. In NEST, homogeneous parameters are stored in the synapse's common properties and can only be set on the model as a whole (for instance, using ``CopyModel()`` or ``SetDefaults()``), not on individual connections. Example: ``{"stdp_synapse": ["tau_tr_pre", "tau_tr_post"]}``. (Optional.)
    - **axonal_delay_synapses**: A list of synapse model names (as given in the model file, without suffix) for which the generated NEST synapse stores separate axonal and dendritic delays (requires a NEST Simulator version that supports axonal delays, see https://github.com/nest/nest-simulator/pull/2989). Such synapses take the ``dendritic_delay`` and ``axonal_delay`` parameters *instead of* the total ``delay``. For synapses that are co-generated with a postsynaptic neuron model (see **neuron_synapse_pairs**), spike-timing dependent updates take both delays into account, and synaptic weights are retrospectively corrected whenever the axonal delay is at least as large as the dendritic delay. All other synapses use a single, purely dendritic ``delay``. Default: ``[]``.
    - **linear_time_invariant_spiking_input_ports**: A list of spiking input ports which can be treated as linear and time-invariant; this implies that, for the given port(s), the weight of all spikes received within a timestep can be added together, improving memory consumption and runtime performance. Use with caution; for example, this is not compatible with using a single input port for, depending on the sign of the weight of the spike event, processing both inhibitory vs. excitatory spikes.
    - **precise_spike_timing**: Generate neurons that handle spikes at their precise times, rather than on the grid of simulation timesteps (like the NEST Simulator models ending in ``_ps``, such as ``iaf_psc_exp_ps``). Set to ``True`` for all neurons, or to a list of neuron model names. Within each timestep, the ODEs are integrated from event to event: incoming spikes, at their precise times, and the times at which "timer" variables reach zero; timer variables are defined by an ODE with a negative constant right-hand side, such as ``refr_t' = -1``. The ``update`` block is run once for each of these intervals, with the propagators recomputed for the length of the interval, and the ``onCondition`` blocks are checked at the end of each interval. If the condition of an ``onCondition`` block became true during the interval, the time at which this happened is located by bisection, the block is run at that time, and spikes emitted there carry the precise time. Only models whose ODEs can be solved by the analytic solver are supported, and the model cannot use functions that refer to the simulation grid (``resolution()``, ``steps()``). As the ``update`` block is run several times per timestep, it should only integrate the ODEs (and make decisions on the basis of the state). Default: ``False``.
    - **redirect_build_output**: An optional boolean key for redirecting the build output. Setting the key to ``True``, two files will be created for redirecting the ``stdout`` and the ``stderr`. The ``target_path`` will be used as the default location for creating the two files.
    - **build_output_dir**: An optional string key representing the new path where the files corresponding to the output of the build phase will be created. This key requires that the ``redirect_build_output`` is set to ``True``.

    """

    # NEST neuron base classes which provide the machinery for retrospective weight corrections in case of predominantly axonal delays
    _axonal_delay_archiving_node_classes = ["ArchivingNode", "AxonalDelayArchivingNode"]

    _default_options = {
        "neuron_parent_class": "ArchivingNode",
        "neuron_parent_class_include": "archiving_node.h",
        "neuron_synapse_pairs": [],
        "synapse_models": [],
        "gap_junctions": {
            "enable": False,
            "membrane_potential_variable": "V_m",
            "gap_current_port": "I_gap"
        },
        "templates": {
            "path": "resources_nest/point_neuron",
            "model_templates": {
                "neuron": ["@NEURON_NAME@.cpp.jinja2", "@NEURON_NAME@.h.jinja2"],
                "synapse": ["@SYNAPSE_NAME@.h.jinja2"]
            },
            "module_templates": ["setup"]
        },
        "nest_version": "",
        "gsl_adaptive_step_size_controller": "with_respect_to_solution",
        "numeric_solver": "rk45",
        "continuous_state_buffering_method": "continuous_time_buffer",
        "delay_variable": {},
        "weight_variable": {},
        "homogeneous_parameters": {},
        "axonal_delay_synapses": [],
        "linear_time_invariant_spiking_input_ports": [],
        "precise_spike_timing": False
    }

    def __init__(self, options: Optional[Mapping[str, Any]] = None):
        super().__init__(options)

        # auto-detect NEST Simulator installed version
        if not self.option_exists("nest_version") or not self.get_option("nest_version"):
            from pynestml.codegeneration.nest_tools import NESTTools
            nest_version = NESTTools.detect_nest_version()
            self.set_options({"nest_version": nest_version})

        self.non_equations_state_variables = {}  # those state variables not defined as an ODE in the equations block

        self.setup_template_env()
        self.setup_printers()

    def run_nest_target_specific_cocos(self, neurons: Sequence[ASTModel], synapses: Sequence[ASTModel]):
        for model in neurons + synapses:
            CoCosManager.check_on_receive_vectors_should_be_constant_size(model)
            CoCoNestRandomFunctionsLegallyUsed.check_co_co(model)

        for model in neurons:
            CoCoNESTNoTSpikeVariable.check_co_co(model)

        for model in neurons + synapses:
            if Logger.has_errors(model.name):
                raise CodeGenerationException("Error(s) occurred during code generation")

        if self.get_option("neuron_synapse_pairs"):
            for model in synapses:
                synapse_name_stripped = removesuffix(removesuffix(model.name.split("_with_")[0], "_"),
                                                     FrontendConfiguration.suffix)

                self._check_delay_variable_codegen_opt(model)
                self._check_weight_variable_codegen_opt(model)

                if self.get_option("delay_variable"):
                    delay_variable = self.get_option("delay_variable")[synapse_name_stripped]
                    CoCoNESTSynapseDelayNotAssignedTo.check_co_co(model, {model.name: {"delay_variable": delay_variable}})

                if Logger.has_errors(model.name):
                    raise CodeGenerationException("Error(s) occurred during code generation")

    def setup_printers(self):
        self._constant_printer = ConstantPrinter()

        # C++/NEST API printers
        self._type_symbol_printer = NESTCppTypeSymbolPrinter()
        self._nest_variable_printer = NESTVariablePrinter(expression_printer=None, with_origin=True, with_vector_parameter=True)
        self._nest_function_call_printer = NESTCppFunctionCallPrinter(None)
        self._nest_function_call_printer_no_origin = NESTCppFunctionCallPrinter(None)

        self._printer = CppExpressionPrinter(simple_expression_printer=CppSimpleExpressionPrinter(variable_printer=self._nest_variable_printer,
                                                                                                  constant_printer=self._constant_printer,
                                                                                                  function_call_printer=self._nest_function_call_printer))
        self._nest_variable_printer._expression_printer = self._printer
        self._nest_function_call_printer._expression_printer = self._printer
        self._nest_printer = CppPrinter(expression_printer=self._printer)

        self._nest_variable_printer_no_origin = NESTVariablePrinter(None, with_origin=False, with_vector_parameter=False)
        self._printer_no_origin = CppExpressionPrinter(simple_expression_printer=CppSimpleExpressionPrinter(variable_printer=self._nest_variable_printer_no_origin,
                                                                                                            constant_printer=self._constant_printer,
                                                                                                            function_call_printer=self._nest_function_call_printer_no_origin))
        self._nest_variable_printer_no_origin._expression_printer = self._printer_no_origin
        self._nest_function_call_printer_no_origin._expression_printer = self._printer_no_origin

        # GSL printers
        self._gsl_variable_printer = GSLVariablePrinter(None)
        self._gsl_function_call_printer = NESTGSLFunctionCallPrinter(None)
        self._gsl_function_call_printer_no_origin = NESTGSLFunctionCallPrinter(None)

        self._gsl_printer = CppExpressionPrinter(simple_expression_printer=CppSimpleExpressionPrinter(variable_printer=self._gsl_variable_printer,
                                                                                                      constant_printer=self._constant_printer,
                                                                                                      function_call_printer=self._gsl_function_call_printer))
        self._gsl_function_call_printer._expression_printer = self._gsl_printer

        self._gsl_variable_printer_no_origin = GSLVariablePrinter(None, with_origin=False)
        self._gsl_printer_no_origin = CppExpressionPrinter(simple_expression_printer=CppSimpleExpressionPrinter(variable_printer=self._gsl_variable_printer_no_origin,
                                                                                                                constant_printer=self._constant_printer,
                                                                                                                function_call_printer=self._gsl_function_call_printer))
        self._gsl_variable_printer_no_origin._expression_printer = self._gsl_printer_no_origin
        self._gsl_function_call_printer_no_origin._expression_printer = self._gsl_printer_no_origin

    def set_options(self, options: Mapping[str, Any]) -> Mapping[str, Any]:
        ret = super().set_options(options)
        self.setup_template_env()

        return ret

    def generate_synapse_code(self, synapse: ASTModel,
                              metadata: Dict[str, Dict[str, Any]]) -> None:
        # special case for delay variable
        synapse_name_stripped = removesuffix(removesuffix(synapse.name.split("_with_")[0], "_"), FrontendConfiguration.suffix)

        self._check_delay_variable_codegen_opt(synapse)

        variables_special_cases = {}
        if self.get_option("delay_variable"):
            if NESTTools.nest_version_has_axonal_delays(self.get_option("nest_version")):
                # the total transmission delay (for synapses with axonal delays: the sum of the dendritic and axonal delay)
                variables_special_cases[self.get_option("delay_variable")[synapse_name_stripped]] = "get_delay_ms()"
            else:
                variables_special_cases[self.get_option("delay_variable")[synapse_name_stripped]] = "get_delay()"

        self._nest_variable_printer.variables_special_cases = variables_special_cases
        self._nest_variable_printer_no_origin.variables_special_cases = variables_special_cases

        super().generate_synapse_code(synapse, metadata)

    @override
    def generate_code(self,
                      models: Iterable[ASTModel],
                      metadata: Dict[str, Dict[str, Any]]) -> None:
        neurons, synapses = CodeGeneratorUtils.get_model_types_from_names(models, synapse_models=self.get_option("synapse_models"))

        self.run_nest_target_specific_cocos(neurons, synapses)
        self.analyse_transform_neurons(neurons, metadata)
        self.analyse_transform_synapses(synapses, metadata)

        for synapse in synapses:
            if "neuron_synapse_pairs" in FrontendConfiguration.get_codegen_opts().keys() and "paired_neuron" in metadata[synapse.name].keys():
                post_ports = ASTUtils.get_post_ports_of_neuron_synapse_pair(metadata[synapse.name]["paired_neuron"], synapse, FrontendConfiguration.get_codegen_opts()["neuron_synapse_pairs"])
                metadata[synapse.name]["continuous_post_ports"] = [v for v in post_ports if isinstance(v, tuple) or isinstance(v, list)]
                paired_neuron = metadata[synapse.name]["paired_neuron"]
                metadata[paired_neuron.name]["continuous_post_ports"] = metadata[synapse.name]["continuous_post_ports"]

        self.generate_neurons(neurons, metadata)
        self.generate_synapses(synapses, metadata)
        self.generate_module_code(neurons, synapses, metadata)

        for astnode in neurons + synapses:
            if Logger.has_errors(astnode):
                raise CodeGenerationException("Error(s) occurred during code generation")

    def _get_module_namespace(self,
                              neurons: List[ASTModel],
                              synapses: List[ASTModel],
                              metadata: Dict[str, Dict[str, Any]]) -> Dict:
        """
        Creates a namespace for generating NEST extension module code
        :param neurons: List of neurons
        :return: a context dictionary for rendering templates
        """
        namespace = {"neurons": neurons,
                     "synapses": synapses,
                     "moduleName": FrontendConfiguration.get_module_name(),
                     "nestml_version": pynestml.__version__,
                     "now": datetime.datetime.utcnow()}

        # NEST version
        if self.option_exists("nest_version"):
            namespace["nest_version"] = self.get_option("nest_version")
            namespace["nest_version_dict"] = NESTTools.get_version_dict_from_version_string(self.get_option("nest_version"))

        return namespace

    def analyse_transform_neurons(self,
                                  neurons: List[ASTModel],
                                  metadata: Dict[str, Dict[str, Any]]) -> None:
        """
        Analyse and transform a list of neurons.
        :param neurons: a list of neurons.
        """
        for neuron in neurons:
            code, message = Messages.get_start_code_generation(neuron.get_name())
            Logger.log_message(None, code, message, None, LoggingLevel.INFO)

            if not neuron.name in metadata.keys():
                metadata[neuron.name] = {}

            spike_updates, post_spike_updates, equations_with_delay_vars, equations_with_vector_vars = self.analyse_neuron(neuron, metadata)

            metadata[neuron.name]["spike_updates"] = spike_updates
            metadata[neuron.name]["post_spike_updates"] = post_spike_updates
            metadata[neuron.name]["equations_with_delay_vars"] = equations_with_delay_vars
            metadata[neuron.name]["equations_with_vector_vars"] = equations_with_vector_vars

    def analyse_transform_synapses(self,
                                   synapses: List[ASTModel],
                                   metadata: Dict[str, Dict[str, Any]]) -> None:
        """
        Analyse and transform a list of synapses.
        :param synapses: a list of synapses.
        """
        for synapse in synapses:
            if not synapse.name in metadata.keys():
                metadata[synapse.name] = {}

            Logger.log_message(None, None, "Analysing/transforming synapse {}.".format(synapse.get_name()), None, LoggingLevel.INFO)
            self.analyse_synapse(synapse, metadata)

    def analyse_neuron(self, neuron: ASTModel, metadata: Dict[str, Dict[str, Any]]) -> Tuple[Dict[str, ASTAssignment], Dict[str, ASTAssignment], List[ASTOdeEquation], List[ASTOdeEquation]]:
        """
        Analyse and transform a single neuron.
        See documentation for get_spike_update_expressions() for more information.
        :param neuron: a single neuron.
        :return: spike_updates: dict from input port to list of pre-synaptic spike update expressions
        :return: post_spike_updates: dict from input port to list of post-synaptic spike update expressions
        :return: equations_with_delay_vars: list of equations containing delay variables
        :return: equations_with_vector_vars: list of equations containing delay variables
        """
        code, message = Messages.get_start_processing_model(neuron.get_name())
        Logger.log_message(neuron, code, message, neuron.get_source_position(), LoggingLevel.INFO)

        if not neuron.get_equations_blocks():
            # add all declared state variables as none of them are used in equations block
            self.non_equations_state_variables[neuron.get_name()] = []
            self.non_equations_state_variables[neuron.get_name()].extend(
                ASTUtils.all_variables_defined_in_block(neuron.get_state_blocks()))

            return {}, {}, [], []

        analytic_solver = metadata[neuron.name]["analytic_solver"]
        numeric_solver = metadata[neuron.name]["numeric_solver"]

        self.non_equations_state_variables[neuron.get_name()] = []
        for block in neuron.get_state_blocks():
            for decl in block.get_declarations():
                for var in decl.get_variables():
                    used_in_eq = False
                    for equations_block in neuron.get_equations_blocks():
                        for ode_eq in equations_block.get_ode_equations():
                            if ode_eq.get_lhs().get_name() == var.get_name():
                                used_in_eq = True
                                break
                        for kern in equations_block.get_kernels():
                            for kern_var in kern.get_variables():
                                if kern_var.get_name() == var.get_name():
                                    used_in_eq = True
                                    break

                    if not used_in_eq:
                        self.non_equations_state_variables[neuron.get_name()].append(var)

        # cache state variables before symbol table update for the sake of delay variables
        state_vars_before_update = neuron.get_state_symbols()

        ASTUtils.remove_initial_values_for_kernels(neuron)
        kernels = ASTUtils.remove_kernel_definitions_from_equations_block(neuron)
        ASTUtils.update_initial_values_for_odes(neuron, [analytic_solver, numeric_solver])
        ASTUtils.remove_ode_definitions_from_equations_block(neuron)
        ASTUtils.create_initial_values_for_kernels(neuron, [analytic_solver, numeric_solver], kernels)
        ASTUtils.replace_variable_names_in_expressions(neuron, [analytic_solver, numeric_solver])
        ASTUtils.replace_convolution_aliasing_inlines(neuron)

        if metadata[neuron.name]["analytic_solver"] is not None:
            self._add_analytic_solver_declarations(neuron, metadata[neuron.name]["analytic_solver"])
            neuron.accept(ASTSymbolTableVisitor())

        self.update_symbol_table(neuron)

        # Update the delay parameter parameters after symbol table update
        ASTUtils.update_delay_parameter_in_state_vars(neuron, state_vars_before_update)

        spike_updates, post_spike_updates = self.get_spike_update_expressions(neuron, metadata[neuron.name]["kernel_buffers"], [analytic_solver, numeric_solver], metadata[neuron.name]["delta_factors"], metadata)

        return spike_updates, post_spike_updates, metadata[neuron.name]["equations_with_delay_vars"], metadata[neuron.name]["equations_with_vector_vars"]

    def _add_analytic_solver_declarations(self, model: ASTModel, analytic_solver: Dict[str, Any]) -> None:
        r"""
        Add the propagators (and their CSE helper expressions) of the analytic solver to the internals block, and parse the CSE helper expressions for the update step into ASTs, stored in ``analytic_solver["cse"]["update_expressions_ast"]``.

        ODE-toolbox only emits the ``"cse"`` key (and its ``"propagators"``/``"update_expressions"`` sub-keys) when CSE found profitable replacements, so all of these are optional.
        """
        cse = analytic_solver.setdefault("cse", {})

        # CSE helpers for the propagators are referenced by the propagators, so have to be declared first
        ASTUtils.add_declarations_to_internals(model, cse.get("propagators", {}))
        ASTUtils.add_declarations_to_internals(model, analytic_solver["propagators"])

        cse["update_expressions_ast"] = {}
        for cse_sym, cse_expr in cse.get("update_expressions", {}).items():
            cse_expr_ast = ModelParser.parse_expression(ODEToolboxUtils._rewrite_piecewise_into_ternary(cse_expr))
            # pretend that update expressions are in "equations" block, which should always be present,
            # as differential equations must have been defined to get here
            cse_expr_ast.update_scope(model.get_equations_blocks()[0].get_scope())
            cse_expr_ast.accept(ASTSymbolTableVisitor())
            cse["update_expressions_ast"][cse_sym] = cse_expr_ast

    def _get_numeric_cse_update_expressions(self, model: ASTModel, numeric_solver: Dict[str, Any]) -> Dict[str, ASTExpression]:
        r"""
        Parse the CSE helper expressions of the numeric solver into ASTs. These are evaluated at the start of each call of the dynamics function, before the update expressions (right-hand sides of the ODEs) that reference them.

        ODE-toolbox only emits the ``"cse"`` key when CSE found profitable replacements, so this can be an empty dictionary.
        """
        cse_update_expressions = {}
        for cse_sym, cse_expr in numeric_solver.get("cse", {}).get("update_expressions", {}).items():
            cse_expr_ast = ModelParser.parse_expression(ODEToolboxUtils._rewrite_piecewise_into_ternary(cse_expr))
            # pretend that update expressions are in "equations" block, which should always be present,
            # as differential equations must have been defined to get here
            cse_expr_ast.update_scope(model.get_equations_blocks()[0].get_scope())
            cse_expr_ast.accept(ASTSymbolTableVisitor())
            cse_update_expressions[cse_sym] = cse_expr_ast

        return cse_update_expressions

    def _get_analytic_cse_update_expressions(self, model: ASTModel, metadata: Dict[str, Dict[str, Any]]) -> Dict[str, ASTExpression]:
        r"""
        Get the ASTs of the CSE helper expressions of the analytic solver (see :py:meth:`_add_analytic_solver_declarations`), or an empty dictionary if there are none.
        """
        if metadata[model.name]["analytic_solver"] is None:
            return {}

        return metadata[model.name]["analytic_solver"].get("cse", {}).get("update_expressions_ast", {})

    def analyse_synapse(self, synapse: ASTModel, metadata: Dict[str, Dict[str, Any]]) -> None:
        """
        Analyse and transform a single synapse.
        :param synapse: a single synapse.
        """
        code, message = Messages.get_start_processing_model(synapse.get_name())
        Logger.log_message(synapse, code, message, synapse.get_source_position(), LoggingLevel.INFO)

        spike_updates = {}
        pre_spike_updates = []
        post_spike_updates = []
        if synapse.get_equations_blocks():
            analytic_solver = metadata[synapse.name]["analytic_solver"]
            numeric_solver = metadata[synapse.name]["numeric_solver"]

            ASTUtils.remove_initial_values_for_kernels(synapse)
            kernels = ASTUtils.remove_kernel_definitions_from_equations_block(synapse)
            ASTUtils.update_initial_values_for_odes(synapse, [analytic_solver, numeric_solver])
            ASTUtils.remove_ode_definitions_from_equations_block(synapse)
            ASTUtils.create_initial_values_for_kernels(synapse, [analytic_solver, numeric_solver], kernels)
            ASTUtils.replace_variable_names_in_expressions(synapse, [analytic_solver, numeric_solver])
            self.update_symbol_table(synapse)
            spike_updates, _ = self.get_spike_update_expressions(synapse, metadata[synapse.name]["kernel_buffers"], [analytic_solver, numeric_solver], metadata[synapse.name]["delta_factors"], metadata)

            if "__with_" in synapse.get_name():
                base_neuron_name = synapse.get_name().split("__with_")[1].removesuffix(FrontendConfiguration.suffix)
                base_synapse_name = synapse.get_name().split("__with_")[0].removesuffix(FrontendConfiguration.suffix)
                for port_name in spike_updates.keys():
                    if CodeGeneratorUtils.is_post_port(port_name, base_neuron_name, base_synapse_name, neuron_synapse_pairs=self._options["neuron_synapse_pairs"]):
                        post_spike_updates.extend(spike_updates[port_name])
                    elif not CodeGeneratorUtils.is_vt_port(port_name, base_neuron_name, base_synapse_name, neuron_synapse_pairs=self._options["neuron_synapse_pairs"]):
                        pre_spike_updates.extend(spike_updates[port_name])

            if not metadata[synapse.get_name()]["analytic_solver"] is None:
                self._add_analytic_solver_declarations(synapse, metadata[synapse.name]["analytic_solver"])

        self.update_symbol_table(synapse)

        self._check_homogeneous_parameters_codegen_opt(synapse)
        ASTUtils.update_blocktype_for_common_parameters(synapse, self._get_homogeneous_parameters(synapse))
        metadata[synapse.name]["spike_updates"] = spike_updates
        metadata[synapse.name]["pre_spike_updates"] = pre_spike_updates
        metadata[synapse.name]["post_spike_updates"] = post_spike_updates

    def _get_homogeneous_parameters(self, synapse: ASTModel) -> List[str]:
        r"""Get the names of the parameters that were specified as homogeneous for this synapse in the ``homogeneous_parameters`` code generator option."""
        if not self.option_exists("homogeneous_parameters") or not self.get_option("homogeneous_parameters"):
            return []

        synapse_name_stripped = removesuffix(removesuffix(synapse.name.split("_with_")[0], "_"), FrontendConfiguration.suffix)
        homogeneous_parameters = self.get_option("homogeneous_parameters").get(synapse_name_stripped, [])
        if isinstance(homogeneous_parameters, str):
            homogeneous_parameters = [homogeneous_parameters]

        return homogeneous_parameters

    def _check_homogeneous_parameters_codegen_opt(self, synapse: ASTModel) -> None:
        r"""Check that all parameters specified as homogeneous for this synapse in the ``homogeneous_parameters`` code generator option are parameters of the synapse."""
        parameter_names = [sym.get_symbol_name() for sym in synapse.get_parameter_symbols()]
        for homogeneous_parameter in self._get_homogeneous_parameters(synapse):
            if homogeneous_parameter not in parameter_names:
                code, message = Messages.get_homogeneous_parameter_not_found(variable_name=homogeneous_parameter)
                Logger.log_message(synapse, code, message, synapse.get_source_position(), LoggingLevel.ERROR)
                raise CodeGenerationException(message)

    def _check_weight_variable_codegen_opt(self, synapse: ASTModel) -> None:
        synapse_name_stripped = removesuffix(removesuffix(synapse.name.split("_with_")[0], "_"), FrontendConfiguration.suffix)

        # special case for NEST weight variable (state or parameter)
        if not (synapse_name_stripped in self.get_option("weight_variable").keys()):
            code, message = Messages.get_weight_variable_not_specified()
            Logger.log_message(synapse, code, message, None, LoggingLevel.ERROR)
            raise CodeGenerationException(message)

        if not ASTUtils.get_variable_by_name(synapse, self.get_option("weight_variable")[synapse_name_stripped]):
            code, message = Messages.get_weight_variable_not_found(variable_name=self.get_option("weight_variable")[synapse_name_stripped])
            Logger.log_message(synapse, code, message, None, LoggingLevel.ERROR)
            raise CodeGenerationException(message)

    def _check_delay_variable_codegen_opt(self, synapse: ASTModel) -> None:
        synapse_name_stripped = removesuffix(removesuffix(synapse.name.split("_with_")[0], "_"), FrontendConfiguration.suffix)

        if self.get_option("delay_variable") and not (synapse_name_stripped in self.get_option("delay_variable").keys() and ASTUtils.get_variable_by_name(synapse, self.get_option("delay_variable")[synapse_name_stripped])):
            code, message = Messages.get_delay_variable_not_found(variable_name=self.get_option("delay_variable")[synapse_name_stripped])
            Logger.log_message(synapse, code, message, None, LoggingLevel.ERROR)
            raise CodeGenerationException(message)

    def _get_model_namespace(self, astnode: ASTModel, metadata: Dict[str, Dict[str, Any]]) -> Dict:
        namespace = {}

        namespace["metadata"] = metadata

        namespace["nestml_version"] = pynestml.__version__
        namespace["now"] = datetime.datetime.utcnow()
        namespace["tracing"] = FrontendConfiguration.is_dev

        # NEST version
        if self.option_exists("nest_version"):
            namespace["nest_version"] = self.get_option("nest_version")
            namespace["nest_version_dict"] = NESTTools.get_version_dict_from_version_string(self.get_option("nest_version"))

        # whether NEST supports axonal delays; this determines the C++ API to use for delays and STDP connections
        namespace["nest_has_axonal_delays"] = self.option_exists("nest_version") and NESTTools.nest_version_has_axonal_delays(self.get_option("nest_version"))

        # whether generated neurons can be the target of synapses with predominantly axonal delays (and can trigger the retrospective correction of their weights). This requires the neuron to be derived from the NEST ``AxonalDelayArchivingNode`` class.
        namespace["neuron_supports_axonal_delay_corrections"] = namespace["nest_has_axonal_delays"] \
            and self.option_exists("neuron_parent_class") \
            and self.get_option("neuron_parent_class") in self._axonal_delay_archiving_node_classes

        # helper functions
        namespace["ast_node_factory"] = ASTNodeFactory
        namespace["assignments"] = NestAssignmentsHelper()
        namespace["ASTNodeFactory"] = ASTNodeFactory
        namespace["PredefinedVariables"] = PredefinedVariables
        namespace["utils"] = ASTUtils
        namespace["nest_codegen_utils"] = NESTCodeGeneratorUtils
        namespace["declarations"] = NestDeclarationsHelper(self._type_symbol_printer)
        namespace["IntegerTypeSymbol"] = IntegerTypeSymbol
        namespace["isinstance"] = isinstance

        # the model itself
        namespace["astnode"] = astnode

        # using random number generators?
        rng_visitor = ASTRandomNumberGeneratorVisitor()
        astnode.accept(rng_visitor)
        namespace["norm_rng"] = rng_visitor._norm_rng_is_used

        # printers
        namespace["printer"] = self._nest_printer
        namespace["printer_no_origin"] = self._printer_no_origin
        namespace["gsl_printer"] = self._gsl_printer
        namespace["gsl_printer_no_origin"] = self._gsl_printer_no_origin
        namespace["nestml_printer"] = NESTMLPrinter()
        namespace["type_symbol_printer"] = self._type_symbol_printer

        # delay variables
        namespace["has_delay_variables"] = astnode.has_delay_variables()

        # NESTML syntax keywords
        namespace["PyNestMLLexer"] = {}
        from pynestml.generated.PyNestMLLexer import PyNestMLLexer
        for kw in dir(PyNestMLLexer):
            if kw.isupper():
                namespace["PyNestMLLexer"][kw] = eval("PyNestMLLexer." + kw)

        namespace["PredefinedUnits"] = pynestml.symbols.predefined_units.PredefinedUnits
        namespace["PredefinedFunctions"] = pynestml.symbols.predefined_functions.PredefinedFunctions

        namespace["remove_vector_index"] = lambda s: re.sub(r"\[\d+\]$", "", s)

        # ODE solving
        namespace["uses_analytic_solver"] = astnode.get_name() in metadata.keys() and "analytic_solver" in metadata[astnode.name].keys() and metadata[astnode.name]["analytic_solver"] is not None
        namespace["uses_numeric_solver"] = astnode.get_name() in metadata.keys() and "numeric_solver" in metadata[astnode.name].keys() and metadata[astnode.name]["numeric_solver"] is not None

        if namespace["uses_numeric_solver"]:
            namespace["numeric_solver"] = self.get_option("numeric_solver")
            namespace["gsl_adaptive_step_size_controller"] = self.get_option("gsl_adaptive_step_size_controller")
            namespace["numeric_state_variables"] = []

        # continuous post ports
        namespace["continuous_state_buffering_method"] = self.get_option("continuous_state_buffering_method")
        namespace["continuous_post_ports"] = []
        if "continuous_post_ports" in metadata[astnode.name].keys():
            namespace["continuous_post_ports"] = metadata[astnode.name]["continuous_post_ports"]

        # input port/event handling options
        namespace["linear_time_invariant_spiking_input_ports"] = self.get_option("linear_time_invariant_spiking_input_ports")

        return namespace

    def _get_synapse_model_namespace(self,
                                     synapse: ASTModel,
                                     metadata: Dict[str, Dict[str, Any]]) -> Dict:
        """
        Returns a standard namespace with often required functionality.
        :param synapse: a single synapse instance
        :return: a map from name to functionality.
        """
        namespace = self._get_model_namespace(synapse, metadata)

        if self.option_exists("nest_version"):
            namespace["nest_version"] = self.get_option("nest_version")
            namespace["nest_version_dict"] = NESTTools.get_version_dict_from_version_string(self.get_option("nest_version"))

        all_input_port_names = []
        for input_block in synapse.get_input_blocks():
            all_input_port_names.extend([p.name for p in input_block.get_input_ports()])

        if metadata is not None and synapse.name in metadata.keys() and "paired_neuron" in metadata[synapse.name].keys():
            # synapse is being co-generated with neuron
            paired_neuron = metadata[synapse.name]["paired_neuron"]

            namespace["paired_neuron"] = paired_neuron
            namespace["paired_neuron_name"] = paired_neuron.get_name()
            namespace["post_ports"] = metadata[synapse.name]["post_port_names"]
            namespace["spiking_post_ports"] = metadata[synapse.name]["spiking_post_port_names"]

            if "state_vars_that_need_continuous_buffering" in metadata[synapse.name].keys():
                namespace["state_vars_that_need_continuous_buffering"] = metadata[synapse.name]["state_vars_that_need_continuous_buffering"]
                namespace["state_vars_that_need_continuous_buffering_transformed"] = metadata[synapse.name]["state_vars_that_need_continuous_buffering_transformed"]
                namespace["state_vars_that_need_continuous_buffering_transformed_iv"] = metadata[synapse.name]["state_vars_that_need_continuous_buffering_transformed_iv"]
            else:
                namespace["state_vars_that_need_continuous_buffering"] = {}

            namespace["continuous_post_ports"] = []
            if "neuron_synapse_pairs" in FrontendConfiguration.get_codegen_opts().keys():
                paired_neuron = metadata[synapse.name]["paired_neuron"]
                post_ports = ASTUtils.get_post_ports_of_neuron_synapse_pair(paired_neuron, synapse, FrontendConfiguration.get_codegen_opts()["neuron_synapse_pairs"])
                namespace["continuous_post_ports"] = [v for v in post_ports if isinstance(v, tuple) or isinstance(v, list)]

            namespace["vt_ports"] = metadata[synapse.name]["vt_port_names"]
            namespace["pre_ports"] = list(set(all_input_port_names)
                                          - set(namespace["post_ports"]) - set(namespace["vt_ports"]))
        else:
            # separate (not neuron+synapse co-generated)
            namespace["pre_ports"] = all_input_port_names

        assert len(namespace["pre_ports"]) <= 1, "Synapses only support one spiking input port"

        namespace["synapseName"] = synapse.get_name()
        namespace["synapse"] = synapse
        namespace["moduleName"] = FrontendConfiguration.get_module_name()
        namespace["assignments"] = NestAssignmentsHelper()

        namespace["has_state_vectors"] = False
        namespace["vector_symbols"] = []
        namespace["names_namespace"] = synapse.get_name() + "_names"

        # event handlers priority
        # XXX: this should be refactored in case we have additional modulatory (3rd-factor) spiking input ports in the synapse
        namespace["pre_before_post_update"] = 0   # C++-compatible boolean...
        spiking_post_port = find_spiking_post_port(synapse, namespace, metadata)
        if spiking_post_port:
            post_spike_port_priority = None
            if synapse.get_on_receive_block(spiking_post_port) and "priority" in synapse.get_on_receive_block(spiking_post_port).get_const_parameters().keys():
                post_spike_port_priority = int(synapse.get_on_receive_block(spiking_post_port).get_const_parameters()["priority"])

            if post_spike_port_priority \
                    and len(namespace["pre_ports"]) and len(namespace["post_ports"]) \
                    and "priority" in synapse.get_on_receive_block(namespace["pre_ports"][0]).get_const_parameters().keys() \
                    and int(synapse.get_on_receive_block(namespace["pre_ports"][0]).get_const_parameters()["priority"]) < post_spike_port_priority:
                namespace["pre_before_post_update"] = 1   # C++-compatible boolean...

        namespace["UnitTypeSymbol"] = pynestml.symbols.unit_type_symbol.UnitTypeSymbol
        namespace["SymbolKind"] = pynestml.symbols.symbol.SymbolKind

        namespace["initial_values"] = {}
        namespace["variable_symbols"] = {}
        if namespace["uses_analytic_solver"]:
            namespace["analytic_state_variables"] = metadata[synapse.get_name()]["analytic_solver"]["state_variables"]
            namespace["variable_symbols"].update({sym: synapse.get_equations_blocks()[0].get_scope().resolve_to_symbol(
                sym, SymbolKind.VARIABLE) for sym in namespace["analytic_state_variables"]})
            namespace["update_expressions"] = {}
            for sym, expr in metadata[synapse.get_name()]["analytic_solver"]["initial_values"].items():
                namespace["initial_values"][sym] = expr
            for sym in namespace["analytic_state_variables"]:
                expr_str = metadata[synapse.get_name()]["analytic_solver"]["update_expressions"][sym]
                expr_str = ODEToolboxUtils._rewrite_piecewise_into_ternary(expr_str)
                expr_ast = ModelParser.parse_expression(expr_str)
                # pretend that update expressions are in "equations" block, which should always be present,
                # as differential equations must have been defined to get here
                expr_ast.update_scope(synapse.get_equations_blocks()[0].get_scope())
                expr_ast.accept(ASTSymbolTableVisitor())
                namespace["update_expressions"][sym] = expr_ast
            namespace["propagators"] = metadata[synapse.get_name()]["analytic_solver"]["propagators"]

        if namespace["uses_numeric_solver"]:
            for sym, expr in metadata[synapse.get_name()]["numeric_solver"]["initial_values"].items():
                namespace["initial_values"][sym] = expr

            namespace["numeric_state_variables"] = metadata[synapse.get_name()]["numeric_solver"]["state_variables"]
            namespace["variable_symbols"].update({sym: synapse.get_equations_blocks()[0].get_scope().resolve_to_symbol(sym, SymbolKind.VARIABLE) for sym in namespace["numeric_state_variables"]})
            assert not any([sym is None for sym in namespace["variable_symbols"].values()])
            namespace["numeric_update_expressions"] = {}
            for sym in namespace["numeric_state_variables"]:
                expr_str = metadata[synapse.get_name()]["numeric_solver"]["update_expressions"][sym]
                expr_str = ODEToolboxUtils._rewrite_piecewise_into_ternary(expr_str)
                expr_ast = ModelParser.parse_expression(expr_str)
                # pretend that update expressions are in "equations" block, which should always be present,
                # as differential equations must have been defined to get here
                expr_ast.update_scope(synapse.get_equations_blocks()[0].get_scope())
                expr_ast.accept(ASTSymbolTableVisitor())
                namespace["numeric_update_expressions"][sym] = expr_ast

            namespace["numeric_cse_update_expressions"] = self._get_numeric_cse_update_expressions(synapse, metadata[synapse.get_name()]["numeric_solver"])

            ASTUtils.assign_numeric_non_numeric_state_variables(synapse, namespace["numeric_state_variables"],
                                                                {**namespace["numeric_update_expressions"], **namespace["numeric_cse_update_expressions"]},
                                                                {**namespace.get("update_expressions", {}), **self._get_analytic_cse_update_expressions(synapse, metadata)},
                                                                metadata)

        if metadata is not None and synapse.name in metadata.keys():
            namespace["spike_updates"] = metadata[synapse.name]["spike_updates"]
            namespace["post_spike_updates"] = metadata[synapse.name]["post_spike_updates"]
            namespace["pre_spike_updates"] = metadata[synapse.name]["pre_spike_updates"]

        # special case for NEST delay variable (state or parameter)
        self._check_delay_variable_codegen_opt(synapse)

        synapse_name_stripped = removesuffix(removesuffix(synapse.name.split("_with_")[0], "_"), FrontendConfiguration.suffix)
        if self.get_option("delay_variable") and synapse_name_stripped in self.get_option("delay_variable").keys():
            namespace["nest_codegen_opt_delay_variable"] = self.get_option("delay_variable")[synapse_name_stripped]

        # special case for NEST weight variable (state or parameter)
        if synapse_name_stripped in self.get_option("weight_variable").keys() and ASTUtils.get_variable_by_name(synapse, self.get_option("weight_variable")[synapse_name_stripped]):
            namespace["synapse_weight_variable"] = self.get_option("weight_variable")[synapse_name_stripped]
        else:
            namespace["synapse_weight_variable"] = ""

        # homogeneous parameters (stored in the synapse common properties)
        namespace["homogeneous_parameters"] = self._get_homogeneous_parameters(synapse)

        # axonal delays
        namespace["synapse_has_axonal_delay"] = synapse_name_stripped in self.get_option("axonal_delay_synapses")
        if namespace["synapse_has_axonal_delay"] and not namespace["nest_has_axonal_delays"]:
            raise CodeGenerationException("Synapse \"" + synapse_name_stripped + "\" was specified in the \"axonal_delay_synapses\" code generator option, but the targeted NEST Simulator version (" + str(self.get_option("nest_version")) + ") does not support axonal delays")

        # whether retrospective weight corrections for predominantly axonal delays are generated (only for synapses that depend on postsynaptic spikes or state, that is, for synapses co-generated with a postsynaptic neuron)
        namespace["axonal_delay_corrections"] = namespace["synapse_has_axonal_delay"] \
            and "paired_neuron_name" in namespace.keys() \
            and namespace["neuron_supports_axonal_delay_corrections"] \
            and not namespace["vt_ports"] \
            and not (namespace["state_vars_that_need_continuous_buffering"] and namespace["continuous_state_buffering_method"] == "continuous_time_buffer")

        return namespace

    def _get_neuron_model_namespace(self,
                                    neuron: ASTModel,
                                    metadata: Dict[str, Dict[str, Any]]) -> Dict:
        r"""
        Returns a standard namespace with often required functionality.
        :param neuron: a single neuron instance
        :return: a map from name to functionality.
        """
        namespace = self._get_model_namespace(neuron, metadata)
        if metadata is not None and neuron.name in metadata.keys() and "paired_synapses" in metadata[neuron.name].keys() and metadata[neuron.name]["paired_synapses"]:

            if "state_vars_that_need_continuous_buffering" in metadata[neuron.name].keys():
                assert self.get_option("continuous_state_buffering_method") in ["continuous_time_buffer", "post_spike_based"]
                namespace["neuron_state_vars_that_need_continuous_buffering"] = metadata[neuron.name]["state_vars_that_need_continuous_buffering"]
                namespace["neuron_state_vars_that_need_continuous_buffering_transformed_iv"] = metadata[neuron.name]["state_vars_that_need_continuous_buffering_transformed_iv"]
            else:
                namespace["neuron_state_vars_that_need_continuous_buffering"] = []

            if "extra_on_emit_spike_stmts_from_synapses" in metadata[neuron.name].keys():
                namespace["extra_on_emit_spike_stmts_from_synapses"] = metadata[neuron.name]["extra_on_emit_spike_stmts_from_synapses"]
            namespace["paired_synapses"] = metadata[neuron.name]["paired_synapses"]
            if "paired_synapse_original_models" in metadata[neuron.name].keys():
                namespace["paired_synapse_original_models"] = metadata[neuron.name]["paired_synapse_original_models"]
            namespace["post_spike_updates"] = metadata[neuron.name]["post_spike_updates"]

            namespace["transferred_variables"] = []
            namespace["transferred_variables_syms"] = {}
            if "transferred_variables" in metadata[neuron.name].keys():
                namespace["transferred_variables"] = [item for val_list in metadata[neuron.name]["transferred_variables"].values() for item in val_list]
                namespace["transferred_variables_syms"] = {var: neuron.get_equations_blocks()[0].get_scope().resolve_to_symbol(var, SymbolKind.VARIABLE) for var in namespace["transferred_variables"]}
            namespace["transferred_variables"] = metadata[neuron.name]["transferred_variables"]

        namespace["neuronName"] = neuron.get_name()
        namespace["neuron"] = neuron
        namespace["moduleName"] = FrontendConfiguration.get_module_name()
        namespace["has_spike_input"] = ASTUtils.has_spike_input(neuron.get_body())
        namespace["has_continuous_input"] = ASTUtils.has_continuous_input(neuron.get_body())
        namespace["has_state_vectors"] = neuron.has_state_vectors()
        namespace["vector_symbols"] = neuron.get_vector_symbols()
        namespace["names_namespace"] = neuron.get_name() + "_names"

        if self.option_exists("neuron_parent_class"):
            namespace["neuron_parent_class"] = self.get_option("neuron_parent_class")
            namespace["neuron_parent_class_include"] = self.get_option("neuron_parent_class_include")

        namespace["UnitTypeSymbol"] = pynestml.symbols.unit_type_symbol.UnitTypeSymbol
        namespace["SymbolKind"] = pynestml.symbols.symbol.SymbolKind

        namespace["initial_values"] = {}
        namespace["variable_symbols"] = {}
        namespace["analytic_state_variables_moved"] = []
        namespace["numeric_state_variables_moved"] = []
        namespace["purely_numeric_state_variables_moved"] = []

        if namespace["uses_analytic_solver"]:
            if "paired_synapses" in metadata[neuron.name].keys():
                namespace["analytic_state_variables"] = []
                for sv in metadata[neuron.get_name()]["analytic_solver"]["state_variables"]:
                    moved = False
                    if "recursive_vars_used" in metadata[neuron.name].keys():
                        for synapse_name in metadata[neuron.name]["recursive_vars_used"].keys():
                            for mv in metadata[neuron.name]["recursive_vars_used"][synapse_name]:
                                name_snip = mv + "__"
                                if name_snip == sv[:len(name_snip)]:
                                    # this variable was moved from synapse to neuron
                                    if not sv in namespace["analytic_state_variables_moved"]:
                                        namespace["analytic_state_variables_moved"].append(sv)
                                        moved = True
                    if not moved:
                        namespace["analytic_state_variables"].append(sv)
                namespace["variable_symbols"].update({sym: neuron.get_equations_blocks()[0].get_scope().resolve_to_symbol(
                    sym, SymbolKind.VARIABLE) for sym in namespace["analytic_state_variables_moved"]})
            else:
                namespace["analytic_state_variables"] = metadata[neuron.get_name()]["analytic_solver"]["state_variables"]

            namespace["variable_symbols"].update({sym: neuron.get_equations_blocks()[0].get_scope().resolve_to_symbol(sym, SymbolKind.VARIABLE) for sym in namespace["analytic_state_variables"]})

            for sym, expr in metadata[neuron.get_name()]["analytic_solver"]["initial_values"].items():
                namespace["initial_values"][sym] = expr

            namespace["update_expressions"] = {}
            for sym in namespace["analytic_state_variables"] + namespace["analytic_state_variables_moved"]:
                update_expressions = metadata[neuron.name]["analytic_solver"]["update_expressions"][sym]
                expr_str = ODEToolboxUtils._rewrite_piecewise_into_ternary(update_expressions)
                expr_ast = ModelParser.parse_expression(expr_str)
                # pretend that update expressions are in "equations" block, which should always be present, as differential equations must have been defined to get here
                expr_ast.update_scope(neuron.get_equations_blocks()[0].get_scope())
                expr_ast.accept(ASTSymbolTableVisitor())
                namespace["update_expressions"][sym] = expr_ast

                # Check if the update expression has delay variables
                if ASTUtils.has_equation_with_delay_variable(metadata[neuron.name]["equations_with_delay_vars"], sym):
                    marks_delay_vars_visitor = ASTMarkDelayVarsVisitor()
                    expr_ast.accept(marks_delay_vars_visitor)

                # Check if the update expressions have vector variables and update the vector parameters
                for eqn in metadata[neuron.name]["equations_with_vector_vars"]:
                    for var in eqn.rhs.get_variables():
                        sets_vector_param_in_update_expr_visitor = ASTSetVectorParameterInUpdateExpressionVisitor(var)
                        expr_ast.accept(sets_vector_param_in_update_expr_visitor)

            namespace["propagators"] = metadata[neuron.name]["analytic_solver"]["propagators"]

            namespace["propagators_are_state_dependent"] = False
            for prop_name, prop_expr in namespace["propagators"].items():
                prop_expr_ast = ModelParser.parse_expression(prop_expr)

                for var_sym in neuron.get_state_symbols():
                    if var_sym.get_symbol_name() in [var.get_name() for var in prop_expr_ast.get_variables()]:
                        namespace["propagators_are_state_dependent"] = True

        # convert variables from ASTVariable instances to strings
        _names = self.non_equations_state_variables[neuron.get_name()]
        _names = [ASTUtils.to_ode_toolbox_processed_name(var.get_complete_name()) for var in _names]
        namespace["non_equations_state_variables"] = _names

        if namespace["uses_numeric_solver"]:
            namespace["numeric_state_variables_moved"] = []
            if "paired_synapses" in metadata[neuron.name].keys():
                namespace["numeric_state_variables"] = []
                for sv in metadata[neuron.get_name()]["numeric_solver"]["state_variables"]:
                    moved = False
                    for mv in metadata[neuron.name]["recursive_vars_used"]:
                        name_snip = mv + "__"
                        if name_snip == sv[:len(name_snip)]:
                            # this variable was moved from synapse to neuron
                            if not sv in namespace["numeric_state_variables_moved"]:
                                namespace["numeric_state_variables_moved"].append(sv)
                                moved = True
                    if not moved:
                        namespace["numeric_state_variables"].append(sv)
                namespace["variable_symbols"].update({sym: neuron.get_equations_blocks()[0].get_scope().resolve_to_symbol(
                    sym, SymbolKind.VARIABLE) for sym in namespace["numeric_state_variables_moved"]})
            else:
                namespace["numeric_state_variables"] = metadata[neuron.get_name()]["numeric_solver"]["state_variables"]

            for var_name in namespace["numeric_state_variables"]:
                for equations_block in neuron.get_equations_blocks():
                    sym = equations_block.get_scope().resolve_to_symbol(var_name, SymbolKind.VARIABLE)
                    if sym:
                        namespace["variable_symbols"].update({var_name: sym})
                        break

            assert not any([sym is None for sym in namespace["variable_symbols"].values()])
            for sym, expr in metadata[neuron.get_name()]["numeric_solver"]["initial_values"].items():
                namespace["initial_values"][sym] = expr

            if "paired_synapses" in dir(neuron):
                if "analytic_state_variables_moved" in namespace.keys():
                    for paired_synapse, paired_synapse_original_model in zip(metadata[neuron.name]["paired_synapses"], metadata[neuron.name]["paired_synapse_original_models"]):
                        namespace["purely_numeric_state_variables_moved"] = list(
                            set(namespace["numeric_state_variables_moved"]) - set(namespace["analytic_state_variables_moved"]))

                else:
                    namespace["purely_numeric_state_variables_moved"] = namespace["numeric_state_variables_moved"]

            namespace["numeric_update_expressions"] = {}

            sym_list = []
            sym_list.extend(namespace["numeric_state_variables"])
            sym_list.extend(namespace["numeric_state_variables_moved"])

            for sym in sym_list:
                expr_str = metadata[neuron.get_name()]["numeric_solver"]["update_expressions"][sym]
                expr_str = ODEToolboxUtils._rewrite_piecewise_into_ternary(expr_str)
                expr_ast = ModelParser.parse_expression(expr_str)
                # pretend that update expressions are in "equations" block, which should always be present, as differential equations must have been defined to get here
                expr_ast.update_scope(neuron.get_equations_blocks()[0].get_scope())
                expr_ast.accept(ASTSymbolTableVisitor())
                namespace["numeric_update_expressions"][sym] = expr_ast

                # Check if the update expression has delay variables
                if ASTUtils.has_equation_with_delay_variable(metadata[neuron.name]["equations_with_delay_vars"], sym):
                    marks_delay_vars_visitor = ASTMarkDelayVarsVisitor()
                    expr_ast.accept(marks_delay_vars_visitor)

            namespace["numeric_cse_update_expressions"] = self._get_numeric_cse_update_expressions(neuron, metadata[neuron.get_name()]["numeric_solver"])

            # for each ASTVariable: set its origin (if numeric in ode_state[], otherwise in S_)
            numeric_state_variable_names = namespace["numeric_state_variables"]
            if "paired_synapses" in dir(neuron):
                numeric_state_variable_names.extend([var for sublist in namespace["purely_numeric_state_variables_moved"] for var in sublist])
                if "analytic_state_variables_moved" in namespace.keys():
                    for paired_synapse, paired_synapse_original_model in zip(metadata[neuron.name]["paired_synapses"], metadata[neuron.name]["paired_synapse_original_models"]):
                        numeric_state_variable_names.extend(namespace["analytic_state_variables_moved"][paired_synapse_original_model.name])
            namespace["numerical_state_symbols"] = numeric_state_variable_names
            ASTUtils.assign_numeric_non_numeric_state_variables(neuron, numeric_state_variable_names,
                                                                {**namespace["numeric_update_expressions"], **namespace["numeric_cse_update_expressions"]},
                                                                {**namespace.get("update_expressions", {}), **self._get_analytic_cse_update_expressions(neuron, metadata)},
                                                                metadata)
        namespace["spike_updates"] = metadata[neuron.name]["spike_updates"]

        neuron_name_without_suffix = removesuffix(neuron.get_name(), FrontendConfiguration.suffix)
        namespace["precise_spike_timing"] = NESTPreciseSpikeTimingUtils.is_precise_spike_timing_neuron(self.get_option("precise_spike_timing"), neuron.get_name(), neuron_name_without_suffix)
        if namespace["precise_spike_timing"]:
            self._add_precise_spike_timing_to_namespace(neuron, namespace, metadata)

        namespace["recordable_state_variables"] = []
        for state_block in neuron.get_state_blocks():
            for decl in state_block.get_declarations():
                for var in decl.get_variables():
                    sym = var.get_scope().resolve_to_symbol(var.get_complete_name(), SymbolKind.VARIABLE)

                    if isinstance(sym.get_type_symbol(), (UnitTypeSymbol, RealTypeSymbol, IntegerTypeSymbol)) \
                       and not ASTUtils.is_delta_kernel(neuron.get_kernel_by_name(sym.name)) \
                       and sym.is_recordable:
                        namespace["recordable_state_variables"].append(var)

        namespace["parameter_vars_with_iv"] = []
        for parameters_block in neuron.get_parameters_blocks():
            for decl in parameters_block.get_declarations():
                for var in decl.get_variables():
                    sym = var.get_scope().resolve_to_symbol(var.get_complete_name(), SymbolKind.VARIABLE)

                    if sym.has_declaring_expression() and (not neuron.get_kernel_by_name(sym.name)):
                        namespace["parameter_vars_with_iv"].append(var)

        namespace["recordable_inline_expressions"] = [sym for sym in neuron.get_inline_expression_symbols()
                                                      if isinstance(sym.get_type_symbol(), (UnitTypeSymbol, RealTypeSymbol, IntegerTypeSymbol))
                                                      and sym.is_recordable]

        namespace["use_gap_junctions"] = self.get_option("gap_junctions")["enable"]
        if namespace["use_gap_junctions"]:
            namespace["gap_junction_membrane_potential_variable"] = self.get_option("gap_junctions")["membrane_potential_variable"]

            var = ASTUtils.get_state_variable_by_name(neuron, self.get_option("gap_junctions")["membrane_potential_variable"])
            namespace["gap_junction_membrane_potential_variable_is_numeric"] = "_is_numeric" in dir(var) and var._is_numeric

            namespace["gap_junction_membrane_potential_variable_cpp"] = NESTVariablePrinter(expression_printer=None).print(var)
            namespace["gap_junction_port"] = self.get_option("gap_junctions")["gap_current_port"]

        return namespace

    def _add_precise_spike_timing_to_namespace(self, neuron: ASTModel, namespace: Dict[str, Any], metadata: Dict[str, Dict[str, Any]]) -> None:
        r"""
        Check that the neuron can be generated with precise spike timing (raising an exception if not), and add the information needed by the templates to the namespace.

        See :py:class:`NESTPreciseSpikeTimingUtils` for details.
        """
        errors = NESTPreciseSpikeTimingUtils.get_unsupported_features(neuron,
                                                                      metadata[neuron.name],
                                                                      uses_numeric_solver=namespace["uses_numeric_solver"],
                                                                      propagators_are_state_dependent=namespace.get("propagators_are_state_dependent", False),
                                                                      gap_junctions_enabled=self.get_option("gap_junctions")["enable"])
        if errors:
            for error in errors:
                code, message = Messages.get_precise_spike_timing_unsupported(neuron.get_name(), error)
                Logger.log_message(neuron, code, message, neuron.get_source_position(), LoggingLevel.ERROR)

            raise CodeGenerationException("Cannot generate code with precise spike timing for neuron \"" + neuron.get_name() + "\": " + "; ".join(errors))

        # timer variables: mapping from the variable name to its rate of change
        namespace["precise_timer_variables"] = NESTPreciseSpikeTimingUtils.get_timer_variables(metadata[neuron.name]["analytic_solver"])

        # internals that are recomputed for each ministep
        namespace["precise_timestep_dependent_internals"] = NESTPreciseSpikeTimingUtils.get_timestep_dependent_internals(neuron)

        # spiking input ports, in the order of their index in the event queue
        namespace["precise_spike_input_ports"] = [port.name for port in neuron.get_spike_input_ports()]

        code, message = Messages.get_precise_spike_timing_info(neuron.get_name(), list(namespace["precise_timer_variables"].keys()))
        Logger.log_message(neuron, code, message, neuron.get_source_position(), LoggingLevel.INFO)

    def update_symbol_table(self, model) -> None:
        """
        Update symbol table and scope.
        """
        SymbolTable.delete_model_scope(model.get_name())
        symbol_table_visitor = ASTSymbolTableVisitor()
        model.accept(symbol_table_visitor)
        SymbolTable.add_model_scope(model.get_name(), model.get_scope())

    def get_spike_update_expressions(self, neuron: ASTModel, kernel_buffers, solver_dicts, delta_factors, metadata) -> Tuple[Dict[str, ASTAssignment], Dict[str, ASTAssignment]]:
        r"""
        Generate the equations that update the dynamical variables when incoming spikes arrive. To be invoked after
        ode-toolbox.

        For example, a resulting `assignment_str` could be "I_kernel_in += (inh_spikes/nS) * 1". The values are taken from the initial values for each corresponding dynamical variable, either from ode-toolbox or directly from user specification in the model.
        from the initial values for each corresponding dynamical variable, either from ode-toolbox or directly from
        user specification in the model.

        Note that for kernels, `initial_values` actually contains the increment upon spike arrival, rather than the
        initial value of the corresponding ODE dimension.
        ``spike_updates`` is a mapping from input port name (as a string) to update expressions.

        ``post_spike_updates`` is a mapping from kernel name (as a string) to update expressions.
        """
        spike_updates = {}
        post_spike_updates = {}

        for kernel, spike_input_port in kernel_buffers:
            if ASTUtils.is_delta_kernel(kernel):
                continue

            spike_input_port_name = spike_input_port.get_variable().get_name()
            orig_port_name = spike_input_port_name.split("__for_")[0]

            if not spike_input_port_name in spike_updates.keys():
                spike_updates[spike_input_port_name] = []

            is_post_port = False
            if "__with_" in neuron.name:
                orig_neuron_name, orig_synapse_name = neuron.name.split("__with_")
                orig_neuron_name = orig_neuron_name.removesuffix(FrontendConfiguration.suffix)
                orig_synapse_name = orig_synapse_name.removesuffix(FrontendConfiguration.suffix)

                if "neuron_synapse_pairs" in self._options.keys():
                    is_post_port = CodeGeneratorUtils.is_post_port(orig_port_name, orig_neuron_name, orig_synapse_name, neuron_synapse_pairs=self._options["neuron_synapse_pairs"])

            if is_post_port:
                orig_port_name = spike_input_port_name[:spike_input_port_name.index("__for_")]
                for paired_synapse in metadata[neuron.name]["paired_synapses"]:
                    buffer_type = paired_synapse.get_scope().resolve_to_symbol(orig_port_name, SymbolKind.VARIABLE).get_type_symbol()
                    if buffer_type is not None:
                        break
            else:
                # not a post port
                variable_name = spike_input_port_name

                buffer_type = neuron.get_scope().resolve_to_symbol(variable_name, SymbolKind.VARIABLE).get_type_symbol()

            assert not buffer_type is None

            for kernel_var in kernel.get_variables():
                for var_order in range(ASTUtils.get_kernel_var_order_from_ode_toolbox_result(kernel_var.get_name(), solver_dicts)):
                    kernel_spike_buf_name = ASTUtils.construct_kernel_X_spike_buf_name(kernel_var.get_name(), spike_input_port, var_order)
                    expr = ASTUtils.get_initial_value_from_ode_toolbox_result(kernel_spike_buf_name, solver_dicts)
                    assert expr is not None, "Initial value not found for kernel " + kernel_var
                    expr = str(expr)
                    if expr in ["0", "0.", "0.0"]:
                        continue    # skip adding the statement if we are only adding zero
                    assignment_str = kernel_spike_buf_name + " += "
                    if is_post_port:
                        assignment_str += "1."
                    else:
                        var_name = str(spike_input_port)
                        assignment_str += "(" + var_name + ")"

                    if not expr in ["1.", "1.0", "1"]:
                        assignment_str += " * (" + expr + ")"

                    if not buffer_type.print_nestml_type() in ["1.", "1.0", "1", "real", "integer"]:
                        assignment_str += " / (1 " + buffer_type.print_nestml_type() + ")"

                    ast_assignment = ModelParser.parse_assignment(assignment_str)
                    ast_assignment.update_scope(neuron.get_scope())
                    ast_assignment.accept(ASTSymbolTableVisitor())

                    if neuron.get_scope().resolve_to_symbol(spike_input_port_name, SymbolKind.VARIABLE) is None:
                        # this case covers variables that were moved from synapse to the neuron
                        post_spike_updates[kernel_var.get_name()] = ast_assignment
                    elif is_post_port:
                        Logger.log_message(None, None, "Adding post assignment string: " + str(ast_assignment), None, LoggingLevel.INFO)
                        spike_updates[spike_input_port_name].append(ast_assignment)
                    else:
                        spike_updates[spike_input_port_name].append(ast_assignment)

        for k, factor in delta_factors.items():
            var = k[0]
            inport = k[1]
            assignment_str = var.get_name() + "'" * (var.get_differential_order() - 1) + " += "
            if not factor in ["1.", "1.0", "1"]:
                factor_expr = ModelParser.parse_expression(factor)
                factor_expr.update_scope(neuron.get_scope())
                factor_expr.accept(ASTSymbolTableVisitor())
                assignment_str += "(" + self._printer_no_origin.print(factor_expr) + ") * "

            is_post_port = False
            if "__with_" in neuron.name:
                orig_port_name = inport.name.split("__for_")[0]
                orig_neuron_name, orig_synapse_name = neuron.name.split("__with_")
                orig_neuron_name = orig_neuron_name.removesuffix(FrontendConfiguration.suffix)
                orig_synapse_name = orig_synapse_name.removesuffix(FrontendConfiguration.suffix)

                if "neuron_synapse_pairs" in self._options.keys():
                    is_post_port = CodeGeneratorUtils.is_post_port(orig_port_name, orig_neuron_name, orig_synapse_name, neuron_synapse_pairs=self._options["neuron_synapse_pairs"])

            if is_post_port:
                buffer_type = metadata[neuron.name]["paired_synapse"].get_scope().resolve_to_symbol(orig_port_name, SymbolKind.VARIABLE).get_type_symbol()
            else:
                buffer_type = neuron.get_scope().resolve_to_symbol(inport.get_name(), SymbolKind.VARIABLE).get_type_symbol()

            assignment_str += str(inport)
            if not buffer_type.print_nestml_type() in ["1.", "1.0", "1"]:
                assignment_str += " / (1 " + buffer_type.print_nestml_type() + ")"
            ast_assignment = ModelParser.parse_assignment(assignment_str)
            ast_assignment.update_scope(neuron.get_scope())
            ast_assignment.accept(ASTSymbolTableVisitor())

            inport_name = inport.get_name()
            if inport.has_vector_parameter():
                inport_name += "_" + str(ASTUtils.get_numeric_vector_size(inport))
            if not inport_name in spike_updates.keys():
                spike_updates[inport_name] = []

            spike_updates[inport_name].append(ast_assignment)

        return spike_updates, post_spike_updates
