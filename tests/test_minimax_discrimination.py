"""Analytic certificates, exact n = 3, 4 checks and negative controls for Q2b.

Tests that need CVXPY or SymPy are skipped when the research dependencies
are absent; the rest need only NumPy.
"""

from fractions import Fraction as Q
import math

import numpy as np
import pytest

from quantum import minimax_discrimination as minimax

TOLERANCE = 1e-12
SIZES = (*range(1, 66), 128, 257, 512, 1024)
IDENTITY = np.eye(2)


def _primal_certifies(rhos, claimed, povm, tolerance):
    hits = np.einsum("kij,kji->k", rhos, povm).real
    checks = (np.linalg.norm(IDENTITY - povm.sum(axis=0), ord=2) <= tolerance,
              np.linalg.eigvalsh(povm).min() >= -tolerance,
              hits.min() >= claimed - tolerance)
    return all(checks)


def _dual_certifies(rhos, claimed, dual_point, tolerance):
    prior, dual = dual_point
    slack = dual - prior[:, None, None] * rhos
    checks = (abs(prior.sum() - 1.0) <= tolerance, prior.min() >= -tolerance,
              np.linalg.eigvalsh(slack).min() >= -tolerance,
              np.trace(dual).real <= claimed + tolerance)
    return all(checks)


def _certified(n, claimed, certificate, tolerance=TOLERANCE):
    """True iff certificate = (povm, prior, dual) certifies `claimed` as P_minimax(n)."""
    povm, prior, dual = certificate
    rhos = minimax.density_matrices(minimax.bloch_vectors(n))
    return bool(_primal_certifies(rhos, claimed, povm, tolerance)
                and _dual_certifies(rhos, claimed, (prior, dual), tolerance))


@pytest.mark.parametrize("n", SIZES)
def test_analytic_certificate(n):
    solution = minimax.solve_reference(n)
    residuals = minimax.certificate_residuals(minimax.bloch_vectors(n), solution)
    upper = ("completeness", "hit_spread", "gap", "normalization", "complementarity")
    assert all(residuals[name] <= TOLERANCE for name in upper)
    assert min(residuals["minimum_eigenvalue"], residuals["dual_slack"]) >= -TOLERANCE
    assert residuals["minimum_prior"] > 0
    certificate = (solution["povm"], solution["prior"], solution["dual_operator"])
    assert _certified(n, solution["value"], certificate)


def test_known_values():
    assert minimax.p_minimax(1) == 1.0
    assert minimax.p_minimax(2) == 1.0
    assert minimax.p_minimax(3) == pytest.approx(3 / 5, abs=TOLERANCE)
    assert minimax.p_minimax(4) == pytest.approx(4 / 9, abs=TOLERANCE)


def test_stationary_point_data():
    three = minimax.solve_reference(3)
    np.testing.assert_allclose(three["v"], [0, 2 / 5, -1 / 5], atol=1e-12)
    np.testing.assert_allclose(three["prior"], [1 / 5, 2 / 5, 2 / 5], atol=1e-12)
    assert three["objective_max"] == pytest.approx(10 / 3, abs=1e-12)
    four = minimax.solve_reference(4)
    np.testing.assert_allclose(four["v"], [0, 1 / 2, 0], atol=1e-12)
    np.testing.assert_allclose(four["prior"], [1 / 6, 1 / 3, 1 / 6, 1 / 3], atol=1e-12)
    assert four["objective_max"] == pytest.approx(9 / 2, abs=1e-12)


def _dot(x, y):
    return sum(a * b for a, b in zip(x, y))


def _exact_data(b, v):
    """Exact q, d_k, F, t and prior for Bloch vectors b and an interior point v."""
    q = 1 - _dot(v, v)
    d = [1 - _dot(v, bk) for bk in b]
    f = q * sum(1 / x for x in d)
    return q, d, f, 2 / f, [q / (f * x) for x in d]


def _exact_povm_parts(b, v, exact):
    """E_k = (t / (2 d^2)) [(2d - q) I + (q b - 2 d v) . sigma] as (trace, vector) pairs."""
    q, d, _, t, _ = exact
    traces = [t * (2 * x - q) / x**2 for x in d]
    vectors = [[t * (q * bk[i] - 2 * x * v[i]) / (2 * x**2) for i in range(3)] for bk, x in zip(b, d)]
    return traces, vectors


N4_B = [(Q(0), Q(0), Q(1)), (Q(0), Q(1), Q(0)), (Q(0), Q(0), Q(-1)), (Q(0), Q(1), Q(0))]
N4_V = (Q(0), Q(1, 2), Q(0))


def test_exact_rational_n4_values():
    b, v = N4_B, N4_V
    q, d, f, t, prior = _exact_data(b, v)
    assert (f, t) == (Q(9, 2), Q(4, 9))
    assert prior == [Q(1, 6), Q(1, 3), Q(1, 6), Q(1, 3)] and sum(prior) == 1


def _n4_exact_povm():
    exact = _exact_data(N4_B, N4_V)
    traces, vectors = _exact_povm_parts(N4_B, N4_V, exact)
    return exact[3], exact[4], traces, vectors


def test_exact_rational_n4_primal():
    t, _, traces, vectors = _n4_exact_povm()
    assert sum(traces) == 2
    assert [sum(part[i] for part in vectors) for i in range(3)] == [0, 0, 0]
    hits = [trace / 2 + _dot(bk, part) for bk, trace, part in zip(N4_B, traces, vectors)]
    assert hits == [t] * 4  # Tr(rho_k E_k)


def test_exact_rational_n4_dual():
    t, prior, _, _ = _n4_exact_povm()
    w = tuple(t * x for x in N4_V)
    for bk, p_k in zip(N4_B, prior):
        offset = [a - p_k * x for a, x in zip(w, bk)]
        assert (t - p_k) ** 2 - _dot(offset, offset) == 0  # tight, as complementarity requires
        assert t >= p_k


def test_exact_rational_n3_bloch_norms():
    """n = 3 dual: all squared norms are rational even though b_1 has sqrt(3)."""
    v = (Q(0), Q(2, 5), Q(-1, 5))
    d0 = 1 - v[2]
    d1 = 1 - (v[1] * Q(3, 4) + v[2] * Q(-1, 2))
    assert (d0, d1) == (Q(6, 5), Q(3, 5))
    q = 1 - _dot(v, v)
    f = q * (1 / d0 + 2 / d1)
    t = 2 / f
    assert (f, t) == (Q(10, 3), Q(3, 5))
    p0, p1 = q / (f * d0), q / (f * d1)
    assert (p0, p1) == (Q(1, 5), Q(2, 5)) and p0 + 2 * p1 == 1
    w = tuple(t * x for x in v)
    # b_0 = (0, 0, 1); b_1 = (-sqrt3/4, 3/4, -1/2): its squared x component is 3/16.
    norm0 = w[0] ** 2 + w[1] ** 2 + (w[2] - p0) ** 2
    norm1 = p1**2 * Q(3, 16) + (w[1] - p1 * Q(3, 4)) ** 2 + (w[2] + p1 * Q(1, 2)) ** 2
    assert (t - p0) ** 2 == norm0 and (t - p1) ** 2 == norm1  # both tight


def _sympy_pauli_dot(sp, vec):
    sigma = [sp.Matrix([[0, 1], [1, 0]]), sp.Matrix([[0, -sp.I], [sp.I, 0]]), sp.Matrix([[1, 0], [0, -1]])]
    return sum((vec[i] * sigma[i] for i in range(3)), sp.zeros(2))


def _sympy_bloch_vectors(sp, n):
    thetas = [2 * sp.pi * k / n for k in range(n)]
    return [sp.Matrix([sp.sin(x) * sp.cos(x), sp.sin(x) ** 2, sp.cos(x)]).applyfunc(sp.nsimplify)
            for x in thetas]


def _sympy_certificate(sp, n, v):
    """Return a dict with exact t, densities, POVM, Y and prior at the interior point v."""
    b = _sympy_bloch_vectors(sp, n)
    q = 1 - (v.T * v)[0]
    d = [sp.simplify(1 - (v.T * bk)[0]) for bk in b]
    f = sp.simplify(q * sum(1 / x for x in d))
    t = sp.simplify(2 / f)
    a_matrix = sp.eye(2) - _sympy_pauli_dot(sp, v)
    rhos = [(sp.eye(2) + _sympy_pauli_dot(sp, bk)) / 2 for bk in b]
    return {"t": t, "rhos": rhos, "prior": [sp.simplify(q / (f * x)) for x in d],
            "povm": [t * a_matrix * r * a_matrix / x**2 for r, x in zip(rhos, d)],
            "y": t * (sp.eye(2) + _sympy_pauli_dot(sp, v)) / 2}


def _assert_sympy_optimal(sp, cert):
    t, y = cert["t"], cert["y"]
    assert sp.simplify(sum(cert["povm"], sp.zeros(2)) - sp.eye(2)) == sp.zeros(2)
    assert sp.simplify(sum(cert["prior"])) == 1 and sp.simplify(y.trace() - t) == 0
    for r, e, p in zip(cert["rhos"], cert["povm"], cert["prior"]):
        slack = y - p * r
        assert sp.simplify((r * e).trace() - t) == 0
        assert sp.simplify(slack.det()) == 0 and sp.simplify(slack.trace()) >= 0
        assert sp.simplify(slack * e) == sp.zeros(2)


@pytest.mark.parametrize("n", (3, 4))
def test_exact_algebraic_with_sympy(n):
    sp = pytest.importorskip("sympy")
    v = sp.Matrix({3: [0, sp.Rational(2, 5), -sp.Rational(1, 5)], 4: [0, sp.Rational(1, 2), 0]}[n])
    cert = _sympy_certificate(sp, n, v)
    assert cert["t"] == {3: sp.Rational(3, 5), 4: sp.Rational(4, 9)}[n]
    _assert_sympy_optimal(sp, cert)


def _random_interior_point(rng, radius_limit):
    point = rng.normal(size=3)
    return point * rng.uniform(0, radius_limit) / np.linalg.norm(point)


@pytest.mark.parametrize("n", (3, 4, 5, 7, 9, 16, 31))
def test_concavity_and_unique_maximizer(n):
    rng = np.random.default_rng(20261205 + n)
    vectors = minimax.bloch_vectors(n)
    best = minimax.objective(minimax.solve_reference(n)["v"], vectors)
    for point in (_random_interior_point(rng, 0.999) for _ in range(300)):
        _, _, hessian = minimax.gradient_hessian(point, vectors)
        assert np.linalg.eigvalsh(hessian).max() < 0
        assert minimax.objective(point, vectors) <= best + 1e-12


@pytest.mark.parametrize("n", (3, 4, 5, 6, 8, 9, 16, 31))
def test_boundary_values_stay_below_the_maximum(n):
    vectors = minimax.bloch_vectors(n)
    best = minimax.objective(minimax.solve_reference(n)["v"], vectors)
    multiplicity = 2 if n % 4 == 0 else 1
    assert best > 2 * multiplicity
    rng = np.random.default_rng(n)
    directions = [_random_interior_point(rng, 1.0) for _ in range(50)]
    for direction in directions:
        unit = direction / np.linalg.norm(direction)
        assert all(minimax.objective(radius * unit, vectors) < best for radius in (1 - 1e-6, 1 - 1e-9))


@pytest.mark.parametrize("n", (3, 4, 5, 8))
def test_boundary_identity_and_value_at_origin(n):
    vectors = minimax.bloch_vectors(n)
    rng = np.random.default_rng(n)
    for v in (_random_interior_point(rng, 0.99) for _ in range(20)):
        d, q = 1 - vectors @ v, 1 - v @ v
        np.testing.assert_allclose(2 * d - q, np.sum((vectors - v) ** 2, axis=1), atol=1e-12)
    assert minimax.objective(np.zeros(3), vectors) == pytest.approx(n)


def test_singular_branch_is_not_optimal_for_n4():
    # Y = rho_1 / 2 with p = (0, 1/2, 0, 1/2) is dual feasible only because rho_1 = rho_3.
    rhos = minimax.density_matrices(minimax.bloch_vectors(4))
    np.testing.assert_allclose(rhos[1], rhos[3], atol=1e-15)
    prior = np.array([0.0, 0.5, 0.0, 0.5])
    dual = rhos[1] / 2
    assert np.linalg.eigvalsh(dual - prior[:, None, None] * rhos).min() >= -1e-15
    assert np.trace(dual).real == pytest.approx(0.5)
    assert np.trace(dual).real > minimax.p_minimax(4) + 0.05


@pytest.mark.parametrize("n", range(2, 40))
def test_equatorial_value_and_negative_control(n):
    rhos = minimax.density_matrices(minimax.equatorial_bloch_vectors(n))
    povm = (2 / n) * rhos
    assert np.linalg.norm(IDENTITY - povm.sum(axis=0), ord=2) <= TOLERANCE
    hits = np.einsum("kij,kji->k", rhos, povm).real
    np.testing.assert_allclose(hits, 2 / n, atol=TOLERANCE)
    # sum_k Tr(rho_k E_k) <= sum_k Tr E_k = 2, so no POVM reaches 2/n + eps for every k.
    assert hits.min() > minimax.equatorial_value(n) - 1e-9
    assert not hits.min() >= 2 / n + 1e-6


def test_equatorial_singleton():
    assert minimax.equatorial_value(1) == 1.0


def test_asymptotic_limit():
    limit = minimax.asymptotic_limit()
    assert limit == pytest.approx(3 * math.sqrt(6) / 4, abs=1e-15)
    assert minimax.n_times_value(1024) == pytest.approx(limit, abs=1e-9)
    assert minimax.n_times_value(257) == pytest.approx(limit, abs=1e-8)
    grid = np.linspace(0, 0.999, 200001)
    values = (1 + grid) * np.sqrt(1 - grid)
    assert grid[values.argmax()] == pytest.approx(1 / 3, abs=1e-4)
    assert values.max() == pytest.approx(minimax.averaged_continuous_objective(1 / 3), abs=1e-9)
    assert 2 / values.max() == pytest.approx(limit, abs=1e-8)


def test_analytic_orderings_with_q1_bounds():
    from quantum import optimal_discrimination as optimal

    for n in range(3, 66):
        value = minimax.p_minimax(n)
        assert 4 / (3 * n) <= value < optimal.p_opt(n) <= 2 / n + 1e-15


# --- Negative controls: each of these must be rejected ----------------------------------


@pytest.fixture(scope="module")
def n4():
    return minimax.solve_reference(4)


def test_negative_wrong_claimed_values_n4(n4):
    for claim in (1 / 2, 2 / 4, 4 / 9 + 1e-6):
        assert not _certified(4, claim, (n4["povm"], n4["prior"], n4["dual_operator"]))
    assert _certified(4, 4 / 9, (n4["povm"], n4["prior"], n4["dual_operator"]))


def test_negative_perturbed_povm(n4):
    povm = n4["povm"].copy()
    povm[0] = povm[0] + 0.01 * IDENTITY  # breaks completeness
    assert not _certified(4, 4 / 9, (povm, n4["prior"], n4["dual_operator"]))
    # A complete but perturbed POVM is feasible, yet strictly suboptimal here.
    rhos = minimax.density_matrices(minimax.bloch_vectors(4))
    shifted = 0.9 * n4["povm"] + 0.1 * IDENTITY / 4
    assert np.linalg.norm(IDENTITY - shifted.sum(axis=0), ord=2) <= TOLERANCE
    assert np.linalg.eigvalsh(shifted).min() >= 0
    assert np.einsum("kij,kji->k", rhos, shifted).real.min() < 4 / 9 - 1e-6
    assert not _certified(4, 4 / 9, (shifted, n4["prior"], n4["dual_operator"]))


def test_negative_unnormalized_prior_and_infeasible_dual(n4):
    assert not _certified(4, 4 / 9, (n4["povm"], 1.1 * n4["prior"], n4["dual_operator"]))
    assert not _certified(4, 4 / 9, (n4["povm"], n4["prior"], 0.99 * n4["dual_operator"]))
    assert not _certified(4, 4 / 9, (n4["povm"], n4["prior"], n4["dual_operator"] - 0.01 * IDENTITY))


def test_lower_value_is_not_by_itself_infeasible(n4):
    # Claiming a smaller value than optimal keeps the primal feasible, though the
    # dual then cannot certify it: infeasibility is not the right rejection here.
    rhos = minimax.density_matrices(minimax.bloch_vectors(4))
    hits = np.einsum("kij,kji->k", rhos, n4["povm"]).real
    assert hits.min() >= 0.4 - TOLERANCE
    assert not _certified(4, 0.4, (n4["povm"], n4["prior"], n4["dual_operator"]))


# --- Independent SDP cross-check (needs research dependencies) -----------------------------


@pytest.mark.parametrize("encoding,n", [("reference", 3), ("reference", 4), ("reference", 5),
                                        ("reference", 6), ("equatorial", 5)])
def test_sdp_agrees_with_analytic_value(encoding, n):
    cp = pytest.importorskip("cvxpy")
    pytest.importorskip("clarabel")
    from quantum import validate_minimax_discrimination as validate

    row = validate.sdp_row(cp, encoding, n)
    assert row["primal"]["status"] in ("optimal", "optimal_inaccurate")
    assert row["dual"]["status"] in ("optimal", "optimal_inaccurate")
    assert abs(row["primal_difference"]) <= 1e-7 and abs(row["dual_difference"]) <= 1e-7
    assert row["interval"]["resolved"]
    assert abs(row["socp"]["difference"]) <= 1e-7
    assert row["primal"]["repaired_completeness_norm"] <= 1e-9
    assert row["primal"]["repaired_minimum_eigenvalue"] >= -1e-9
