# -*- coding: utf-8 -*-
#
# spinnaker2_code_generator.py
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

from typing import Any, Dict, Iterable, List, Mapping, Optional

try:
    # Available in the standard library starting with Python 3.12
    from typing import override
except ImportError:
    # Fallback for Python 3.8 - 3.11
    from typing_extensions import override

import math
import os

from pynestml.codegeneration.code_generator_utils import CodeGeneratorUtils
from pynestml.codegeneration.nest_code_generator import NESTCodeGenerator
from pynestml.codegeneration.printers.constant_printer import ConstantPrinter
from pynestml.codegeneration.printers.cpp_printer import CppPrinter
from pynestml.codegeneration.printers.cpp_variable_printer import CppVariablePrinter
from pynestml.codegeneration.printers.python_expression_printer import PythonExpressionPrinter
from pynestml.codegeneration.printers.python_function_call_printer import PythonFunctionCallPrinter
from pynestml.codegeneration.printers.python_simple_expression_printer import PythonSimpleExpressionPrinter
from pynestml.codegeneration.printers.spinnaker2_c_constant_printer import SpiNNaker2CConstantPrinter
from pynestml.codegeneration.printers.spinnaker2_c_expression_printer import SpiNNaker2CExpressionPrinter
from pynestml.codegeneration.printers.spinnaker2_c_function_call_printer import SpiNNaker2CFunctionCallPrinter
from pynestml.codegeneration.printers.spinnaker2_c_simple_expression_printer import SpiNNaker2CSimpleExpressionPrinter
from pynestml.codegeneration.printers.spinnaker2_c_type_symbol_printer import SpiNNaker2CTypeSymbolPrinter
from pynestml.codegeneration.printers.spinnaker2_c_variable_printer import SpiNNaker2CVariablePrinter
from pynestml.codegeneration.printers.spinnaker2_python_parameter_variable_printer import SpiNNaker2PythonParameterVariablePrinter
from pynestml.exceptions.code_generator_options_exception import CodeGeneratorOptionsException
from pynestml.frontend.frontend_configuration import FrontendConfiguration
from pynestml.meta_model.ast_model import ASTModel
from pynestml.symbols.boolean_type_symbol import BooleanTypeSymbol
from pynestml.symbols.integer_type_symbol import IntegerTypeSymbol
from pynestml.symbols.real_type_symbol import RealTypeSymbol
from pynestml.symbols.symbol import SymbolKind
from pynestml.symbols.unit_type_symbol import UnitTypeSymbol
from pynestml.utils.ast_utils import ASTUtils
from pynestml.utils.logger import Logger, LoggingLevel


class SpiNNaker2CodeGenerator(NESTCodeGenerator):
    r"""
    Code generator for the SpiNNaker2 neuromorphic platform, using the py-spinnaker2 software stack.

    For each neuron model, the following is generated into the target directory:

    - ``<model_name>/``: the C sources of the SpiNNaker2 application (the code that runs on the ARM cores of the chip), together with a ``CMakeLists.txt``. The application is built on top of the shared neuron application code in py-spinnaker2 (``spiking_neuron_models/shared``), and is compiled by py-spinnaker2 on demand, when a network that contains the model is run.
    - ``<model_name>.py``: a Python module containing the py-spinnaker2 application class (a subclass of ``BaseNeuronApplication``) for the model, which defines the memory layout, the default parameter values and the recordable state variables. Call ``register()`` from this module to make the model available to ``spinnaker2.snn.Population`` under the name ``<model_name>``.

    Only neuron models are supported (no synapse models). Spikes that arrive at the neuron are summed per timestep (excitatory minus inhibitory weights; on SpiNNaker2, the sign of the weight in a projection determines its synapse type). The model can have at most one spike input port, which receives this summed weight, so ``onReceive`` blocks are executed at most once per timestep. Weights are stored as unsigned integers in the synaptic words. Continuous-time input ports are not connected to anything on SpiNNaker2 and are always zero.

    Options:

    - **preserve_expressions**: Set to True, or a list of strings corresponding to individual variable names, to disable internal rewriting of expressions, and return same output as input expression where possible. Only applies to variables specified as first-order differential equations. (This parameter is passed to ODE-toolbox.)
    - **simplify_expression**: For all expressions ``expr`` that are rewritten by ODE-toolbox: the contents of this parameter string are ``eval()``ed in Python to obtain the final output expression. Override for custom expression simplification steps. Example: ``sympy.simplify(expr)``. Default: ``"sympy.logcombine(sympy.powsimp(sympy.expand(expr)))"``. (This parameter is passed to ODE-toolbox.)
    - **templates**: Path containing jinja templates used to generate code.
        - **path**: Path containing jinja templates used to generate code.
        - **model_templates**: A list of the jinja templates or a relative path to a directory containing the neuron model templates. Templates in a subdirectory named ``app`` are rendered into the application directory ``<target_path>/<model_name>/``, all others into the target path.
            - **neuron**: A list of neuron model jinja templates.
        - **module_templates**: A list of the jinja templates or a relative path to a directory containing the templates related to generating the module/package.
    - **solver**: A string identifying the preferred ODE solver. ``"analytic"`` for propagator solver preferred; fallback to numeric solver in case ODEs are not analytically solvable. Use ``"numeric"`` to disable analytic solver.
    - **numeric_solver**: The fixed-timestep numeric solver to use for ODEs that cannot be solved analytically: ``"rk4"`` (fourth-order Runge-Kutta; default) or ``"forward_euler"``.
    - **numeric_solver_substeps**: The number of steps of the numeric solver per simulation timestep (default: 1). Increase this for stiff dynamics.
    - **membrane_potential_variable**: The name of the state variable that corresponds to the membrane potential of the neuron (default: ``"V_m"``). This variable is recorded as ``"v"`` in py-spinnaker2 (``Population.get_voltages()``).
    - **timestep**: The default simulation resolution in ms (default: 1.0). This is the duration of one SpiNNaker2 timestep in model time, and can be changed after code generation by setting the ``resolution`` attribute of the generated application class.
    - **max_neurons_per_core**: The maximum number of neurons that are simulated on one processing element (default: 256).
    - **synapse_delay_bits**: The number of bits in a synaptic word that encode the delay (default: 3). The remaining bits of the 32-bit synaptic word that are not used for the delay, the synapse type and the index of the target neuron are used for the weight.
    - **error_log_address**: Address of the error log in the memory of the processing element. By default, a conservative value is computed based on the size of the state of the neuron. If the build of the generated application fails because sections overlap, try increasing this value (or decreasing **max_neurons_per_core**).
    - **data_specs_address**: Address of the data specification in the memory of the processing element. Must be larger than **error_log_address**; by default, set to **error_log_address** + 0xA00.
    """

    _default_options = {
        "preserve_expressions": False,
        "simplify_expression": "sympy.logcombine(sympy.powsimp(sympy.expand(expr)))",
        "templates": {
            "path": "resources_spinnaker2",
            "model_templates": {
                "neuron": ["@NEURON_NAME@.py.jinja2",
                           "app/CMakeLists.txt.jinja2",
                           "app/neuron_model_impl.h.jinja2",
                           "app/neuron_model_impl.c.jinja2",
                           "app/neuron_impl_nestml.h.jinja2"],
                "synapse": []
            },
            "module_templates": []
        },
        "solver": "analytic",
        "numeric_solver": "rk4",
        "numeric_solver_substeps": 1,
        "membrane_potential_variable": "V_m",
        "timestep": 1.,
        "max_neurons_per_core": 256,
        "synapse_delay_bits": 3,
        "error_log_address": None,
        "data_specs_address": None
    }

    # names of the memory regions that are defined by py-spinnaker2 for every neuron application; state variables with these names cannot be recorded under their own name
    RESERVED_REGION_NAMES = ["routing_table", "timer_config", "global_params", "synapse", "neuron_params", "spikes", "v", "time_done", "log", "profiling"]

    # parameter names that have a special meaning in py-spinnaker2 (``delay`` is decremented by one when written to the chip; ``reset`` and ``seed`` are global parameters of some applications)
    RESERVED_PARAMETER_NAMES = ["delay", "reset", "seed"]

    # address of the error log of the hand-written Izhikevich application in py-spinnaker2, which stores two words of state per neuron
    _BASE_ERROR_LOG_ADDRESS = 0x0000EA00
    _BASE_N_WORDS_PER_NEURON = 2
    _CODE_SIZE_MARGIN = 0x1000    # extra room for the (larger) generated code
    _ERROR_LOG_SIZE = 0xA00

    def __init__(self, options: Optional[Mapping[str, Any]] = None):
        super(NESTCodeGenerator, self).__init__({**SpiNNaker2CodeGenerator._default_options, **(options if options else {})})

        # make sure the SpiNNaker2 code generator contains all options that are present in the NEST code generator, as these are used by the parent class
        for k, v in NESTCodeGenerator._default_options.items():
            if not k in self._options.keys():
                self.add_options({k: v})

        self.non_equations_state_variables = {}  # those state variables not defined as an ODE in the equations block

        self.setup_template_env()
        self.setup_printers()

    def set_options(self, options: Mapping[str, Any]) -> Mapping[str, Any]:
        ret = super().set_options(options)

        if not self.get_option("numeric_solver") in ["rk4", "forward_euler"]:
            raise CodeGeneratorOptionsException("SpiNNaker2 code generator option \"numeric_solver\" should be either \"rk4\" or \"forward_euler\"; got: \"" + str(self.get_option("numeric_solver")) + "\"")

        if not (isinstance(self.get_option("numeric_solver_substeps"), int) and self.get_option("numeric_solver_substeps") >= 1):
            raise CodeGeneratorOptionsException("SpiNNaker2 code generator option \"numeric_solver_substeps\" should be an integer >= 1")

        return ret

    def setup_printers(self):
        self._constant_printer = SpiNNaker2CConstantPrinter()
        self._type_symbol_printer = SpiNNaker2CTypeSymbolPrinter()

        # C printers: main printer (variables are printed with their origin, e.g. ``neuron->V_m``)
        self._nest_variable_printer = SpiNNaker2CVariablePrinter(expression_printer=None, with_origin=True)
        self._nest_function_call_printer = SpiNNaker2CFunctionCallPrinter(None)
        self._printer = SpiNNaker2CExpressionPrinter(simple_expression_printer=SpiNNaker2CSimpleExpressionPrinter(variable_printer=self._nest_variable_printer,
                                                                                                                  constant_printer=self._constant_printer,
                                                                                                                  function_call_printer=self._nest_function_call_printer))
        self._nest_variable_printer._expression_printer = self._printer
        self._nest_function_call_printer._expression_printer = self._printer
        self._nest_printer = CppPrinter(expression_printer=self._printer)

        # C printers: without origin
        self._nest_variable_printer_no_origin = SpiNNaker2CVariablePrinter(None, with_origin=False)
        self._nest_function_call_printer_no_origin = SpiNNaker2CFunctionCallPrinter(None)
        self._printer_no_origin = SpiNNaker2CExpressionPrinter(simple_expression_printer=SpiNNaker2CSimpleExpressionPrinter(variable_printer=self._nest_variable_printer_no_origin,
                                                                                                                            constant_printer=self._constant_printer,
                                                                                                                            function_call_printer=self._nest_function_call_printer_no_origin))
        self._nest_variable_printer_no_origin._expression_printer = self._printer_no_origin
        self._nest_function_call_printer_no_origin._expression_printer = self._printer_no_origin

        # C printers: for the right-hand side of the ODEs that are integrated by the numeric solver (state variables are printed as elements of ``ode_state[]``)
        self._gsl_variable_printer = SpiNNaker2CVariablePrinter(None, with_origin=True, print_numeric_state_as_ode_state=True)
        self._gsl_function_call_printer = SpiNNaker2CFunctionCallPrinter(None)
        self._gsl_printer = SpiNNaker2CExpressionPrinter(simple_expression_printer=SpiNNaker2CSimpleExpressionPrinter(variable_printer=self._gsl_variable_printer,
                                                                                                                      constant_printer=self._constant_printer,
                                                                                                                      function_call_printer=self._gsl_function_call_printer))
        self._gsl_variable_printer._expression_printer = self._gsl_printer
        self._gsl_function_call_printer._expression_printer = self._gsl_printer
        self._gsl_printer_no_origin = self._gsl_printer

        # Python printer for the default values of parameters (evaluated on the host)
        self._py_param_variable_printer = SpiNNaker2PythonParameterVariablePrinter(None)
        self._py_param_function_call_printer = PythonFunctionCallPrinter(None)
        self._py_param_printer = PythonExpressionPrinter(simple_expression_printer=PythonSimpleExpressionPrinter(variable_printer=self._py_param_variable_printer,
                                                                                                                 constant_printer=ConstantPrinter(),
                                                                                                                 function_call_printer=self._py_param_function_call_printer))
        self._py_param_variable_printer._expression_printer = self._py_param_printer
        self._py_param_function_call_printer._expression_printer = self._py_param_printer

    @override
    def generate_code(self,
                      models: Iterable[ASTModel],
                      metadata: Dict[str, Dict[str, Any]]) -> None:
        neurons, synapses = CodeGeneratorUtils.get_model_types_from_names(models, synapse_models=self.get_option("synapse_models"))

        if synapses:
            raise Exception("The SpiNNaker2 target does not support synapse models yet (got: " + ", ".join([synapse.get_name() for synapse in synapses]) + ")")

        for neuron in neurons:
            self._check_model_is_supported(neuron)

        super().generate_code(neurons, metadata)

    def _check_model_is_supported(self, neuron: ASTModel) -> None:
        r"""Raise an exception if the model uses features that are not supported by the SpiNNaker2 target."""
        model_name = neuron.get_name()

        if len(neuron.get_spike_input_ports()) > 1:
            raise Exception("The SpiNNaker2 target supports at most one spike input port, but model \"" + model_name + "\" has " + str(len(neuron.get_spike_input_ports())) + ". On SpiNNaker2, all incoming spikes are summed into a single (signed) weight per timestep.")

        if neuron.has_vector_port() or neuron.get_vector_symbols():
            raise Exception("The SpiNNaker2 target does not support vectors (model \"" + model_name + "\")")

        if neuron.has_delay_variables():
            raise Exception("The SpiNNaker2 target does not support delay differential equations (model \"" + model_name + "\")")

        if neuron.get_functions():
            raise Exception("The SpiNNaker2 target does not support user-defined functions yet (model \"" + model_name + "\")")

        for parameter_name in [sym.get_symbol_name() for sym in neuron.get_parameter_symbols()]:
            if parameter_name in SpiNNaker2CodeGenerator.RESERVED_PARAMETER_NAMES:
                raise Exception("Parameter name \"" + parameter_name + "\" of model \"" + model_name + "\" is reserved by py-spinnaker2; please rename the parameter")

        for port in neuron.get_continuous_input_ports():
            Logger.log_message(neuron, None, "Continuous-time input port \"" + port.get_symbol_name() + "\" of model \"" + model_name + "\" is not connected on SpiNNaker2; its value will always be zero.", neuron.get_source_position(), LoggingLevel.WARNING)

    def generate_neuron_code(self, neuron: ASTModel, metadata: Dict[str, Dict[str, Any]]) -> None:
        r"""Render the templates for the given neuron. Templates that are in a subdirectory named ``app`` are rendered into the directory of the SpiNNaker2 application, ``<target_path>/<model_name>/``; others are rendered into the target path itself."""
        namespace = self._get_neuron_model_namespace(neuron, metadata)

        target_path = FrontendConfiguration.get_target_path()
        app_path = os.path.join(target_path, neuron.get_name())
        os.makedirs(app_path, exist_ok=True)

        for template in self._model_templates["neuron"]:
            template_dir_name = os.path.basename(os.path.dirname(template.filename))
            output_dir = app_path if template_dir_name == "app" else target_path

            file_name = os.path.basename(template.filename)
            assert file_name.endswith(".jinja2")
            file_name = file_name[:-len(".jinja2")].replace("@NEURON_NAME@", neuron.get_name())
            rendered_file_name = os.path.join(output_dir, file_name)

            Logger.log_message(message="Rendering template " + rendered_file_name, log_level=LoggingLevel.INFO)
            with open(rendered_file_name, "w+") as f:
                f.write(str(template.render(namespace)))

    def _get_neuron_model_namespace(self, neuron: ASTModel, metadata: Dict[str, Dict[str, Any]]) -> Dict:
        namespace = super()._get_neuron_model_namespace(neuron, metadata)

        namespace["CppVariablePrinter"] = CppVariablePrinter
        namespace["SpiNNaker2CVariablePrinter"] = SpiNNaker2CVariablePrinter
        namespace["py_param_printer"] = self._py_param_printer
        namespace["numeric_solver_substeps"] = self.get_option("numeric_solver_substeps")
        namespace["timestep"] = float(self.get_option("timestep"))
        namespace["max_neurons_per_core"] = int(self.get_option("max_neurons_per_core"))

        # parameters, state variables and internals, all in order of declaration
        namespace["parameter_variables"] = self._get_declared_variables(neuron.get_parameters_blocks())
        namespace["state_variables"] = self._get_declared_variables(neuron.get_state_blocks())
        namespace["internal_variables"] = self._get_declared_variables(neuron.get_internals_blocks())
        namespace["declaring_expression"] = lambda variable: self._resolve_symbol(variable).get_declaring_expression()
        namespace["numpy_dtype"] = lambda variable: self._get_numpy_dtype(self._resolve_symbol(variable))
        namespace["c_type"] = lambda variable: self._type_symbol_printer.print(self._resolve_symbol(variable).get_type_symbol())

        # membrane potential
        membrane_potential_variable = self.get_option("membrane_potential_variable")
        if not membrane_potential_variable in [var.get_complete_name() for var in namespace["state_variables"]]:
            raise Exception("Membrane potential variable \"" + membrane_potential_variable + "\" is not a state variable of model \"" + neuron.get_name() + "\"; please set the SpiNNaker2 code generator option \"membrane_potential_variable\"")

        membrane_potential_symbol = self._resolve_symbol([var for var in namespace["state_variables"] if var.get_complete_name() == membrane_potential_variable][0])
        if not isinstance(membrane_potential_symbol.get_type_symbol(), (RealTypeSymbol, UnitTypeSymbol)):
            raise Exception("Membrane potential variable \"" + membrane_potential_variable + "\" should be of real or physical unit type")

        namespace["membrane_potential_variable"] = membrane_potential_variable

        # recordable state variables: each gets its own recording region in py-spinnaker2
        namespace["recordable_state_variable_names"] = []
        for var in namespace["state_variables"]:
            var_name = CppVariablePrinter._print_cpp_name(var.get_complete_name())    # e.g. "V_m'" becomes "V_m__d"
            if var_name in SpiNNaker2CodeGenerator.RESERVED_REGION_NAMES or var_name.endswith("_last"):
                Logger.log_message(neuron, None, "State variable \"" + var_name + "\" of model \"" + neuron.get_name() + "\" cannot be recorded on SpiNNaker2, as its name clashes with a predefined recordable.", neuron.get_source_position(), LoggingLevel.WARNING)
                continue

            namespace["recordable_state_variable_names"].append(var_name)

        # input ports
        namespace["spike_input_port"] = neuron.get_spike_input_ports()[0] if neuron.get_spike_input_ports() else None
        namespace["continuous_input_ports"] = neuron.get_continuous_input_ports()

        # numeric solver: one right-hand side function per unique call to ``integrate_odes()``
        namespace["integrate_odes_calls"] = []
        if namespace["uses_numeric_solver"]:
            namespace["integrate_odes_calls"] = ASTUtils.get_all_integrate_odes_calls_unique(neuron)

        # synaptic word layout (32-bit words): [weight | delay | synapse type | target neuron index]
        synapse_type_bits = 1
        synapse_target_bits = max(1, math.ceil(math.log2(namespace["max_neurons_per_core"])))
        synapse_delay_bits = int(self.get_option("synapse_delay_bits"))
        synapse_weight_bits = 32 - synapse_type_bits - synapse_target_bits - synapse_delay_bits
        if synapse_weight_bits < 1:
            raise CodeGeneratorOptionsException("No bits left for the weight in the synaptic word; please decrease \"max_neurons_per_core\" or \"synapse_delay_bits\"")

        namespace["synapse_type_bits"] = synapse_type_bits
        namespace["synapse_target_bits"] = synapse_target_bits
        namespace["synapse_delay_bits"] = synapse_delay_bits
        namespace["synapse_weight_bits"] = synapse_weight_bits

        # memory layout of the processing element
        error_log_address, data_specs_address = self._get_memory_addresses(n_words_per_neuron=len(namespace["state_variables"]) + len(namespace["internal_variables"]),
                                                                           max_neurons_per_core=namespace["max_neurons_per_core"])
        namespace["error_log_address"] = error_log_address
        namespace["data_specs_address"] = data_specs_address

        return namespace

    def _get_memory_addresses(self, n_words_per_neuron: int, max_neurons_per_core: int):
        error_log_address = self.get_option("error_log_address")
        data_specs_address = self.get_option("data_specs_address")

        if error_log_address is None:
            # start from the address used by the hand-written Izhikevich application and make room for the larger per-neuron state and the generated code
            extra_bytes = 4 * max(0, n_words_per_neuron - SpiNNaker2CodeGenerator._BASE_N_WORDS_PER_NEURON) * max_neurons_per_core
            error_log_address = SpiNNaker2CodeGenerator._BASE_ERROR_LOG_ADDRESS + extra_bytes + SpiNNaker2CodeGenerator._CODE_SIZE_MARGIN
            error_log_address = int(math.ceil(error_log_address / 0x100) * 0x100)    # align to 256 bytes

        if data_specs_address is None:
            data_specs_address = error_log_address + SpiNNaker2CodeGenerator._ERROR_LOG_SIZE

        if not data_specs_address > error_log_address:
            raise CodeGeneratorOptionsException("SpiNNaker2 code generator option \"data_specs_address\" should be larger than \"error_log_address\"")

        return int(error_log_address), int(data_specs_address)

    @classmethod
    def _get_declared_variables(cls, blocks) -> List:
        r"""Return all variables declared in the given blocks, in order of declaration."""
        variables = []
        for block in blocks:
            for decl in block.get_declarations():
                variables.extend(decl.get_variables())

        return variables

    @classmethod
    def _resolve_symbol(cls, variable):
        symbol = variable.get_scope().resolve_to_symbol(variable.get_complete_name(), SymbolKind.VARIABLE)
        assert symbol is not None, "Could not resolve symbol for variable \"" + str(variable) + "\""
        return symbol

    @classmethod
    def _get_numpy_dtype(cls, symbol) -> str:
        r"""Return the numpy dtype that corresponds to the C type that the SpiNNaker2 type symbol printer prints for this symbol."""
        type_symbol = symbol.get_type_symbol()
        if isinstance(type_symbol, (RealTypeSymbol, UnitTypeSymbol)):
            return "np.float32"

        if isinstance(type_symbol, IntegerTypeSymbol):
            return "np.int32"

        if isinstance(type_symbol, BooleanTypeSymbol):
            return "np.uint32"

        raise Exception("Variable \"" + symbol.get_symbol_name() + "\" has a type that is not supported by the SpiNNaker2 target: " + str(type_symbol))
