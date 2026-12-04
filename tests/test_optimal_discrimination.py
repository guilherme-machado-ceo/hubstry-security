"""Analytic certificates and geometry for equiprobable reference addresses."""

import math

import numpy as np
import pytest

from quantum import capacity, lattice64, optimal_discrimination as optimal

TOLERANCE = 1e-12
IDENTITY = np.eye(2)


def _densities(states):
    return states[:, :, None] * states.conj()[:, None, :]


def _bloch(theta):
    return np.stack((np.sin(theta) * np.cos(theta), np.sin(theta)**2, np.cos(theta)), axis=-1)


def _assert_primal(elements):
    assert np.max(np.linalg.norm(elements - elements.conj().swapaxes(-1, -2), axis=(-2, -1))) <= TOLERANCE
    assert np.linalg.eigvalsh(elements).min() >= -TOLERANCE
    assert np.linalg.norm(elements.sum(axis=0) - IDENTITY, ord=2) <= TOLERANCE


@pytest.mark.parametrize("n", range(1, 258))
def test_primal_and_dual_certificates(n):
    states = capacity.reference_states(n)
    elements, dual = optimal.primal_povm(n), optimal.dual_operator(n)
    assert elements.shape == (n, 2, 2)
    assert dual.shape == (2, 2)
    _assert_primal(elements)
    # Scale the dual by n to compare slacks to density matrices of norm one.
    assert np.linalg.norm(n * (dual - dual.conj().T), ord=2) <= TOLERANCE
    assert np.linalg.eigvalsh(n * dual - _densities(states)).min() >= -TOLERANCE
    success = np.einsum("ki,kij,kj->k", states.conj(), elements, states).real
    np.testing.assert_allclose(success, optimal.individual_success_probabilities(n), atol=TOLERANCE)
    assert n * abs(np.trace(dual) - success.mean()) <= TOLERANCE
    assert n * abs(np.trace(dual) - optimal.p_opt(n)) <= TOLERANCE


def _assert_odd_value(n):
    offset = 2 * math.sin(math.pi / (2 * n))**2
    radius = 1 / math.sqrt(1 + offset**2)
    assert optimal.p_opt(n) == pytest.approx((1 + radius) / n, rel=TOLERANCE, abs=0)
    assert optimal.p_opt(n) < 2 / n


@pytest.mark.parametrize("n", [3, 5, 7, 31, 63, 127, 159, 257])
def test_odd_support_complementarity_and_slack(n):
    _assert_odd_value(n)
    elements, dual = optimal.primal_povm(n), optimal.dual_operator(n)
    support = [0, n // 2, n // 2 + 1]
    weights = np.trace(elements, axis1=-2, axis2=-1).real
    assert np.flatnonzero(weights).tolist() == support
    assert np.all(weights[support] > 0)
    outside = weights == 0
    assert np.count_nonzero(elements[outside]) == 0
    slack = n * dual - _densities(capacity.reference_states(n))
    assert np.linalg.norm(slack @ elements) <= TOLERANCE
    least = np.linalg.eigvalsh(slack)[:, 0]
    assert np.all(least[outside] > 0)
    points = _bloch(2 * np.pi * np.arange(n) / n)
    distance = np.linalg.norm(points - optimal.center(n), axis=1)
    z = points[:, 2]
    geometric = optimal.center(n)[1] * (1 - z) * (z + math.cos(math.pi / n))
    np.testing.assert_allclose(least, geometric / (optimal.r_n(n) + distance),
                               atol=32 * np.finfo(float).eps, rtol=TOLERANCE)


@pytest.mark.parametrize("n", [1, 2, 4, 8])
def test_singleton_and_even_certificates(n):
    expected = np.zeros((n, 2, 2))
    expected[0, 0, 0] = expected[n // 2, 1, 1] = 1
    np.testing.assert_array_equal(optimal.primal_povm(n), expected)
    np.testing.assert_allclose(optimal.dual_operator(n), np.diag([1, 0]) if n == 1 else IDENTITY / n)
    assert optimal.p_opt(n) == (1.0 if n == 1 else 2 / n)


def test_exact_three_address_certificate():
    np.testing.assert_allclose(optimal.center(3), [0, 2/5, 1/5])
    assert optimal.r_n(3) == pytest.approx(2/math.sqrt(5))
    elements = optimal.primal_povm(3)
    weights = np.trace(elements, axis1=-2, axis2=-1).real
    np.testing.assert_allclose(weights, [14/15, 8/15, 8/15], rtol=0, atol=TOLERANCE)
    np.testing.assert_allclose(optimal.dual_operator(3), [
        [(1 + 2/math.sqrt(5) + 1/5)/6, -1j/15],
        [1j/15, (1 + 2/math.sqrt(5) - 1/5)/6],
    ], atol=TOLERANCE)


def _assert_srm(n):
    expected = capacity.srm_success_probability(capacity.reference_states(n))
    assert optimal.srm_closed_form(n) == pytest.approx(expected, rel=TOLERANCE)
    if n >= 3:
        assert optimal.p_opt(n) - expected > TOLERANCE / n


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 7, 8, 31, 159, 257])
def test_srm_agrees_with_independent_existing_implementation(n):
    _assert_srm(n)


@pytest.mark.parametrize("n", [4, 8, 16, 64])
def test_reference_collision_and_equatorial_distinctness(n):
    states = capacity.reference_states(n)
    assert abs(np.vdot(states[n // 4], states[3 * n // 4]))**2 == pytest.approx(1)
    equatorial = capacity.equatorial_states(n)
    overlaps = np.abs(equatorial @ equatorial.conj().T)**2
    assert overlaps[~np.eye(n, dtype=bool)].max() < 1


def test_lattice_computational_basis_is_orthonormal():
    states = np.array([lattice64.encode_profile(i) for i in range(64)])
    np.testing.assert_array_equal(states @ states.conj().T, np.eye(64))


def test_independent_global_phases_leave_discrimination_invariant():
    states = capacity.reference_states(7)
    changed = states * np.exp(1j * np.arange(7) * 0.73)[:, None]
    np.testing.assert_allclose(_densities(changed), _densities(states), atol=TOLERANCE)
    povm = optimal.primal_povm(7)
    measured = np.einsum("ki,kij,kj->k", changed.conj(), povm, changed).real
    np.testing.assert_allclose(measured, optimal.individual_success_probabilities(7), atol=TOLERANCE)
    assert capacity.srm_success_probability(changed) == pytest.approx(optimal.srm_closed_form(7))


@pytest.mark.parametrize("n", [3, 4, 5, 7, 8, 64])
def test_individual_success_and_srm_minimax_lower_bound(n):
    scores = optimal.individual_success_probabilities(n)
    assert np.all((0 <= scores) & (scores <= 1 + TOLERANCE))
    if n >= 4:
        assert scores.min() == 0
    states = capacity.reference_states(n)
    # For n >= 3 the mean state has Pauli-Y eigenvalues 3/4 and 1/4.
    pauli_y = np.array([[0, -1j], [1j, 0]])
    inverse_root = ((1 + 1/math.sqrt(3))*IDENTITY + (1/math.sqrt(3) - 1)*pauli_y) / math.sqrt(n)
    vectors = states @ inverse_root.T
    np.testing.assert_allclose(np.einsum("ki,kj->ij", vectors, vectors.conj()), IDENTITY, atol=TOLERANCE)
    srm_individual = np.abs(np.sum(states.conj() * vectors, axis=1))**2
    assert srm_individual.min() >= 4/(3*n) - TOLERANCE


@pytest.mark.parametrize("n", [3, 7, 31, 159, 257])
def test_viviani_identity_and_discrete_enclosure(n):
    theta = np.linspace(-3 * np.pi, 3 * np.pi, 301)
    curve = _bloch(theta)
    x, y, z = curve.T
    np.testing.assert_allclose(x**2 + (y - 0.5)**2, 0.25, atol=TOLERANCE)
    np.testing.assert_allclose(np.linalg.norm(curve, axis=-1), 1, atol=TOLERANCE)
    origin = optimal.center(n)
    radius = optimal.r_n(n)
    algebra = 2 * origin[1] * (1 - z) * (z + math.cos(math.pi / n))
    np.testing.assert_allclose(radius**2 - np.sum((curve - origin)**2, axis=-1),
                               algebra, atol=TOLERANCE)
    grid = _bloch(2 * np.pi * np.arange(n) / n)
    assert np.linalg.norm(grid - origin, axis=-1).max() <= radius + TOLERANCE
    off_grid = _bloch(np.pi - np.pi / (2*n))
    assert np.linalg.norm(off_grid - origin) > radius


@pytest.mark.parametrize("bad", [False, True, 3.0, 1.5, "3", 0, -1])
def test_domain_matches_capacity_module(bad):
    for function in (optimal.p_opt, optimal.r_n, optimal.center, optimal.primal_povm,
                     optimal.dual_operator, optimal.srm_closed_form, optimal.individual_success_probabilities):
        with pytest.raises(ValueError, match="positive integer"):
            function(bad)


def test_control_incorrect_weight_is_detected():
    elements = optimal.primal_povm(3)
    elements[0] *= 0.9
    with pytest.raises(AssertionError):
        _assert_primal(elements)


def test_control_odd_ceiling_is_detected(monkeypatch):
    monkeypatch.setattr(optimal, "p_opt", lambda n: 2 / n)
    with pytest.raises(AssertionError):
        _assert_odd_value(7)


def test_control_nonexceptional_srm_at_four_is_detected(monkeypatch):
    monkeypatch.setattr(optimal, "srm_closed_form", lambda n: (14 + 5 * math.sqrt(3)) / (12*n))
    with pytest.raises(AssertionError):
        _assert_srm(4)
