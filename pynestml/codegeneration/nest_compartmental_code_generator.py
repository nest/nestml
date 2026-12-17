# -*- coding: utf-8 -*-
#
# nest_compartmental_code_generator.py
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

from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple, Union

try:
    # Available in the standard library starting with Python 3.12
    from typing import override
except ImportError:
    # Fallback for Python 3.8 - 3.11
    from typing_extensions import override

import datetime
import os
import re

from jinja2 import TemplateRuntimeError

import odetoolbox

import pynestml
from pynestml.cocos.co_cos_manager import CoCosManager
from pynestml.codegeneration.code_generator import CodeGenerator
from pynestml.codegeneration.code_generator_utils import CodeGeneratorUtils
from pynestml.codegeneration.nest_code_generator import NESTCodeGenerator
from pynestml.codegeneration.nest_assignments_helper import NestAssignmentsHelper
from pynestml.codegeneration.nest_declarations_helper import NestDeclarationsHelper
from pynestml.codegeneration.nest_tools import NESTTools
from pynestml.codegeneration.printers.constant_printer import ConstantPrinter
from pynestml.codegeneration.printers.cpp_expression_printer import CppExpressionPrinter
from pynestml.codegeneration.printers.cpp_printer import CppPrinter
from pynestml.codegeneration.printers.cpp_simple_expression_printer import CppSimpleExpressionPrinter
from pynestml.codegeneration.printers.gsl_variable_printer import GSLVariablePrinter
from pynestml.codegeneration.printers.nest_cpp_function_call_printer import NESTCppFunctionCallPrinter
from pynestml.codegeneration.printers.nest_cpp_type_symbol_printer import NESTCppTypeSymbolPrinter
from pynestml.codegeneration.printers.nest_gsl_function_call_printer import NESTGSLFunctionCallPrinter
from pynestml.codegeneration.printers.nest_variable_printer import NESTVariablePrinter
from pynestml.codegeneration.printers.nestml_printer import NESTMLPrinter
from pynestml.codegeneration.printers.ode_toolbox_expression_printer import ODEToolboxExpressionPrinter
from pynestml.codegeneration.printers.ode_toolbox_function_call_printer import ODEToolboxFunctionCallPrinter
from pynestml.codegeneration.printers.ode_toolbox_variable_printer import ODEToolboxVariablePrinter
from pynestml.codegeneration.printers.sympy_simple_expression_printer import SympySimpleExpressionPrinter
from pynestml.frontend.frontend_configuration import FrontendConfiguration
from pynestml.meta_model.ast_assignment import ASTAssignment
from pynestml.meta_model.ast_block_with_variables import ASTBlockWithVariables
from pynestml.meta_model.ast_input_port import ASTInputPort
from pynestml.meta_model.ast_kernel import ASTKernel
from pynestml.meta_model.ast_model import ASTModel
from pynestml.meta_model.ast_node_factory import ASTNodeFactory
from pynestml.meta_model.ast_variable import ASTVariable
from pynestml.symbol_table.symbol_table import SymbolTable
from pynestml.symbols.symbol import SymbolKind
from pynestml.transformers.convolutions_to_buffers_transformer import ConvolutionsToBuffersTransformer
from pynestml.transformers.inline_expression_expansion_transformer import InlineExpressionExpansionTransformer
from pynestml.utils.global_info_enricher import GlobalInfoEnricher
from pynestml.utils.global_processing import GlobalProcessing
from pynestml.utils.ast_vector_parameter_setter_and_printer_factory import ASTVectorParameterSetterAndPrinterFactory
from pynestml.utils.mechanism_processing import MechanismProcessing
from pynestml.utils.channel_processing import ChannelProcessing
from pynestml.utils.concentration_processing import ConcentrationProcessing
from pynestml.utils.continuous_input_processing import ContinuousInputProcessing
from pynestml.utils.con_in_info_enricher import ConInInfoEnricher
from pynestml.utils.conc_info_enricher import ConcInfoEnricher
from pynestml.utils.ast_utils import ASTUtils
from pynestml.utils.chan_info_enricher import ChanInfoEnricher
from pynestml.utils.logger import Logger
from pynestml.utils.logger import LoggingLevel
from pynestml.utils.messages import Messages
from pynestml.utils.model_parser import ModelParser
from pynestml.utils.string_utils import removesuffix
from pynestml.utils.synapse_processing import SynapseProcessing
from pynestml.utils.syns_info_enricher import SynsInfoEnricher
from pynestml.visitors.ast_parent_visitor import ASTParentVisitor
from pynestml.utils.recs_info_enricher import RecsInfoEnricher
from pynestml.utils.receptor_processing import ReceptorProcessing
from pynestml.visitors.ast_random_number_generator_visitor import ASTRandomNumberGeneratorVisitor
from pynestml.visitors.ast_symbol_table_visitor import ASTSymbolTableVisitor


class NESTCompartmentalCodeGenerator(CodeGenerator):
    r"""
    Code generator for a C++ NEST extension module.

    Options:
    - **neuron_parent_class**: The C++ class from which the generated NESTML neuron class inherits. Examples: ``"ArchivingNode"``, ``"StructuralPlasticityNode"``. Default: ``"ArchivingNode"``.
    - **neuron_parent_class_include**: The C++ header filename to include that contains **neuron_parent_class**. Default: ``"archiving_node.h"``.
    - **neuron_synapse_pairs**: List of pairs of (neuron, synapse) model names.
      XXX: TODO: support explicit continuous synapse-port to neuron-variable mappings for compartmental co-generation, analogous to the point-neuron ``post_ports`` tuple/list associations.
    - **synapse_models**: List of synapse model names. Instructs the code generator that models with these names are synapse models.
    - **preserve_expressions**: Set to True, or a list of strings corresponding to individual variable names, to disable internal rewriting of expressions, and return same output as input expression where possible. Only applies to variables specified as first-order differential equations. (This parameter is passed to ODE-toolbox.)
    - **use_alternative_expM**: If :python:`False`, use the sympy function ``sympy.exp`` to compute the matrix exponential. If :python:`True`, use an alternative function (see :py:func:`odetoolbox.sympy_helpers.expMt` for details). This can be useful as calls to ``sympy.exp`` can sometimes take a very large amount of time. (This parameter is directly passed to ODE-toolbox.)
    - **simplify_expression**: For all expressions ``expr`` that are rewritten by ODE-toolbox: the contents of this parameter string are ``eval()``ed in Python to obtain the final output expression. Override for custom expression simplification steps. Example: ``sympy.simplify(expr)``. Default: ``"sympy.logcombine(sympy.powsimp(sympy.expand(expr)))"``. (This parameter is passed to ODE-toolbox.)
    - **templates**: Path containing jinja templates used to generate code for NEST simulator.
        - **path**: Path containing jinja templates used to generate code for NEST simulator.
        - **model_templates**: A list of the jinja templates or a relative path to a directory containing the templates related to the neuron model(s).
        - **module_templates**: A list of the jinja templates or a relative path to a directory containing the templates related to generating the NEST module.
    - **nest_version**: A string identifying the version of NEST Simulator to generate code for. The string corresponds to the NEST Simulator git repository tag or git branch name, for instance, ``"v3.9"`` or ``"main"``. The default is the empty string, which causes the NEST version to be automatically identified from the ``nest`` Python module.
    - **delay_variable**: A mapping identifying, for each synapse (the name of which is given as a key), the variable or parameter in the model that corresponds with the NEST ``Connection`` class delay property. (Optional.)
    - **weight_variable**: Like ``delay_variable``, but for synaptic weight.
    - **use_fastexp**: Use a bounded polynomial approximation for exponential propagators in generated compartmental mechanism updates. Default: ``False``. This can improve performance, but spike shape is not necessarily preserved; benchmark spike-time accuracy for the concrete model, for example see ``tests/nest_compartmental_tests/test__fastexp_spike_timing_sweep.py``.
    - **use_fast_math**: Select floating-point compiler relaxations for generated compartmental code. Supported values are ``"None"`` for no additional relaxations, ``"soft-fast"`` for conservative relaxations, and ``"fast"`` for ``-ffast-math``. Default: ``"fast"``.
    - **enable_cse**: If ``True``, run common subexpression elimination for compartmental mechanism expressions. Default: ``True``.
    - **fp_precision**: Floating-point precision for compartmental state and helper variables. Supported values: ``"double"``. ``"single"`` is reserved for upcoming single-precision support and currently raises an error.
    """

    _default_options = {
        "neuron_synapse_pairs": [],
        "neuron_models": [],
        "synapse_models": [],
        "use_fastexp": False,
        "use_fast_math": "fast",
        "enable_cse": True,
        "neuron_parent_class": "ArchivingNode",
        "neuron_parent_class_include": "archiving_node.h",
        "preserve_expressions": True,
        "use_alternative_expM": False,
        "simplify_expression": "sympy.logcombine(sympy.powsimp(sympy.expand(expr)))",
        "templates": {
            "path": "resources_nest_compartmental/cm_neuron",
            "model_templates": {
                "neuron": [
                    "cm_neuroncurrents_@NEURON_NAME@.cpp.jinja2",
                    "cm_neuroncurrents_@NEURON_NAME@.h.jinja2",
                    "fastexp_v4_@NEURON_NAME@.h.jinja2",
                    "@NEURON_NAME@.cpp.jinja2",
                    "@NEURON_NAME@.h.jinja2",
                    "cm_tree_@NEURON_NAME@.cpp.jinja2",
                    "cm_tree_@NEURON_NAME@.h.jinja2"]},
            "module_templates": ["setup"]},
        "nest_version": "",
        "compartmental_variable_name": "v_comp",
        "self_spikes_port": "self_spikes",
        "fp_precision": "double",
        "delay_variable": {},
        "weight_variable": {}
    }

    _variable_matching_template = r"(\b)({})(\b)"
    _model_templates = dict()
    _module_templates = list()

    def __init__(self, options: Optional[Mapping[str, Any]] = None):
        self._nest_code_generator = NESTCodeGenerator(options)
        super().__init__(options)

        # auto-detect NEST Simulator installed version
        if not self.option_exists("nest_version") or not self.get_option("nest_version"):
            from pynestml.codegeneration.nest_tools import NESTTools
            nest_version = NESTTools.detect_nest_version()
            self.set_options({"nest_version": nest_version})

        self.analytic_solver = {}
        self.numeric_solver = {}
        # those state variables not defined as an ODE in the equations block
        self.non_equations_state_variables = {}

        self._fp_precision = self.get_option("fp_precision")
        self.setup_template_env()

        self.setup_printers()

        # maps kernel names to their analytic solutions separately
        # this is needed for the cm_syns case
        self.kernel_name_to_analytic_solver = {}

    def setup_printers(self):
        self._constant_printer = ConstantPrinter()
        exp_function = "std::exp"
        if self.get_option("use_fastexp"):
            propagator_exp_function = "cm_fast_propagator_exp"
        elif self._fp_precision == "single":
            propagator_exp_function = "bounded_propagator_expf"
        else:
            propagator_exp_function = exp_function

        # C++/NEST API printers
        self._type_symbol_printer = NESTCppTypeSymbolPrinter()
        self._nest_variable_printer = NESTVariablePrinter(expression_printer=None, with_origin=True,
                                                          with_vector_parameter=True)
        self._nest_function_call_printer = NESTCppFunctionCallPrinter(None, exp_function=exp_function)
        self._nest_function_call_printer_no_origin = NESTCppFunctionCallPrinter(None, exp_function=exp_function)

        self._printer = CppExpressionPrinter(
            simple_expression_printer=CppSimpleExpressionPrinter(variable_printer=self._nest_variable_printer,
                                                                 constant_printer=self._constant_printer,
                                                                 function_call_printer=self._nest_function_call_printer))
        self._nest_variable_printer._expression_printer = self._printer
        self._nest_function_call_printer._expression_printer = self._printer
        self._nest_printer = CppPrinter(expression_printer=self._printer)

        self._nest_variable_printer_no_origin = NESTVariablePrinter(None, with_origin=False,
                                                                    with_vector_parameter=True,
                                                                    enforce_getter=False)
        self._printer_no_origin = CppExpressionPrinter(
            simple_expression_printer=CppSimpleExpressionPrinter(variable_printer=self._nest_variable_printer_no_origin,
                                                                 constant_printer=self._constant_printer,
                                                                 function_call_printer=self._nest_function_call_printer_no_origin))
        self._nest_variable_printer_no_origin._expression_printer = self._printer_no_origin
        self._nest_function_call_printer_no_origin._expression_printer = self._printer_no_origin

        self._nest_variable_printer_no_origin_propagator = NESTVariablePrinter(
            None,
            with_origin=False,
            with_vector_parameter=True,
            enforce_getter=False)
        self._nest_function_call_printer_no_origin_propagator = NESTCppFunctionCallPrinter(
            None,
            exp_function=propagator_exp_function)
        self._printer_no_origin_propagator = CppExpressionPrinter(
            simple_expression_printer=CppSimpleExpressionPrinter(
                variable_printer=self._nest_variable_printer_no_origin_propagator,
                constant_printer=self._constant_printer,
                function_call_printer=self._nest_function_call_printer_no_origin_propagator))
        self._nest_variable_printer_no_origin_propagator._expression_printer = self._printer_no_origin_propagator
        self._nest_function_call_printer_no_origin_propagator._expression_printer = self._printer_no_origin_propagator

        # GSL printers
        self._gsl_variable_printer = GSLVariablePrinter(None)
        self._gsl_function_call_printer = NESTGSLFunctionCallPrinter(None)

        self._gsl_printer = CppExpressionPrinter(
            simple_expression_printer=CppSimpleExpressionPrinter(variable_printer=self._gsl_variable_printer,
                                                                 constant_printer=self._constant_printer,
                                                                 function_call_printer=self._gsl_function_call_printer))
        self._gsl_function_call_printer._expression_printer = self._gsl_printer

        # ODE-toolbox printers
        self._ode_toolbox_variable_printer = ODEToolboxVariablePrinter(None)
        self._ode_toolbox_function_call_printer = ODEToolboxFunctionCallPrinter(None)
        self._ode_toolbox_printer = ODEToolboxExpressionPrinter(
            simple_expression_printer=SympySimpleExpressionPrinter(
                variable_printer=self._ode_toolbox_variable_printer,
                constant_printer=self._constant_printer,
                function_call_printer=self._ode_toolbox_function_call_printer))
        self._ode_toolbox_variable_printer._expression_printer = self._ode_toolbox_printer
        self._ode_toolbox_function_call_printer._expression_printer = self._ode_toolbox_printer

    def raise_helper(self, msg):
        raise TemplateRuntimeError(msg)

    def set_options(self, options: Mapping[str, Any]) -> Mapping[str, Any]:
        if not options:
            return {}
        if "use_fastexp" in options and not isinstance(options["use_fastexp"], bool):
            raise ValueError("`use_fastexp` must be a bool.")
        if "use_fast_math" in options:
            if not isinstance(options["use_fast_math"], str):
                raise ValueError("`use_fast_math` must be a string.")
            if options["use_fast_math"] not in ["None", "soft-fast", "fast"]:
                raise ValueError("`use_fast_math` must be one of 'None', 'soft-fast', or 'fast'.")
        if "enable_cse" in options and not isinstance(options["enable_cse"], bool):
            raise ValueError("`enable_cse` must be a bool.")
        if "fp_precision" in options:
            if options["fp_precision"] != "double":
                raise ValueError("Single precision for the NEST compartmental code generator is not supported yet; this is coming in the future.")
        if options.get("use_fastexp"):
            code, message = Messages.get_cm_fastexp_accuracy_warning()
            Logger.log_message(code=code, message=message, log_level=LoggingLevel.WARNING)
        self._nest_code_generator.set_options(options)
        ret = super().set_options(options)
        self._fp_precision = self.get_option("fp_precision")
        self.setup_template_env()
        self.setup_printers()

        return ret

    def generate_code(self,
                      models: Iterable[ASTModel],
                      metadata: Dict[str, Dict[str, Any]]) -> None:
        neurons, synapses = CodeGeneratorUtils.get_model_types_from_names(models, synapse_models=self.get_option(
            "synapse_models"))
        synapses_per_neuron = self.arrange_synapses_per_neuron(neurons, synapses)
        self.analyse_transform_neurons(neurons, metadata)
        self.analyse_transform_synapses(synapses, metadata)
        self.generate_compartmental_neurons(neurons, synapses_per_neuron, metadata)
        self.generate_module_code(neurons, metadata)

    @override
    def generate_module_code(self, neurons: List[ASTModel], metadata: Dict[str, Dict[str, Any]]) -> None:
        """t
        Generates code that is necessary to integrate neuron models into the NEST infrastructure.
        :param neurons: a list of neurons
        """
        namespace = self._get_module_namespace(neurons)
        if not os.path.exists(FrontendConfiguration.get_target_path()):
            os.makedirs(FrontendConfiguration.get_target_path())

        for _module_templ in self._module_templates:
            file_name_parts = os.path.basename(
                _module_templ.filename).split(".")
            assert len(
                file_name_parts) >= 3, "Template file name should be in the format: ``<rendered file name>.<rendered file extension>.jinja2``"
            file_extension = file_name_parts[-2]
            if file_extension in ["cpp", "h"]:
                filename = FrontendConfiguration.get_module_name()
            else:
                filename = file_name_parts[0]

            file_path = str(os.path.join(
                FrontendConfiguration.get_target_path(), filename))
            with open(file_path + "." + file_extension, "w+") as f:
                f.write(str(_module_templ.render(namespace)))

        code, message = Messages.get_module_generated(
            FrontendConfiguration.get_target_path())
        Logger.log_message(None, code, message, None, LoggingLevel.INFO)

    def _get_nest_version_namespace(self) -> Dict:
        if not self.option_exists("nest_version") or not self.get_option("nest_version"):
            nest_version = NESTTools.detect_nest_version()
            self.set_options({"nest_version": nest_version})

        nest_version = self.get_option("nest_version")
        return {
            "nest_version": nest_version,
            "nest_version_dict": NESTTools.get_version_dict_from_version_string(nest_version)
        }

    def _get_module_namespace(self, neurons: List[ASTModel]) -> Dict:
        """
        Creates a namespace for generating NEST extension module code
        :param neurons: List of neurons
        :return: a context dictionary for rendering templates
        """
        namespace = {"neurons": neurons,
                     "moduleName": FrontendConfiguration.get_module_name(),
                     "fp_precision": self._fp_precision,
                     "use_fastexp": self.get_option("use_fastexp"),
                     "use_fast_math": self.get_option("use_fast_math"),
                     "nestml_version": pynestml.__version__,
                     "now": datetime.datetime.utcnow()}
        namespace.update(self._get_nest_version_namespace())

        # neuron specific file names in compartmental case
        neuron_name_to_filename = dict()
        for neuron in neurons:
            neuron_name_to_filename[neuron.get_name()] = {
                "neuroncurrents": self.get_cm_syns_neuroncurrents_file_prefix(neuron),
                "main": self.get_cm_syns_main_file_prefix(neuron),
                "tree": self.get_cm_syns_tree_file_prefix(neuron),
                "fastexp": self.get_cm_syns_fastexp_file_prefix(neuron)
            }
        namespace["perNeuronFileNamesCm"] = neuron_name_to_filename

        # compartmental case files that are not neuron specific - currently
        # empty
        namespace["sharedFileNamesCmSyns"] = {
        }

        return namespace

    def get_cm_syns_compartmentcurrents_file_prefix(self, neuron):
        return "cm_compartmentcurrents_" + neuron.get_name()

    def get_cm_syns_neuroncurrents_file_prefix(self, neuron):
        return "cm_neuroncurrents_" + neuron.get_name()

    def get_cm_syns_main_file_prefix(self, neuron):
        return neuron.get_name()

    def get_cm_syns_tree_file_prefix(self, neuron):
        return "cm_tree_" + neuron.get_name()

    def get_cm_syns_fastexp_file_prefix(self, neuron):
        return "fastexp_v4_" + neuron.get_name()

    def get_stdp_synapse_main_file_prefix(self, synapse):
        return synapse.get_name()

    def analyse_transform_neurons(self, neurons: List[ASTModel], metadata: Dict[str, Dict[str, Any]]) -> None:
        """
        Analyse and transform a list of neurons.
        :param neurons: a list of neurons.
        """
        for neuron in neurons:
            code, message = Messages.get_start_code_generation(
                neuron.get_name())
            Logger.log_message(None, code, message, None, LoggingLevel.INFO)
            spike_updates, post_spike_updates = self.analyse_neuron(neuron, metadata)

            neuron.spike_updates = spike_updates
            neuron.post_spike_updates = post_spike_updates

    def analyse_transform_synapses(self, synapses: List[ASTModel], metadata: Dict[str, Dict[str, Any]]) -> None:
        """
        Analyse and transform a list of synapses.
        :param synapses: a list of synapses.
        """
        synapse_post_port_options = SynapseProcessing.normalize_synapse_post_port_options(
            self.get_option("neuron_synapse_pairs"))
        for synapse in synapses:
            Logger.log_message(None, None, "Analysing/transforming synapse {}.".format(synapse.get_name()), None,
                               LoggingLevel.INFO)
            SynapseProcessing.process(synapse, synapse_post_port_options)
            self.analyse_synapse(synapse, metadata)
            SynapseProcessing.update_syn_info(
                SynsInfoEnricher.enrich_with_additional_info([synapse], SynapseProcessing.get_syn_info()))

    def analyse_synapse(self, synapse: ASTModel, metadata: Dict[str, Dict[str, Any]]):  # -> Dict[str, ASTAssignment]:
        """
        Analyse and transform a single synapse.
        :param synapse: a single synapse.
        """

        code, message = Messages.get_start_processing_model(synapse.get_name())
        Logger.log_message(synapse, code, message, synapse.get_source_position(), LoggingLevel.INFO)

        spike_updates = {}
        if synapse.get_equations_blocks():
            if len(synapse.get_equations_blocks()) > 1:
                raise Exception("Only one equations block per model supported for now")

            equations_block = synapse.get_equations_blocks()[0]

            ConvolutionsToBuffersTransformer().transform([synapse], metadata)
            kernel_buffers = metadata[synapse.name]["kernel_buffers"]
            delta_factors = metadata[synapse.name]["delta_factors"]

            # substitute inline expressions with each other
            # such that no inline expression references another inline expression;
            # deference inline_expressions inside ode_equations
            InlineExpressionExpansionTransformer().transform([synapse], metadata)

            analytic_solver, numeric_solver = self.ode_toolbox_analysis(synapse, kernel_buffers)
            self.analytic_solver[synapse.get_name()] = analytic_solver
            self.numeric_solver[synapse.get_name()] = numeric_solver

            ASTUtils.remove_initial_values_for_kernels(synapse)
            kernels = ASTUtils.remove_kernel_definitions_from_equations_block(synapse)
            ASTUtils.update_initial_values_for_odes(synapse, [analytic_solver, numeric_solver])
            ASTUtils.remove_ode_definitions_from_equations_block(synapse)
            ASTUtils.create_initial_values_for_kernels(synapse, [analytic_solver, numeric_solver], kernels)
            ASTUtils.create_integrate_odes_combinations(synapse)
            ASTUtils.replace_variable_names_in_expressions(synapse, [analytic_solver, numeric_solver])
            self.update_symbol_table(synapse)

        else:
            self.update_symbol_table(synapse)

        return spike_updates

    def create_ode_indict(self, neuron: ASTModel, parameters_block: ASTBlockWithVariables, kernel_buffers: Mapping[ASTKernel, ASTInputPort]):
        odetoolbox_indict = self.transform_ode_and_kernels_to_json(
            neuron, parameters_block, kernel_buffers)
        odetoolbox_indict["options"] = {}

        return odetoolbox_indict

    def ode_solve_analytically(self, neuron: ASTModel, parameters_block: ASTBlockWithVariables, kernel_buffers: Mapping[ASTKernel, ASTInputPort]):
        odetoolbox_indict = self.create_ode_indict(
            neuron, parameters_block, kernel_buffers)

        full_solver_result = odetoolbox.analysis(
            odetoolbox_indict,
            disable_stiffness_check=True,
            disable_singularity_detection=True,
            disable_singularity_mitigation=True,
            disable_cse=True,    # CSE is not supported by the NEST compartmental code generator
            preserve_expressions=self.get_option("preserve_expressions"),
            use_alternative_expM=self.get_option("use_alternative_expM"),
            simplify_expression=self.get_option("simplify_expression"),
            log_level=FrontendConfiguration.logging_level)

        analytic_solver = None
        analytic_solvers = [
            x for x in full_solver_result if x["solver"] == "analytical"]
        assert len(
            analytic_solvers) <= 1, "More than one analytic solver not presently supported"
        if len(analytic_solvers) > 0:
            analytic_solver = analytic_solvers[0]

        return full_solver_result, analytic_solver

    def ode_toolbox_analysis(self, neuron: ASTModel,
                             kernel_buffers: Mapping[ASTKernel, ASTInputPort]):
        """
        Prepare data for ODE-toolbox input format, invoke ODE-toolbox analysis via its API, and return the output.
        """
        assert len(neuron.get_equations_blocks()) <= 1, "Only one equations block supported for now"
        assert len(neuron.get_parameters_blocks()) <= 1, "Only one parameters block supported for now"

        equations_block = neuron.get_equations_blocks()[0]

        if len(equations_block.get_kernels()) == 0 and len(
                equations_block.get_ode_equations()) == 0:
            # no equations defined -> no changes to the neuron
            return None, None

        parameters_block = None
        if len(neuron.get_parameters_blocks()):
            parameters_block = neuron.get_parameters_blocks()[0]

        solver_result, analytic_solver = self.ode_solve_analytically(
            neuron, parameters_block, kernel_buffers)

        # if numeric solver is required, generate a stepping function that
        # includes each state variable
        numeric_solver = None
        numeric_solvers = [
            x for x in solver_result if x["solver"].startswith("numeric")]

        if numeric_solvers:
            odetoolbox_indict = self.create_ode_indict(
                neuron, parameters_block, kernel_buffers)

            solver_result = odetoolbox.analysis(
                odetoolbox_indict,
                disable_stiffness_check=True,
                disable_singularity_detection=True,
                disable_singularity_mitigation=True,
                use_alternative_expM=self.get_option("use_alternative_expM"),
                disable_analytic_solver=True,
                disable_cse=True,    # CSE is not supported by the NEST compartmental code generator
                preserve_expressions=self.get_option("preserve_expressions"),
                simplify_expression=self.get_option("simplify_expression"),
                log_level=FrontendConfiguration.logging_level)
            numeric_solvers = [
                x for x in solver_result if x["solver"].startswith("numeric")]
            assert len(
                numeric_solvers) <= 1, "More than one numeric solver not presently supported"
            if len(numeric_solvers) > 0:
                numeric_solver = numeric_solvers[0]

        return analytic_solver, numeric_solver

    def find_non_equations_state_variables(self, neuron: ASTModel):
        assert len(neuron.get_state_blocks()) == 1, "Only one state block supported for now"
        assert len(neuron.get_equations_blocks()) == 1, "Only one equations block supported for now"

        non_equations_state_variables = []
        for decl in neuron.get_state_blocks()[0].get_declarations():
            for var in decl.get_variables():
                # check if this variable is not in equations

                # if there is no equations, all variables are not in equations
                if not neuron.get_equations_blocks():
                    non_equations_state_variables.append(var)
                    continue

                    # check if equation name is also a state variable
                used_in_eq = False
                for ode_eq in neuron.get_equations_blocks()[0].get_ode_equations():
                    if ode_eq.get_lhs().get_name() == var.get_name():
                        used_in_eq = True
                        break

                # check for any state variables being used by a kernel
                for kern in neuron.get_equations_blocks()[0].get_kernels():
                    for kern_var in kern.get_variables():
                        if kern_var.get_name() == var.get_name():
                            used_in_eq = True
                            break

                # if no usage found at this point, we have a non-equation state
                # variable
                if not used_in_eq:
                    non_equations_state_variables.append(var)
        return non_equations_state_variables

    def analyse_neuron(self, neuron: ASTModel, metadata: Dict[str, Dict[str, Any]]) -> List[ASTAssignment]:
        """
        Analyse and transform a single neuron.
        :param neuron: a single neuron.
        :return: spike_updates: list of spike updates, see documentation for get_spike_update_expressions() for more information.
        """
        code, message = Messages.get_start_processing_model(neuron.get_name())
        Logger.log_message(neuron, code, message,
                           neuron.get_source_position(), LoggingLevel.INFO)

        assert len(neuron.get_equations_blocks()) <= 1, "Only one equations block supported for now"
        assert len(neuron.get_state_blocks()) <= 1, "Only one state block supported for now"
        neuron.accept(ASTParentVisitor())

        equations_block = neuron.get_equations_blocks()[0]

        if equations_block is None:
            # add all declared state variables as none of them are used in
            # equations block
            self.non_equations_state_variables[neuron.get_name()] = []
            self.non_equations_state_variables[neuron.get_name()].extend(
                ASTUtils.all_variables_defined_in_block(neuron.get_state_blocks()[0]))

            return []

        # run the ConvolutionsToBuffersTransformer to get kernel_buffers and delta_factors
        ConvolutionsToBuffersTransformer().transform([neuron], metadata)
        kernel_buffers = metadata[neuron.name]["kernel_buffers"]
        delta_factors = metadata[neuron.name]["delta_factors"]

        # substitute inline expressions with each other
        # such that no inline expression references another inline expression;
        # deference inline_expressions inside ode_equations
        InlineExpressionExpansionTransformer().transform([neuron], metadata)

        # generate update expressions using ode toolbox
        # for each equation in the equation block attempt to solve analytically
        # then attempt to solve numerically
        # "update_expressions" key in those solvers contains a mapping
        # {expression1: update_expression1, expression2: update_expression2}

        analytic_solver, numeric_solver = self.ode_toolbox_analysis(
            neuron, kernel_buffers)

        """
        # separate analytic solutions by kernel
        # this is is needed for the synaptic case
        self.kernel_name_to_analytic_solver[neuron.get_name(
        )] = self.ode_toolbox_anaysis_cm_syns(neuron, kernel_buffers)
        """

        self.analytic_solver[neuron.get_name()] = analytic_solver
        self.numeric_solver[neuron.get_name()] = numeric_solver

        # get all variables from state block that are not found in equations
        self.non_equations_state_variables[neuron.get_name()] = \
            self.find_non_equations_state_variables(neuron)

        # gather all variables used by kernels and delete their declarations
        # they will be inserted later again, but this time with values redefined
        # by odetoolbox, higher order variables don't get deleted here
        ASTUtils.remove_initial_values_for_kernels(neuron)

        # delete all kernels as they are all converted into buffers
        # and corresponding update formulas calculated by odetoolbox
        # Remember them in a variable though
        kernels = ASTUtils.remove_kernel_definitions_from_equations_block(
            neuron)

        # Every ODE variable (a variable of order > 0) is renamed according to ODE-toolbox conventions
        # their initial values are replaced by expressions suggested by ODE-toolbox.
        # Differential order can now be set to 0, becase they can directly represent the value of the derivative now.
        # initial value can be the same value as the originally stated one but
        # it doesn't have to be
        ASTUtils.update_initial_values_for_odes(
            neuron, [analytic_solver, numeric_solver])

        # restore state variables that were referenced by kernels
        # and set their initial values by those suggested by ODE-toolbox
        ASTUtils.create_initial_values_for_kernels(
            neuron, [analytic_solver, numeric_solver], kernels)

        # Inside all remaining expressions, translate all remaining variable names
        # according to the naming conventions of ODE-toolbox.
        ASTUtils.replace_variable_names_in_expressions(
            neuron, [analytic_solver, numeric_solver])

        # find all inline kernels defined as ASTSimpleExpression
        # that have a single kernel convolution aliasing variable ('__X__')
        # translate all remaining variable names according to the naming
        # conventions of ODE-toolbox
        ASTUtils.replace_convolution_aliasing_inlines(neuron)

        # generate how to calculate the next spike update
        self.update_symbol_table(neuron)
        # find any spike update expressions defined by the user
        spike_updates, post_spike_updates = self._nest_code_generator.get_spike_update_expressions(neuron,
                                                                                                   kernel_buffers,
                                                                                                   [analytic_solver,
                                                                                                    numeric_solver],
                                                                                                   delta_factors,
                                                                                                   metadata)

        return spike_updates, post_spike_updates

    def compute_name_of_generated_file(self, jinja_file_name, neuron):
        file_name_no_extension = os.path.basename(
            jinja_file_name).split(".")[0]

        file_name_calculators = {
            "NeuronCurrents": self.get_cm_syns_neuroncurrents_file_prefix,
            "Tree": self.get_cm_syns_tree_file_prefix,
            "Main": self.get_cm_syns_main_file_prefix,
            "fastexp": self.get_cm_syns_fastexp_file_prefix,
        }

        def compute_prefix(file_name):
            for indication, file_prefix_calculator in file_name_calculators.items():
                if file_name.lower().startswith(indication.lower()):
                    return file_prefix_calculator(neuron)
            return file_name_no_extension.lower() + "_" + neuron.get_name()

        file_extension = ""
        if file_name_no_extension.lower().endswith("class"):
            file_extension = "cpp"
        elif file_name_no_extension.lower().endswith("header"):
            file_extension = "h"
        else:
            file_extension = "unknown"

        return str(
            os.path.join(
                FrontendConfiguration.get_target_path(),
                compute_prefix(file_name_no_extension))) + "." + file_extension

    def getUniqueSuffix(self, neuron: ASTModel) -> str:
        ret = neuron.get_name().capitalize()
        underscore_pos = ret.find("_")
        while underscore_pos != -1:
            ret = ret[:underscore_pos] + ret[underscore_pos + 1:].capitalize()
            underscore_pos = ret.find("_")
        return ret

    def _get_neuron_model_namespace(self, neuron: ASTModel, paired_synapses: Optional[Sequence[ASTModel]] = None) -> Dict:
        """
        Returns a standard namespace for generating neuron code for NEST
        :param neuron: a single neuron instance
        :return: a context dictionary for rendering templates
        :rtype: dict
        """
        paired_synapses = paired_synapses or []

        namespace = {}

        namespace["nestml_version"] = pynestml.__version__
        namespace["now"] = datetime.datetime.utcnow()
        namespace["tracing"] = FrontendConfiguration.is_dev
        namespace["names_namespace"] = "names"

        # helper functions
        namespace["ast_node_factory"] = ASTNodeFactory
        namespace["assignments"] = NestAssignmentsHelper()
        namespace["utils"] = ASTUtils
        namespace["declarations"] = NestDeclarationsHelper(self._type_symbol_printer)

        # using random number generators?
        rng_visitor = ASTRandomNumberGeneratorVisitor()
        neuron.accept(rng_visitor)
        namespace["norm_rng"] = rng_visitor._norm_rng_is_used

        def _suffix_float_literals(expr: str) -> str:
            if self._fp_precision != "single":
                return expr
            # Suffix decimal/scientific literals at final C++ rendering time only.
            # Keep integers untouched.
            float_lit_re = re.compile(
                r"(?<![A-Za-z0-9_])"
                r"("
                r"(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?"
                r"|"
                r"\d+[eE][+-]?\d+"
                r")"
                r"(?![A-Za-z0-9_])"
            )
            return float_lit_re.sub(lambda m: m.group(1) + "f", expr)

        class FinalFloatSuffixPrinter:
            """
            Adds ``f`` suffixes after final C++ rendering in single precision.

            Doing this only in ``ConstantPrinter`` would miss float literals
            introduced directly by C++ printers, such as hard-coded ``1.0``
            results from expression rewrites. Keeping the suffix pass here
            makes those generated literals follow the same precision mode.
            """

            def __init__(self, base_printer):
                self._base_printer = base_printer

            def print(self, node):
                return _suffix_float_literals(self._base_printer.print(node))

            def __getattr__(self, attr):
                return getattr(self._base_printer, attr)

        render_printer = FinalFloatSuffixPrinter(self._nest_printer)
        render_printer_no_origin = FinalFloatSuffixPrinter(self._printer_no_origin)
        render_printer_no_origin_propagator = FinalFloatSuffixPrinter(self._printer_no_origin_propagator)

        # printers
        namespace["printer"] = render_printer
        namespace["printer_no_origin"] = render_printer_no_origin
        namespace["gsl_printer"] = self._gsl_printer
        namespace["nest_printer"] = render_printer
        namespace["nestml_printer"] = NESTMLPrinter()
        namespace["type_symbol_printer"] = self._type_symbol_printer

        class VectorPrinter():
            def __init__(self, neuron, printer):
                self.printer_factory = ASTVectorParameterSetterAndPrinterFactory(neuron, printer)
                self.std_vector_parameter = None

            def set_std_vector_parameter(self, index):
                self.std_vector_parameter = index

            def print(self, expression, index="i", black_list=[]):
                index_printer = self.printer_factory.create_ast_vector_parameter_setter_and_printer(index, black_list)
                return index_printer.print(expression)

            def printer(self, index="i", black_list=[]):
                return self.printer_factory.create_ast_vector_parameter_setter_and_printer(index, black_list)

        vector_printer = VectorPrinter(neuron, self._printer_no_origin)
        vector_printer.set_std_vector_parameter("i")
        vector_printer_propagator = VectorPrinter(neuron, render_printer_no_origin_propagator)
        vector_printer_propagator.set_std_vector_parameter("i")

        namespace["vector_printer"] = vector_printer
        namespace["vector_printer_propagator"] = vector_printer_propagator

        namespace["self_spikes_name"] = self.get_option("self_spikes_port")

        # NESTML syntax keywords
        namespace["PyNestMLLexer"] = {}
        from pynestml.generated.PyNestMLLexer import PyNestMLLexer
        for kw in dir(PyNestMLLexer):
            if kw.isupper():
                namespace["PyNestMLLexer"][kw] = eval("PyNestMLLexer." + kw)

        namespace.update(self._get_nest_version_namespace())
        namespace["fp_precision"] = self._fp_precision
        namespace["use_fastexp"] = self.get_option("use_fastexp")

        namespace["neuronName"] = neuron.get_name()
        namespace["neuron"] = neuron
        namespace["moduleName"] = FrontendConfiguration.get_module_name()
        namespace["has_spike_input"] = ASTUtils.has_spike_input(
            neuron.get_body())
        namespace["has_continuous_input"] = ASTUtils.has_continuous_input(
            neuron.get_body())

        namespace["neuron_parent_class"] = self.get_option(
            "neuron_parent_class")
        namespace["neuron_parent_class_include"] = self.get_option(
            "neuron_parent_class_include")

        namespace["PredefinedUnits"] = pynestml.symbols.predefined_units.PredefinedUnits
        namespace["PredefinedFunctions"] = pynestml.symbols.predefined_functions.PredefinedFunctions

        namespace["UnitTypeSymbol"] = pynestml.symbols.unit_type_symbol.UnitTypeSymbol
        namespace["SymbolKind"] = pynestml.symbols.symbol.SymbolKind

        namespace["initial_values"] = {}
        namespace["uses_analytic_solver"] = neuron.get_name() in self.analytic_solver.keys(
        ) and self.analytic_solver[neuron.get_name()] is not None
        if namespace["uses_analytic_solver"]:
            namespace["analytic_state_variables"] = self.analytic_solver[neuron.get_name(
            )]["state_variables"]
            namespace["analytic_variable_symbols"] = {
                sym: neuron.get_equations_blocks()[0].get_scope().resolve_to_symbol(
                    sym, SymbolKind.VARIABLE) for sym in namespace["analytic_state_variables"]}
            namespace["update_expressions"] = {}
            for sym, expr in self.analytic_solver[neuron.get_name(
            )]["initial_values"].items():
                namespace["initial_values"][sym] = expr
            for sym in namespace["analytic_state_variables"]:
                expr_str = self.analytic_solver[neuron.get_name(
                )]["update_expressions"][sym]
                expr_ast = ModelParser.parse_expression(expr_str)
                # pretend that update expressions are in "equations" block,
                # which should always be present, as differential equations
                # must have been defined to get here
                expr_ast.update_scope(
                    neuron.get_equations_blocks()[0].get_scope())
                expr_ast.accept(ASTSymbolTableVisitor())
                namespace["update_expressions"][sym] = expr_ast

            namespace["propagators"] = self.analytic_solver[neuron.get_name()]["propagators"]

        # convert variables from ASTVariable instances to strings
        _names = self.non_equations_state_variables[neuron.get_name()]
        _names = [ASTUtils.to_ode_toolbox_processed_name(
            var.get_complete_name()) for var in _names]
        namespace["non_equations_state_variables"] = _names

        namespace["uses_numeric_solver"] = neuron.get_name() in self.numeric_solver.keys(
        ) and self.numeric_solver[neuron.get_name()] is not None
        if namespace["uses_numeric_solver"]:
            namespace["numeric_state_variables"] = self.numeric_solver[neuron.get_name(
            )]["state_variables"]
            namespace["numeric_variable_symbols"] = {
                sym: neuron.get_equations_blocks()[0].get_scope().resolve_to_symbol(
                    sym, SymbolKind.VARIABLE) for sym in namespace["numeric_state_variables"]}
            assert not any(
                [sym is None for sym in namespace["numeric_variable_symbols"].values()])
            namespace["numeric_update_expressions"] = {}
            for sym, expr in self.numeric_solver[neuron.get_name(
            )]["initial_values"].items():
                namespace["initial_values"][sym] = expr
            for sym in namespace["numeric_state_variables"]:
                expr_str = self.numeric_solver[neuron.get_name(
                )]["update_expressions"][sym]
                expr_ast = ModelParser.parse_expression(expr_str)
                # pretend that update expressions are in "equations" block,
                # which should always be present, as differential equations
                # must have been defined to get here
                expr_ast.update_scope(
                    neuron.get_equations_blocks()[0].get_scope())
                expr_ast.accept(ASTSymbolTableVisitor())
                namespace["numeric_update_expressions"][sym] = expr_ast

        namespace["spike_updates"] = neuron.spike_updates

        namespace["recordable_state_variables"] = [
            sym for sym in neuron.get_state_symbols() if namespace["declarations"].get_domain_from_type(
                sym.get_type_symbol()) == "double" and sym.is_recordable and not ASTUtils.is_delta_kernel(
                neuron.get_kernel_by_name(
                    sym.name))]
        namespace["recordable_inline_expressions"] = [
            sym for sym in neuron.get_inline_expression_symbols() if namespace["declarations"].get_domain_from_type(
                sym.get_type_symbol()) == "double" and sym.is_recordable]

        # parameter symbols with initial values
        namespace["parameter_syms_with_iv"] = [sym for sym in neuron.get_parameter_symbols(
        ) if sym.has_declaring_expression() and (not neuron.get_kernel_by_name(sym.name))]
        namespace["cm_unique_suffix"] = self.getUniqueSuffix(neuron)

        # get the mechanisms info dictionaries and enrich them.
        enable_cse = self.get_option("enable_cse")
        exclude_propagator_init_from_cse = self.get_option("use_fastexp")

        namespace["chan_info"] = ChannelProcessing.get_mechs_info(neuron)
        namespace["chan_info"] = ChanInfoEnricher.enrich_with_additional_info(
            neuron, namespace["chan_info"], enable_cse=enable_cse,
            exclude_propagator_init_from_cse=exclude_propagator_init_from_cse)

        namespace["recs_info"] = ReceptorProcessing.get_mechs_info(neuron)
        namespace["recs_info"] = RecsInfoEnricher.enrich_with_additional_info(
            neuron, namespace["recs_info"], enable_cse=enable_cse,
            exclude_propagator_init_from_cse=exclude_propagator_init_from_cse)

        namespace["conc_info"] = ConcentrationProcessing.get_mechs_info(neuron)
        namespace["conc_info"] = ConcInfoEnricher.enrich_with_additional_info(
            neuron, namespace["conc_info"], enable_cse=enable_cse,
            exclude_propagator_init_from_cse=exclude_propagator_init_from_cse)

        namespace["con_in_info"] = ContinuousInputProcessing.get_mechs_info(neuron)
        namespace["con_in_info"] = ConInInfoEnricher.enrich_with_additional_info(
            neuron, namespace["con_in_info"], enable_cse=enable_cse,
            exclude_propagator_init_from_cse=exclude_propagator_init_from_cse)

        namespace["syns_info"] = SynsInfoEnricher.confirm_dependencies_for_synapses(paired_synapses,
                                                                                    SynapseProcessing.get_syn_info(),
                                                                                    namespace["chan_info"],
                                                                                    namespace["recs_info"],
                                                                                    namespace["conc_info"],
                                                                                    namespace["con_in_info"])

        namespace["global_info"] = GlobalProcessing.get_global_info(neuron)
        namespace["global_info"] = GlobalInfoEnricher.enrich_with_additional_info(neuron, namespace["global_info"])

        chan_info_string = MechanismProcessing.print_dictionary(namespace["chan_info"], 0)
        recs_info_string = MechanismProcessing.print_dictionary(namespace["recs_info"], 0)
        conc_info_string = MechanismProcessing.print_dictionary(namespace["conc_info"], 0)
        con_in_info_string = MechanismProcessing.print_dictionary(namespace["con_in_info"], 0)
        if paired_synapses:
            syns_info_string = MechanismProcessing.print_dictionary(namespace["syns_info"], 0)
        else:
            syns_info_string = ""
        global_info_string = MechanismProcessing.print_dictionary(namespace["global_info"], 0)
        code, message = Messages.get_mechs_dictionary_info(chan_info_string, recs_info_string, conc_info_string,
                                                           con_in_info_string, syns_info_string, global_info_string)

        Logger.log_message(None, code, message, None, LoggingLevel.DEBUG)

        neuron_specific_filenames = {
            "neuroncurrents": self.get_cm_syns_neuroncurrents_file_prefix(neuron),
            "main": self.get_cm_syns_main_file_prefix(neuron),
            "tree": self.get_cm_syns_tree_file_prefix(neuron),
            "fastexp": self.get_cm_syns_fastexp_file_prefix(neuron)}

        namespace["neuronSpecificFileNamesCmSyns"] = neuron_specific_filenames

        # there is no shared files any more
        namespace["sharedFileNamesCmSyns"] = {
        }

        namespace["types_printer"] = self._type_symbol_printer

        # python utils
        namespace["set"] = set

        return namespace

    def update_symbol_table(self, neuron):
        """
        Update symbol table and scope.
        """
        SymbolTable.delete_model_scope(neuron.get_name())
        symbol_table_visitor = ASTSymbolTableVisitor()
        neuron.accept(symbol_table_visitor)
        CoCosManager.check_cocos(neuron, after_ast_rewrite=True)
        SymbolTable.add_model_scope(neuron.get_name(), neuron.get_scope())

    def _get_ast_variable(self, neuron, var_name) -> Optional[ASTVariable]:
        """
        Grab the ASTVariable corresponding to the initial value by this name
        """
        for decl in neuron.get_state_blocks()[0].get_declarations():
            for var in decl.variables:
                if var.get_name() == var_name:
                    return var
        return None

    def create_initial_values_for_ode_toolbox_odes(
            self, neuron, solver_dicts, kernel_buffers, kernels):
        """
        Add the variables used in ODEs from the ode-toolbox result dictionary as ODEs in NESTML AST.
        """
        for solver_dict in solver_dicts:
            if solver_dict is None:
                continue
            for var_name in solver_dict["initial_values"].keys():
                # original initial value expressions should have been removed
                # to make place for ode-toolbox results
                assert not ASTUtils.declaration_in_state_block(
                    neuron, var_name)

        for solver_dict in solver_dicts:
            if solver_dict is None:
                continue

            for var_name, expr in solver_dict["initial_values"].items():
                # here, overwrite is allowed because initial values might be
                # repeated between numeric and analytic solver

                if ASTUtils.variable_in_kernels(var_name, kernels):
                    expr = "0"  # for kernels, "initial value" returned by ode-toolbox is actually the increment value; the actual initial value is assumed to be 0

                if not ASTUtils.declaration_in_state_block(neuron, var_name):
                    ASTUtils.add_declaration_to_state_block(
                        neuron, var_name, expr)

    def transform_ode_and_kernels_to_json(
            self,
            neuron: ASTModel,
            parameters_block,
            kernel_buffers):
        """
        Converts AST node to a JSON representation suitable for passing to ode-toolbox.

        Each kernel has to be generated for each spike buffer convolve in which it occurs, e.g. if the NESTML model code contains the statements

            convolve(G, ex_spikes)
            convolve(G, in_spikes)

        then `kernel_buffers` will contain the pairs `(G, ex_spikes)` and `(G, in_spikes)`, from which two ODEs will be generated, with dynamical state (variable) names `G__X__ex_spikes` and `G__X__in_spikes`.

        :param parameters_block: ASTBlockWithVariables
        :return: Dict
        """
        odetoolbox_indict = {}
        odetoolbox_indict["dynamics"] = []
        equations_block = neuron.get_equations_blocks()[0]

        for equation in equations_block.get_ode_equations():
            # n.b. includes single quotation marks to indicate differential
            # order
            lhs = ASTUtils.to_ode_toolbox_name(
                equation.get_lhs().get_complete_name())
            rhs = self._ode_toolbox_printer.print(equation.get_rhs())
            entry = {"expression": lhs + " = " + rhs}
            symbol_name = equation.get_lhs().get_name()
            symbol = equations_block.get_scope().resolve_to_symbol(
                symbol_name, SymbolKind.VARIABLE)

            entry["initial_values"] = {}
            symbol_order = equation.get_lhs().get_differential_order()
            for order in range(symbol_order):
                iv_symbol_name = symbol_name + "'" * order
                initial_value_expr = neuron.get_initial_value(iv_symbol_name)
                if initial_value_expr:
                    expr = self._ode_toolbox_printer.print(initial_value_expr)
                    entry["initial_values"][ASTUtils.to_ode_toolbox_name(
                        iv_symbol_name)] = expr
            odetoolbox_indict["dynamics"].append(entry)

        # write a copy for each (kernel, spike buffer) combination
        for kernel, spike_input_port in kernel_buffers:

            if ASTUtils.is_delta_kernel(kernel):
                # delta function -- skip passing this to ode-toolbox
                continue

            for kernel_var in kernel.get_variables():
                expr = ASTUtils.get_expr_from_kernel_var(
                    kernel, kernel_var.get_complete_name())
                kernel_order = kernel_var.get_differential_order()
                kernel_X_spike_buf_name_ticks = ASTUtils.construct_kernel_X_spike_buf_name(
                    kernel_var.get_name(), spike_input_port, kernel_order, diff_order_symbol="'")

                ASTUtils.replace_rhs_variables(expr, kernel_buffers)

                entry = {}
                entry["expression"] = kernel_X_spike_buf_name_ticks + " = " + str(expr)

                # initial values need to be declared for order 1 up to kernel
                # order (e.g. none for kernel function f(t) = ...; 1 for kernel
                # ODE f'(t) = ...; 2 for f''(t) = ... and so on)
                entry["initial_values"] = {}
                for order in range(kernel_order):
                    iv_sym_name_ode_toolbox = ASTUtils.construct_kernel_X_spike_buf_name(
                        kernel_var.get_name(), spike_input_port, order, diff_order_symbol="'")
                    symbol_name_ = kernel_var.get_name() + "'" * order
                    symbol = equations_block.get_scope().resolve_to_symbol(
                        symbol_name_, SymbolKind.VARIABLE)
                    assert symbol is not None, "Could not find initial value for variable " + symbol_name_
                    initial_value_expr = symbol.get_declaring_expression()
                    assert initial_value_expr is not None, "No initial value found for variable name " + symbol_name_
                    entry["initial_values"][iv_sym_name_ode_toolbox] = self._ode_toolbox_printer.print(
                        initial_value_expr)

                odetoolbox_indict["dynamics"].append(entry)

        odetoolbox_indict["parameters"] = {}
        if parameters_block is not None:
            for decl in parameters_block.get_declarations():
                for var in decl.variables:
                    odetoolbox_indict["parameters"][var.get_complete_name(
                    )] = self._ode_toolbox_printer.print(decl.get_expression())

        return odetoolbox_indict

    def generate_compartmental_neuron_code(self, neuron: ASTModel, metadata: Dict[str, Dict[str, Any]], paired_synapses=None) -> None:
        paired_synapses = paired_synapses or []
        self.generate_model_code(neuron.get_name(),
                                 model_templates=self._model_templates["neuron"],
                                 template_namespace=self._get_neuron_model_namespace(neuron, paired_synapses),
                                 metadata=metadata,
                                 model_name_escape_string="@NEURON_NAME@")

    def generate_compartmental_neurons(self, neurons: Sequence[ASTModel], paired_synapses: dict, metadata: Dict[str, Dict[str, Any]]) -> None:
        """
        Generate code for the given neurons.

        :param neurons: a list of neurons.
        """
        from pynestml.frontend.frontend_configuration import FrontendConfiguration
        neuron_index = 0
        for neuron in neurons:
            self.generate_compartmental_neuron_code(neuron, metadata, paired_synapses[neuron.get_name()])
            if not Logger.has_errors(neuron):
                code, message = Messages.get_code_generated(neuron.get_name(),
                                                            FrontendConfiguration.get_target_path())
                Logger.log_message(neuron, code, message, neuron.get_source_position(), LoggingLevel.INFO)
            neuron_index += 1

    def arrange_synapses_per_neuron(self, neurons: Sequence[ASTModel], synapses: Sequence[ASTModel]):
        neurons_by_name = {neuron.get_name(): neuron for neuron in neurons}
        synapses_by_name = {synapse.get_name(): synapse for synapse in synapses}
        paired_synapses = {neuron_name: list() for neuron_name in neurons_by_name.keys()}

        neuron_synapse_pairs = self.get_option("neuron_synapse_pairs")
        for pair in neuron_synapse_pairs:
            neuron_name = pair["neuron"] + FrontendConfiguration.suffix
            if neuron_name not in neurons_by_name:
                code, message = Messages.get_unknown_neuron_synapse_pair_model("neuron", pair["neuron"])
                Logger.log_message(code=code, message=message, log_level=LoggingLevel.ERROR)
                raise Exception(message)

            for synapse_name in pair["synapses"].keys():
                synapse_model_name = synapse_name + FrontendConfiguration.suffix
                if synapse_model_name not in synapses_by_name:
                    code, message = Messages.get_unknown_neuron_synapse_pair_model("synapse", synapse_name)
                    Logger.log_message(code=code, message=message, log_level=LoggingLevel.ERROR)
                    raise Exception(message)

                paired_synapses[neuron_name].append(synapses_by_name[synapse_model_name])

        return paired_synapses
