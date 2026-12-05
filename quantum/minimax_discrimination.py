"""Minimax (worst-address) discrimination of reference qubit addresses.

P_minimax(n) = max over POVMs of min_k Tr(rho_k E_k), for the reference
states rho_k = (I + b_k . sigma) / 2 with theta_k = 2 pi k / n and
b_k = (sin t cos t, sin^2 t, cos t). Probabilities are dimensionless and
Bloch coordinates use the Pauli order (X, Y, Z).

Analytic characterization (n >= 3), with q = 1 - |v|^2 and d_k = 1 - v . b_k:

    F_n(v) = q * sum_k 1 / d_k            on the open unit ball,
    P_minimax = 2 / max F_n,              (unique interior maximizer v*)
    p_k = q / (F d_k),   E_k = t A rho_k A / d_k^2,   Y = t (I + v . sigma) / 2,

with A = I - v . sigma and t = 2 / F_n(v*). This module contains only the
analytic characterization and its reduced (one concave maximization)
numerical evaluation. Independent SDP validation lives in
validate_minimax_discrimination.py and does not import this solver path.
"""

from __future__ import annotations

import math

import numpy as np

from .capacity import _check_n

_IDENTITY = np.eye(2, dtype=np.complex128)
_PAULI = np.array([[[0, 1], [1, 0]], [[0, -1j], [1j, 0]], [[1, 0], [0, -1]]])
_ASYMPTOTIC_LIMIT = 3.0 * math.sqrt(6.0) / 4.0
_NEWTON_TOLERANCE = 1e-14
_MAX_NEWTON_STEPS = 200


def asymptotic_limit() -> float:
    """Return lim n * P_minimax(n) = 3 sqrt(6) / 4."""
    return _ASYMPTOTIC_LIMIT


def bloch_vectors(n: int) -> np.ndarray:
    """Return the (n, 3) Bloch vectors of the reference states."""
    _check_n(n)
    theta = 2.0 * math.pi * np.arange(n) / n
    return np.column_stack((np.sin(theta) * np.cos(theta), np.sin(theta) ** 2, np.cos(theta)))


def equatorial_bloch_vectors(n: int) -> np.ndarray:
    """Return the (n, 3) Bloch vectors of the equatorial encoding."""
    _check_n(n)
    theta = 2.0 * math.pi * np.arange(n) / n
    return np.column_stack((np.cos(theta), np.sin(theta), np.zeros(n)))


def equatorial_value(n: int) -> float:
    """Minimax success of equatorial states: 1 for n = 1, else 2/n."""
    _check_n(n)
    return 1.0 if n == 1 else 2.0 / n


def density_matrices(vectors: np.ndarray) -> np.ndarray:
    """Return (n, 2, 2) pure-state densities (I + b . sigma) / 2."""
    return 0.5 * (_IDENTITY + np.einsum("...i,ijk->...jk", vectors, _PAULI))


def _require_interior(v: np.ndarray) -> None:
    if float(v @ v) >= 1.0:
        raise ValueError("v must lie in the open unit ball")


def objective(v: np.ndarray, vectors: np.ndarray) -> float:
    """F_n(v) = (1 - |v|^2) sum_k 1 / (1 - v . b_k)."""
    v = np.asarray(v, dtype=float)
    _require_interior(v)
    return float((1.0 - v @ v) * np.sum(1.0 / (1.0 - vectors @ v)))


def gradient_hessian(v: np.ndarray, vectors: np.ndarray) -> tuple[float, np.ndarray, np.ndarray]:
    """Return F, its gradient and its Hessian at an interior point."""
    v = np.asarray(v, dtype=float)
    _require_interior(v)
    q = 1.0 - float(v @ v)
    d = 1.0 - vectors @ v
    s = float(np.sum(1.0 / d))
    b_sum = vectors.T @ (1.0 / d**2)
    c_sum = (vectors * (2.0 / d**3)[:, None]).T @ vectors
    gradient = q * b_sum - 2.0 * s * v
    hessian = q * c_sum - 2.0 * s * np.eye(3) - 2.0 * (np.outer(v, b_sum) + np.outer(b_sum, v))
    return q * s, gradient, hessian


def _backtrack(v: np.ndarray, direction: np.ndarray, value: float, vectors: np.ndarray):
    """Halve the step until it stays in the ball without decreasing F."""
    scale = 1.0
    while scale >= 1e-18:
        trial = v + scale * direction
        if trial @ trial < 1.0:
            candidate = gradient_hessian(trial, vectors)
            if candidate[0] >= value * (1.0 - 1e-15):
                return trial, candidate
        scale *= 0.5
    return None


def maximize(vectors: np.ndarray) -> tuple[np.ndarray, int]:
    """Maximize the strictly concave F by damped Newton from v = 0.

    Returns the maximizer and the number of Newton steps. Requires at least
    three Bloch vectors of distinct points, so that F is strictly concave.
    """
    v = np.zeros(3)
    value, gradient, hessian = gradient_hessian(v, vectors)
    for step in range(_MAX_NEWTON_STEPS):
        direction = np.linalg.solve(-hessian, gradient)
        if np.linalg.norm(direction) <= _NEWTON_TOLERANCE:
            return v, step
        moved = _backtrack(v, direction, value, vectors)
        if moved is None:
            return v, step
        v, (value, gradient, hessian) = moved
    return v, _MAX_NEWTON_STEPS


def _solution_from(v: np.ndarray, vectors: np.ndarray) -> dict:
    q = 1.0 - float(v @ v)
    d = 1.0 - vectors @ v
    value_f = q * float(np.sum(1.0 / d))
    t = 2.0 / value_f
    rhos = density_matrices(vectors)
    a_matrix = _IDENTITY - np.einsum("i,ijk->jk", v, _PAULI)
    povm = t * np.einsum("ij,kjl,lm->kim", a_matrix, rhos, a_matrix) / (d**2)[:, None, None]
    return {
        "value": t,
        "v": v,
        "q": q,
        "d": d,
        "prior": q / (value_f * d),
        "povm": povm,
        "dual_operator": 0.5 * t * (_IDENTITY + np.einsum("i,ijk->jk", v, _PAULI)),
        "objective_max": value_f,
    }


def solve_reference(n: int) -> dict:
    """Return the analytic optimum of the reference encoding.

    n = 1, 2 are exact special cases (value 1). For n >= 3 the maximizer of F
    is computed by Newton iteration. The dict holds value, interior vector,
    prior, POVM (n, 2, 2) and dual operator Y.
    """
    _check_n(n)
    vectors = bloch_vectors(n)
    if n <= 2:
        rhos = density_matrices(vectors)
        povm = np.zeros((n, 2, 2), dtype=np.complex128)
        if n == 1:
            povm[0] = _IDENTITY
            prior, dual = np.ones(1), rhos[0]
        else:
            povm[0, 0, 0] = povm[1, 1, 1] = 1.0
            prior, dual = np.full(2, 0.5), 0.5 * _IDENTITY
        return {"value": 1.0, "v": np.zeros(3), "prior": prior, "povm": povm, "dual_operator": dual}
    v, steps = maximize(vectors)
    solution = _solution_from(v, vectors)
    solution["newton_steps"] = steps
    return solution


def p_minimax(n: int) -> float:
    """P_minimax(n) of the reference encoding."""
    return solve_reference(n)["value"]


def exact_n3_n4() -> dict[int, dict[str, object]]:
    """Return rational data (v, F, P_minimax, prior) for n = 3 and n = 4."""
    from fractions import Fraction as Q

    return {
        3: {"v": (Q(0), Q(2, 5), Q(-1, 5)), "F": Q(10, 3), "value": Q(3, 5),
            "prior": (Q(1, 5), Q(2, 5), Q(2, 5))},
        4: {"v": (Q(0), Q(1, 2), Q(0)), "F": Q(9, 2), "value": Q(4, 9),
            "prior": (Q(1, 6), Q(1, 3), Q(1, 6), Q(1, 3))},
    }


def n_times_value(n: int) -> float:
    """n * P_minimax(n); tends to 3 sqrt(6) / 4."""
    return n * p_minimax(n)


def averaged_continuous_objective(a: float) -> float:
    """Continuum limit of F_n(0, a, 0)/n, equal to (1 + a) sqrt(1 - a)."""
    return (1.0 + a) * math.sqrt(1.0 - a)


def certificate_residuals(vectors: np.ndarray, solution: dict) -> dict:
    """Residuals of the analytic certificate against the stated problem.

    completeness: spectral norm of I - sum E_k; minimum_eigenvalue: smallest
    eigenvalue over all E_k; dual_slack: min eig(Y - p_k rho_k); hit_spread:
    max - min of Tr(rho_k E_k); gap: Tr Y - min_k hit; normalization: |sum p - 1|;
    complementarity: max_k ||(Y - p_k rho_k) E_k||_F.
    """
    rhos = density_matrices(vectors)
    povm, prior, dual = solution["povm"], solution["prior"], solution["dual_operator"]
    hits = np.einsum("kij,kji->k", rhos, povm).real
    slack = dual - prior[:, None, None] * rhos
    return {
        "completeness": float(np.linalg.norm(_IDENTITY - povm.sum(axis=0), ord=2)),
        "minimum_eigenvalue": float(np.linalg.eigvalsh(povm).min()),
        "dual_slack": float(np.linalg.eigvalsh(slack).min()),
        "hit_spread": float(hits.max() - hits.min()),
        "gap": float(np.trace(dual).real - hits.min()),
        "normalization": float(abs(prior.sum() - 1.0)),
        "minimum_prior": float(prior.min()),
        "complementarity": float(max(np.linalg.norm(s @ e) for s, e in zip(slack, povm))),
    }
