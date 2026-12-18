# -*- coding: utf-8 -*-
#
# test_precise_spike_timing.py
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

import numpy as np
import pytest
import scipy.linalg
import scipy.optimize

import nest

from pynestml.exceptions.code_generation_exception import CodeGenerationException
from pynestml.frontend.pynestml_frontend import generate_nest_target
from pynestml.utils.logger import Logger, LoggingLevel
from pynestml.utils.messages import MessageCode

MODELS_PATH = os.path.realpath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir, "models", "neurons"))
MODULE_NAME = "nestml_precise_spike_timing_module"

# tolerances for comparing precise spike times (ms) and membrane potentials (mV); the time of a threshold crossing is located to within 1E-14 ms
SPIKE_TIME_ATOL = 1E-9
V_M_ATOL = 1E-8


@pytest.fixture(scope="module")
def module_name(tmp_path_factory):
    r"""
    Generate a module containing ``iaf_psc_exp_neuron`` and ``amat_neuron`` with precise spike timing, and a copy of ``iaf_psc_exp_neuron`` (named ``iaf_psc_exp_grid_neuron``) with spikes on the grid.
    """
    tmp_path = tmp_path_factory.mktemp("precise_spike_timing")
    with open(os.path.join(MODELS_PATH, "iaf_psc_exp_neuron.nestml")) as f:
        grid_model = f.read().replace("model iaf_psc_exp_neuron:", "model iaf_psc_exp_grid_neuron:")

    grid_model_path = os.path.join(tmp_path, "iaf_psc_exp_grid_neuron.nestml")
    with open(grid_model_path, "w") as f:
        f.write(grid_model)

    generate_nest_target(input_path=[os.path.join(MODELS_PATH, "iaf_psc_exp_neuron.nestml"),
                                     os.path.join(MODELS_PATH, "amat_neuron.nestml"),
                                     grid_model_path],
                         target_path=os.path.join(tmp_path, "target"),
                         logging_level="WARNING",
                         module_name=MODULE_NAME,
                         codegen_opts={"precise_spike_timing": ["iaf_psc_exp_neuron", "amat_neuron"]})

    return MODULE_NAME


def reset_kernel(module_name: str, resolution: float):
    nest.ResetKernel()
    nest.resolution = resolution
    nest.Install(module_name)


def random_spike_train(rng, rate, t_start, t_stop, resolution=None, n_duplicates=0, n_on_grid=0):
    r"""
    Random (Poisson) spike times, rounded to a precision of 1E-6 ms, optionally with some spike times duplicated (simultaneous spikes) and some spike times on the grid of simulation timesteps.
    """
    times = rng.uniform(t_start, t_stop, rng.poisson(rate * (t_stop - t_start) / 1000.))
    if n_duplicates:
        times = np.concatenate([times, rng.choice(times, n_duplicates)])

    if n_on_grid:
        times = np.concatenate([times, resolution * rng.integers(int(np.ceil(t_start / resolution)), int(t_stop / resolution), n_on_grid)])

    return np.sort(np.round(times, 6))


IAF_PSC_EXP_PARAMS = {"C_m": 250., "tau_m": 10., "tau_syn_exc": 2., "tau_syn_inh": 5., "refr_T": 2., "E_L": -70., "V_reset": -70., "V_th": -55., "I_e": 200.}

# the same parameters for the NEST Simulator model ``iaf_psc_exp_ps``
IAF_PSC_EXP_PS_PARAMS = {"C_m": 250., "tau_m": 10., "tau_syn_ex": 2., "tau_syn_in": 5., "t_ref": 2., "E_L": -70., "V_reset": -70., "V_th": -55., "I_e": 200.}


class TestPreciseIafPscExp:
    r"""
    Tests for ``iaf_psc_exp_neuron`` with precise spike timing, mostly by comparison with the NEST Simulator model ``iaf_psc_exp_ps``.
    """

    def simulate(self, module_name, resolution, spike_times, spike_weights, T, current_times=None, current_amplitudes=None):
        reset_kernel(module_name, resolution)

        neuron_nestml = nest.Create("iaf_psc_exp_neuron", params=IAF_PSC_EXP_PARAMS)
        neuron_nest = nest.Create("iaf_psc_exp_ps", params=IAF_PSC_EXP_PS_PARAMS)
        neurons = neuron_nestml + neuron_nest

        sg = nest.Create("spike_generator", params={"spike_times": spike_times, "spike_weights": spike_weights, "precise_times": True})
        nest.Connect(sg, neurons)

        if current_times is not None:
            scg = nest.Create("step_current_generator", params={"amplitude_times": current_times, "amplitude_values": current_amplitudes})
            nest.Connect(scg, neurons)

        srs = nest.Create("spike_recorder", 2)
        nest.Connect(neurons, srs, "one_to_one")
        mms = nest.Create("multimeter", 2, params={"record_from": ["V_m"], "interval": resolution})
        nest.Connect(mms, neurons, "one_to_one")

        nest.Simulate(T)

        return [sr.events["times"] for sr in srs], [mm.events["V_m"] for mm in mms]

    @pytest.mark.parametrize("resolution", [1., 0.1, 0.01])
    def test_compare_to_nest_iaf_psc_exp_ps(self, module_name, resolution):
        r"""Random excitatory and inhibitory input at precise times (including simultaneous spikes and spikes on the grid), and a constant current"""
        rng = np.random.default_rng(123)
        T = 500.
        spike_times = random_spike_train(rng, 4000., 1., T, resolution=resolution, n_duplicates=50, n_on_grid=50)
        spike_weights = np.where(rng.uniform(size=len(spike_times)) < .8, 1., -1.) * rng.uniform(50., 150., len(spike_times))

        (spikes_nestml, spikes_nest), (V_m_nestml, V_m_nest) = self.simulate(module_name, resolution, spike_times, spike_weights, T)

        assert len(spikes_nest) > 10
        np.testing.assert_allclose(spikes_nestml, spikes_nest, rtol=0., atol=SPIKE_TIME_ATOL)
        np.testing.assert_allclose(V_m_nestml, V_m_nest, rtol=0., atol=V_M_ATOL)

        # spikes are not on the grid
        assert np.any(np.abs(spikes_nestml / resolution - np.round(spikes_nestml / resolution)) > 1E-6)

    def test_compare_to_nest_iaf_psc_exp_ps_with_current_input(self, module_name):
        r"""Input via the continuous-time input port (piecewise constant on the grid)"""
        rng = np.random.default_rng(456)
        resolution = .1
        T = 300.
        spike_times = random_spike_train(rng, 1000., 1., T)
        spike_weights = rng.uniform(50., 150., len(spike_times))
        current_times = np.arange(10., T, 10.)
        current_amplitudes = rng.uniform(-200., 300., len(current_times))

        (spikes_nestml, spikes_nest), (V_m_nestml, V_m_nest) = self.simulate(module_name, resolution, spike_times, spike_weights, T, current_times, current_amplitudes)

        assert len(spikes_nest) > 10
        np.testing.assert_allclose(spikes_nestml, spikes_nest, rtol=0., atol=SPIKE_TIME_ATOL)
        np.testing.assert_allclose(V_m_nestml, V_m_nest, rtol=0., atol=V_M_ATOL)

    @pytest.mark.parametrize("resolution", [0.1, 0.025])
    @pytest.mark.parametrize("refr_T", [2., 2.0123])
    def test_constant_current_analytic(self, module_name, resolution, refr_T):
        r"""
        With a constant suprathreshold current, the neuron fires periodically, with an interspike interval of ``refr_T`` plus the time needed for the membrane potential to rise from ``V_reset`` to ``V_th``. This tests the precise handling of the end of the refractory period (the expiry of the timer variable ``refr_t``), also if ``refr_T`` is not a multiple of the resolution.
        """
        reset_kernel(module_name, resolution)

        params = dict(IAF_PSC_EXP_PARAMS, I_e=500., refr_T=refr_T)
        neuron = nest.Create("iaf_psc_exp_neuron", params=params)
        sr = nest.Create("spike_recorder")
        nest.Connect(neuron, sr)
        nest.Simulate(200.)

        V_inf = params["E_L"] + params["I_e"] * params["tau_m"] / params["C_m"]
        t_first = params["tau_m"] * np.log((params["E_L"] - V_inf) / (params["V_th"] - V_inf))
        isi = refr_T + params["tau_m"] * np.log((params["V_reset"] - V_inf) / (params["V_th"] - V_inf))
        spike_times = sr.events["times"]
        expected_spike_times = t_first + isi * np.arange(len(spike_times))

        assert len(spike_times) > 10
        np.testing.assert_allclose(spike_times, expected_spike_times, rtol=0., atol=SPIKE_TIME_ATOL)

    def test_network(self, module_name):
        r"""
        The NESTML neuron as the sender of precise spikes: a population of NESTML neurons projects to a NESTML neuron and to an ``iaf_psc_exp_ps`` neuron, which should respond identically.
        """
        reset_kernel(module_name, .1)
        rng = np.random.default_rng(789)

        senders = nest.Create("iaf_psc_exp_neuron", 20, params=dict(IAF_PSC_EXP_PARAMS, I_e=0.))
        pg = nest.Create("poisson_generator_ps", params={"rate": 3000.})
        nest.Connect(pg, senders, syn_spec={"weight": 100.})

        receivers = nest.Create("iaf_psc_exp_neuron", params=dict(IAF_PSC_EXP_PARAMS, I_e=300.)) + nest.Create("iaf_psc_exp_ps", params=dict(IAF_PSC_EXP_PS_PARAMS, I_e=300.))
        weights = rng.uniform(-200., 600., len(senders))
        delays = np.round(rng.uniform(1., 3., len(senders)), 1)
        for sender, weight, delay in zip(senders, weights, delays):
            nest.Connect(sender, receivers, syn_spec={"weight": weight, "delay": delay})

        sr_senders = nest.Create("spike_recorder")
        nest.Connect(senders, sr_senders)
        srs = nest.Create("spike_recorder", 2)
        nest.Connect(receivers, srs, "one_to_one")

        nest.Simulate(300.)

        assert nest.GetKernelStatus("off_grid_spiking")
        assert sr_senders.n_events > 100
        spikes_nestml, spikes_nest = [sr.events["times"] for sr in srs]
        assert len(spikes_nest) > 10
        np.testing.assert_allclose(spikes_nestml, spikes_nest, rtol=0., atol=SPIKE_TIME_ATOL)

    def test_grid_and_precise_models_in_same_module(self, module_name):
        r"""
        The grid-based copy of the model, generated into the same module, still emits spikes on the grid. For the first spike in response to the same (on-grid) input, the grid-based model spikes at the end of the step in which the precise model spikes.
        """
        reset_kernel(module_name, .1)

        neurons = nest.Create("iaf_psc_exp_neuron", params=dict(IAF_PSC_EXP_PARAMS, I_e=0.)) + nest.Create("iaf_psc_exp_grid_neuron", params=dict(IAF_PSC_EXP_PARAMS, I_e=0.))
        sg = nest.Create("spike_generator", params={"spike_times": [10., 10.5, 11., 11.5, 12.], "spike_weights": [1000.] * 5})
        nest.Connect(sg, neurons)
        srs = nest.Create("spike_recorder", 2)
        nest.Connect(neurons, srs, "one_to_one")

        nest.Simulate(50.)

        spikes_precise, spikes_grid = [sr.events["times"] for sr in srs]
        assert len(spikes_precise) >= 1 and len(spikes_grid) >= 1
        assert spikes_grid[0] - nest.resolution < spikes_precise[0] < spikes_grid[0]
        np.testing.assert_allclose(spikes_grid / nest.resolution, np.round(spikes_grid / nest.resolution))


AMAT_PARAMS = {"I_e": 150., "beta": -0.5, "alpha_1": 10., "alpha_2": 1., "omega": -65.}


def simulate_amat_reference(params, inputs, T, resolution, delay):
    r"""
    Reference simulation of ``amat_neuron`` (see ``models/neurons/amat_neuron.nestml``) with precise spike timing, independent of NESTML: the (linear) ODEs are integrated exactly with the matrix exponential, and threshold crossings are located with Brent's method.

    The integration stops at the same times as that of the generated code: at incoming spikes, at the end of the refractory period, and at the end of each timestep; the threshold condition is checked at each of these times. A threshold crossing during an interval is detected if the condition was false at the start of the interval, and true at the end.

    :param inputs: list of (time, port, weight) of spikes sent to the neuron; port 0 is excitatory, port 1 inhibitory
    :param delay: transmission delay of the input spikes (ms)
    :return: spike times, and the membrane potential and threshold at the end of each timestep
    """
    p = dict(tau_m=10., C_m=200., refr_T=2., E_L=-70., tau_syn_exc=1., tau_syn_inh=3., tau_1=10., tau_2=200., alpha_1=10., alpha_2=0., omega=-65., tau_v=5., beta=1., I_e=0.)
    p.update(params)

    # state vector: synaptic currents (excitatory, inhibitory), V_m, V_th_v_aux, V_th_v, V_th_alpha_1, V_th_alpha_2, and a constant 1 (for the inhomogeneous terms)
    X_E, X_I, V, AUX, V_TH_V, A1, A2, ONE = range(8)
    A = np.zeros((8, 8))
    A[X_E, X_E] = -1. / p["tau_syn_exc"]
    A[X_I, X_I] = -1. / p["tau_syn_inh"]
    dV = np.zeros(8)
    dV[X_E] = 1. / p["C_m"]
    dV[X_I] = -1. / p["C_m"]
    dV[V] = -1. / p["tau_m"]
    dV[ONE] = p["E_L"] / p["tau_m"] + p["I_e"] / p["C_m"]
    A[V] = dV
    A[AUX] = p["beta"] * dV
    A[AUX, AUX] -= 1. / p["tau_v"]
    A[V_TH_V, V_TH_V] = -1. / p["tau_v"]
    A[V_TH_V, AUX] = 1.
    A[A1, A1] = -1. / p["tau_1"]
    A[A2, A2] = -1. / p["tau_2"]

    def propagate(y, dt):
        return scipy.linalg.expm(A * dt) @ y

    def threshold_distance(y):
        return y[V] - (p["omega"] + y[A1] + y[A2] + y[V_TH_V])

    y = np.zeros(8)
    y[V] = p["E_L"]
    y[ONE] = 1.
    t = 0.
    t_refr_end = -np.inf
    spike_times = []
    V_m = []
    V_th = []

    def condition(y, t):
        return t >= t_refr_end and threshold_distance(y) >= 0.

    def handle_condition():
        nonlocal t_refr_end
        if condition(y, t):
            spike_times.append(t)
            y[A1] += p["alpha_1"]
            y[A2] += p["alpha_2"]
            t_refr_end = t + p["refr_T"]

    inputs = sorted([(t + delay, port, weight) for t, port, weight in inputs], key=lambda x: x[0])
    input_idx = 0
    n_steps = int(round(T / resolution))
    for step in range(n_steps):
        t_step_end = (step + 1) * resolution
        while True:
            t_next = t_step_end
            if input_idx < len(inputs) and inputs[input_idx][0] < t_next:
                t_next = inputs[input_idx][0]

            if t < t_refr_end <= t_next:
                t_next = t_refr_end

            if t_next > t:
                was_true = condition(y, t)
                y_end = propagate(y, t_next - t)
                if not was_true and t >= t_refr_end and threshold_distance(y_end) >= 0.:
                    # threshold crossing during the interval (if the neuron is refractory at the start of the interval, it stays refractory until the end of the interval, which is then handled below)
                    y_start = y.copy()
                    s = scipy.optimize.brentq(lambda s: threshold_distance(propagate(y_start, s)), 0., t_next - t, xtol=1E-15, rtol=1E-15)
                    y = propagate(y_start, s)
                    t += s
                    spike_times.append(t)
                    y[A1] += p["alpha_1"]
                    y[A2] += p["alpha_2"]
                    t_refr_end = t + p["refr_T"]
                    continue

                y = y_end
                t = t_next

            if input_idx < len(inputs) and inputs[input_idx][0] <= t:
                _, port, weight = inputs[input_idx]
                y[X_E if port == 0 else X_I] += weight
                input_idx += 1
                handle_condition()
                continue

            handle_condition()
            if t >= t_step_end:
                break

        V_m.append(y[V])
        V_th.append(p["omega"] + y[A1] + y[A2] + y[V_TH_V])

    return np.array(spike_times), np.array(V_m), np.array(V_th)


class TestPreciseAmat:
    r"""
    Tests for ``amat_neuron`` with precise spike timing. NEST Simulator does not contain a precise version of this model, so the model is compared to an independent reference implementation, and checked for independence of the simulation resolution.
    """

    def delay(self, resolution):
        r"""transmission delay of the input spikes (ms), as a multiple of the resolution"""
        return 33 * resolution

    def simulate(self, module_name, resolution, inputs, T, params=AMAT_PARAMS):
        reset_kernel(module_name, resolution)

        neuron = nest.Create("amat_neuron", params=params)
        receptor_types = neuron.get("receptor_types")
        for port, receptor_name in enumerate(["EXC_SPIKES", "INH_SPIKES"]):
            times = np.array([t for t, _port, _ in inputs if _port == port])
            weights = np.array([w for _, _port, w in inputs if _port == port])
            sg = nest.Create("spike_generator", params={"spike_times": times, "spike_weights": weights, "precise_times": True})
            nest.Connect(sg, neuron, syn_spec={"receptor_type": receptor_types[receptor_name], "delay": self.delay(resolution)})

        sr = nest.Create("spike_recorder")
        nest.Connect(neuron, sr)
        mm = nest.Create("multimeter", params={"record_from": ["V_m", "V_th"], "interval": resolution})
        nest.Connect(mm, neuron)

        nest.Simulate(T)

        return sr.events["times"], mm.events["times"], mm.events["V_m"], mm.events["V_th"]

    def random_inputs(self, seed, T):
        rng = np.random.default_rng(seed)
        inputs = [(t, 0, 60.) for t in random_spike_train(rng, 3000., .5, T)] \
            + [(t, 1, 80.) for t in random_spike_train(rng, 1000., .5, T)]
        return inputs

    @pytest.mark.parametrize("resolution", [0.1, 0.03])
    def test_compare_to_reference(self, module_name, resolution):
        T = 300.
        inputs = self.random_inputs(1, T)

        spikes_nestml, times_nestml, V_m_nestml, V_th_nestml = self.simulate(module_name, resolution, inputs, T)
        spikes_ref, V_m_ref, V_th_ref = simulate_amat_reference(AMAT_PARAMS, inputs, T, resolution, self.delay(resolution))

        assert len(spikes_ref) > 5
        np.testing.assert_allclose(spikes_nestml, spikes_ref, rtol=0., atol=SPIKE_TIME_ATOL)

        # the reference values are at the end of each timestep
        assert len(times_nestml) > .9 * len(V_m_ref)
        idx = np.round(times_nestml / resolution).astype(int) - 1
        np.testing.assert_allclose(V_m_nestml, V_m_ref[idx], rtol=0., atol=V_M_ATOL)
        np.testing.assert_allclose(V_th_nestml, V_th_ref[idx], rtol=0., atol=V_M_ATOL)

    def test_spike_at_end_of_refractory_period(self, module_name):
        r"""
        The AMAT neuron does not reset its membrane potential. With a strong constant current and without threshold adaptation, the membrane potential is above threshold when the refractory period ends, so the neuron fires again exactly at that time.
        """
        reset_kernel(module_name, .1)

        refr_T = 2.0123
        neuron = nest.Create("amat_neuron", params={"I_e": 2000., "alpha_1": 0., "alpha_2": 0., "beta": 0., "refr_T": refr_T})
        sr = nest.Create("spike_recorder")
        nest.Connect(neuron, sr)
        nest.Simulate(50.)

        spike_times = sr.events["times"]
        assert len(spike_times) > 5
        np.testing.assert_allclose(np.diff(spike_times), refr_T, rtol=0., atol=SPIKE_TIME_ATOL)


@pytest.mark.parametrize("model", ["iaf_psc_exp_neuron", "amat_neuron"])
def test_independence_of_resolution(module_name, model):
    r"""With precise spike timing, the spike times do not depend on the simulation resolution, as long as the input is the same."""
    T = 300.
    rng = np.random.default_rng(42)
    exc_times = random_spike_train(rng, 3000., .5, T)
    inh_times = random_spike_train(rng, 1000., .5, T)

    spike_times = []
    for resolution in [.1, .05, .02]:
        reset_kernel(module_name, resolution)
        if model == "iaf_psc_exp_neuron":
            neuron = nest.Create(model, params=dict(IAF_PSC_EXP_PARAMS, I_e=0.))
            sgs = nest.Create("spike_generator", 2, params=[{"spike_times": exc_times, "spike_weights": np.full(len(exc_times), 150.), "precise_times": True},
                                                            {"spike_times": inh_times, "spike_weights": np.full(len(inh_times), -50.), "precise_times": True}])
            nest.Connect(sgs, neuron)
        else:
            neuron = nest.Create(model, params=AMAT_PARAMS)
            sgs = nest.Create("spike_generator", 2, params=[{"spike_times": exc_times, "spike_weights": np.full(len(exc_times), 60.), "precise_times": True},
                                                            {"spike_times": inh_times, "spike_weights": np.full(len(inh_times), 80.), "precise_times": True}])
            receptor_types = neuron.get("receptor_types")
            nest.Connect(sgs[0], neuron, syn_spec={"receptor_type": receptor_types["EXC_SPIKES"]})
            nest.Connect(sgs[1], neuron, syn_spec={"receptor_type": receptor_types["INH_SPIKES"]})

        sr = nest.Create("spike_recorder")
        nest.Connect(neuron, sr)
        nest.Simulate(T)
        spike_times.append(sr.events["times"])

    assert len(spike_times[0]) > 5
    for _spike_times in spike_times[1:]:
        np.testing.assert_allclose(_spike_times, spike_times[0], rtol=0., atol=SPIKE_TIME_ATOL)


class TestPreciseSpikeTimingUnsupported:
    r"""Models with features that are not supported with precise spike timing are rejected during code generation."""

    @pytest.mark.parametrize("model_file, expected", [("hh_psc_alpha_neuron.nestml", "numeric solver"),
                                                      ("iaf_psc_delta_fixed_timestep_neuron.nestml", "steps()"),
                                                      ("iaf_psc_delta_neuron.nestml", "appear directly in ODEs")])
    def test_unsupported_model(self, tmp_path, model_file, expected):
        model_name = model_file.removesuffix(".nestml")
        with pytest.raises(CodeGenerationException, match=r"precise spike timing"):
            generate_nest_target(input_path=os.path.join(MODELS_PATH, model_file),
                                 target_path=os.path.join(tmp_path, "target"),
                                 logging_level="WARNING",
                                 module_name="nestml_precise_unsupported_module",
                                 codegen_opts={"precise_spike_timing": True})

        messages = Logger.get_messages(model_name, LoggingLevel.ERROR, message_code=MessageCode.PRECISE_SPIKE_TIMING_UNSUPPORTED)
        assert any(expected in message[5] for message in messages), messages
