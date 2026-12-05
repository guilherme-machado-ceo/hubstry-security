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


def _certified(n, claimed, povm, prior, dual, tolerance=TOLERANCE):
    """True iff (povm, prior, dual) certify `claimed` as P_minimax(n)."""
    rhos = minimax.density_matrices(minimax.bloch_vectors(n))
    primal_ok = (np.linalg.norm(IDENTITY - povm.sum(axis=0), ord=2) <= tolerance
                 and np.linalg.eigvalsh(povm).min() >= -tolerance
                 and np.einsum("kij,kji->k", rhos, povm).real.min() >= claimed - tolerance)
    slack = dual - prior[:, None, None] * rhos
    dual_ok = (abs(prior.sum() - 1.0) <= tolerance and prior.min() >= -tolerance
               and np.linalg.eigvalsh(slack).min() >= -tolerance
               and np.trace(dual).real <= claimed + tolerance)
    return bool(primal_ok and dual_ok)


@pytest.mark.parametrize("n", SIZES)
def test_analytic_certificate(n):
    solution = minimax.solve_reference(n)
    residuals = minimax.certificate_residuals(minimax.bloch_vectors(n), solution)
    assert residuals["completeness"] <= TOLERANCE
    assert residuals["minimum_eigenvalue"] >= -TOLERANCE
    assert residuals["dual_slack"] >= -TOLERANCE
    assert residuals["hit_spread"] <= TOLERANCE
    assert residuals["gap"] <= TOLERANCE
    assert residuals["normalization"] <= TOLERANCE
    assert residuals["complementarity"] <= TOLERANCE
    assert residuals["minimum_prior"] > 0
    assert _certified(n, solution["value"], solution["povm"], solution["prior"],
                      solution["dual_operator"])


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


def test_exact_rational_n4():
    """n = 4 in exact rational arithmetic, in Bloch form."""
    b = [(Q(0), Q(0), Q(1)), (Q(0), Q(1), Q(0)), (Q(0), Q(0), Q(-1)), (Q(0), Q(1), Q(0))]
    v = (Q(0), Q(1, 2), Q(0))
    q = 1 - sum(x * x for x in v)
    d = [1 - sum(x * y for x, y in zip(v, bk)) for bk in b]
    f = q * sum(1 / x for x in d)
    assert f == Q(9, 2)
    t = 2 / f
    assert t == Q(4, 9)
    prior = [q / (f * x) for x in d]
    assert prior == [Q(1, 6), Q(1, 3), Q(1, 6), Q(1, 3)] and sum(prior) == 1
    # E_k = (t / (2 d^2)) [ (2d - q) I + (q b - 2 d v) . sigma ]
    weights = [t * (2 * x - q) / x**2 for x in d]
    vector_parts = [[t * (q * bk[i] - 2 * x * v[i]) / (2 * x**2) for i in range(3)]
                    for bk, x in zip(b, d)]
    assert sum(weights) == 2
    assert [sum(part[i] for part in vector_parts) for i in range(3)] == [0, 0, 0]
    # hit = Tr(rho_k E_k) = (weight + b_k . vector)/... with Tr E_k = weight, E = (w I + u.sigma)/2*2
    for bk, w_k, part in zip(b, weights, vector_parts):
        assert (w_k / 2) + sum(x * y for x, y in zip(bk, part)) == t
    # dual slack: Y = (c I + w . sigma)/2 with c = t, w = t v
    c, w = t, tuple(t * x for x in v)
    for bk, p_k in zip(b, prior):
        gap = (c - p_k) ** 2 - sum((w[i] - p_k * bk[i]) ** 2 for i in range(3))
        assert gap == 0 and c >= p_k  # tight, as complementarity requires


def test_exact_rational_n3_bloch_norms():
    """n = 3 dual: all squared norms are rational even though b_1 has sqrt(3)."""
    v = (Q(0), Q(2, 5), Q(-1, 5))
    squares = [(Q(0), Q(0), Q(1)), (Q(3, 16), Q(9, 16), Q(1, 4))]  # b_k components squared
    # b_0 = (0, 0, 1); b_1 = (-sqrt3/4, 3/4, -1/2) = b_2 up to the sign of x.
    d0 = 1 - v[2]
    d1 = 1 - (v[1] * Q(3, 4) + v[2] * Q(-1, 2))
    assert (d0, d1) == (Q(6, 5), Q(3, 5))
    q = 1 - sum(x * x for x in v)
    f = q * (1 / d0 + 2 / d1)
    assert f == Q(10, 3)
    t = 2 / f
    assert t == Q(3, 5)
    prior = (q / (f * d0), q / (f * d1), q / (f * d1))
    assert prior == (Q(1, 5), Q(2, 5), Q(2, 5)) and sum(prior) == 1
    c, w = t, tuple(t * x for x in v)
    # |w - p b_0|^2 and |w - p b_1|^2 using b_1 . b_1 pieces; x part: 3/16 p^2
    p0, p1 = prior[0], prior[1]
    norm0 = w[0] ** 2 + w[1] ** 2 + (w[2] - p0) ** 2
    norm1 = p1 ** 2 * squares[1][0] + (w[1] - p1 * Q(3, 4)) ** 2 + (w[2] + p1 * Q(1, 2)) ** 2
    assert (c - p0) ** 2 == norm0 and (c - p1) ** 2 == norm1  # both tight


def test_exact_algebraic_n3_n4_with_sympy():
    sp = pytest.importorskip("sympy")
    for n, value in ((3, sp.Rational(3, 5)), (4, sp.Rational(4, 9))):
        thetas = [2 * sp.pi * k / n for k in range(n)]
        b = [sp.Matrix([sp.sin(t) * sp.cos(t), sp.sin(t) ** 2, sp.cos(t)]).applyfunc(sp.nsimplify)
             for t in thetas]
        v = sp.Matrix({3: [0, sp.Rational(2, 5), -sp.Rational(1, 5)],
                       4: [0, sp.Rational(1, 2), 0]}[n])
        q = 1 - (v.T * v)[0]
        d = [sp.simplify(1 - (v.T * bk)[0]) for bk in b]
        f = sp.simplify(q * sum(1 / x for x in d))
        t_val = sp.simplify(2 / f)
        assert t_val == value
        sigma = [sp.Matrix([[0, 1], [1, 0]]), sp.Matrix([[0, -sp.I], [sp.I, 0]]),
                 sp.Matrix([[1, 0], [0, -1]])]
        dot = lambda vec: sum((vec[i] * sigma[i] for i in range(3)), sp.zeros(2))
        a_matrix = sp.eye(2) - dot(v)
        rhos = [(sp.eye(2) + dot(bk)) / 2 for bk in b]
        povm = [t_val * a_matrix * r * a_matrix / x**2 for r, x in zip(rhos, d)]
        assert sp.simplify(sum(povm, sp.zeros(2)) - sp.eye(2)) == sp.zeros(2)
        y = t_val * (sp.eye(2) + dot(v)) / 2
        prior = [sp.simplify(q / (f * x)) for x in d]
        assert sp.simplify(sum(prior)) == 1
        for r, e, p in zip(rhos, povm, prior):
            assert sp.simplify((r * e).trace() - t_val) == 0
            slack = y - p * r
            assert sp.simplify(slack.det()) == 0 and sp.simplify(slack.trace()) >= 0
            assert sp.simplify(slack * e) == sp.zeros(2)
        assert sp.simplify(y.trace() - t_val) == 0


def test_concavity_and_unique_maximizer():
    rng = np.random.default_rng(20261205)
    for n in (3, 4, 5, 7, 9, 16, 31):
        vectors = minimax.bloch_vectors(n)
        best = minimax.objective(minimax.solve_reference(n)["v"], vectors)
        for _ in range(300):
            point = rng.normal(size=3)
            point *= rng.uniform(0, 0.999) / np.linalg.norm(point)
            _, _, hessian = minimax.gradient_hessian(point, vectors)
            assert np.linalg.eigvalsh(hessian).max() < 0
            assert minimax.objective(point, vectors) <= best + 1e-12


def test_boundary_values_stay_below_the_maximum():
    for n in (3, 4, 5, 6, 8, 9, 16, 31):
        vectors = minimax.bloch_vectors(n)
        best = minimax.objective(minimax.solve_reference(n)["v"], vectors)
        multiplicity = 2 if n % 4 == 0 else 1
        assert best > 2 * multiplicity
        rng = np.random.default_rng(n)
        for _ in range(50):
            direction = rng.normal(size=3)
            direction /= np.linalg.norm(direction)
            for radius in (1 - 1e-6, 1 - 1e-9):
                value = minimax.objective(radius * direction, vectors)
                assert value < best


def test_boundary_identity_and_value_at_origin():
    for n in (3, 4, 5, 8):
        vectors = minimax.bloch_vectors(n)
        rng = np.random.default_rng(n)
        for _ in range(20):
            v = rng.normal(size=3)
            v *= rng.uniform(0, 0.99) / np.linalg.norm(v)
            d = 1 - vectors @ v
            q = 1 - v @ v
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


def test_equatorial_value_and_negative_control():
    for n in range(2, 40):
        vectors = minimax.equatorial_bloch_vectors(n)
        rhos = minimax.density_matrices(vectors)
        povm = (2 / n) * rhos
        assert np.linalg.norm(IDENTITY - povm.sum(axis=0), ord=2) <= TOLERANCE
        hits = np.einsum("kij,kji->k", rhos, povm).real
        np.testing.assert_allclose(hits, 2 / n, atol=TOLERANCE)
        # Upper bound: sum_k Tr(rho_k E_k) <= sum_k Tr E_k = 2, so 2/n - eps is not sharp.
        assert hits.min() > minimax.equatorial_value(n) - 1e-9
        assert not hits.min() >= 2 / n + 1e-6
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
        assert not _certified(4, claim, n4["povm"], n4["prior"], n4["dual_operator"])
    assert _certified(4, 4 / 9, n4["povm"], n4["prior"], n4["dual_operator"])


def test_negative_perturbed_povm(n4):
    povm = n4["povm"].copy()
    povm[0] = povm[0] + 0.01 * IDENTITY  # breaks completeness
    assert not _certified(4, 4 / 9, povm, n4["prior"], n4["dual_operator"])
    # A complete but perturbed POVM is feasible, yet strictly suboptimal here.
    rhos = minimax.density_matrices(minimax.bloch_vectors(4))
    shifted = 0.9 * n4["povm"] + 0.1 * IDENTITY / 4
    assert np.linalg.norm(IDENTITY - shifted.sum(axis=0), ord=2) <= TOLERANCE
    assert np.linalg.eigvalsh(shifted).min() >= 0
    assert np.einsum("kij,kji->k", rhos, shifted).real.min() < 4 / 9 - 1e-6
    assert not _certified(4, 4 / 9, shifted, n4["prior"], n4["dual_operator"])


def test_negative_unnormalized_prior_and_infeasible_dual(n4):
    assert not _certified(4, 4 / 9, n4["povm"], 1.1 * n4["prior"], n4["dual_operator"])
    assert not _certified(4, 4 / 9, n4["povm"], n4["prior"], 0.99 * n4["dual_operator"])
    assert not _certified(4, 4 / 9, n4["povm"], n4["prior"], n4["dual_operator"] - 0.01 * IDENTITY)


def test_lower_value_is_not_by_itself_infeasible(n4):
    # Claiming a smaller value than optimal keeps the primal feasible, though the
    # dual then cannot certify it: infeasibility is not the right rejection here.
    rhos = minimax.density_matrices(minimax.bloch_vectors(4))
    hits = np.einsum("kij,kji->k", rhos, n4["povm"]).real
    assert hits.min() >= 0.4 - TOLERANCE
    assert not _certified(4, 0.4, n4["povm"], n4["prior"], n4["dual_operator"])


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
