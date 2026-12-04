"""Minimum-error discrimination of equiprobable reference qubit addresses.

Outcome k guesses address k. Probabilities are dimensionless, and Bloch
coordinates use the Pauli order (X, Y, Z) in the computational basis.
"""

from __future__ import annotations

import math

import numpy as np

from .capacity import _check_n, reference_states

_IDENTITY = np.eye(2, dtype=np.complex128)
_PAULI = np.array([[[0, 1], [1, 0]], [[0, -1j], [1j, 0]], [[1, 0], [0, -1]]])


def _odd_offset(n: int) -> float:
    return 2.0 * math.sin(math.pi / (2 * n)) ** 2


def odd_deficit(n: int) -> float:
    """Return 2/n minus the optimum for odd n >= 3, without subtraction."""
    _check_n(n)
    if n < 3 or n % 2 == 0:
        raise ValueError("the odd deficit requires odd n >= 3")
    offset = _odd_offset(n)
    hypotenuse = math.hypot(1.0, offset)
    return offset**2 / (n * hypotenuse * (1.0 + hypotenuse))


def p_opt(n: int) -> float:
    """Optimal average success for n equiprobable reference addresses."""
    _check_n(n)
    if n == 1:
        return 1.0
    return 2.0 / n if n % 2 == 0 else 2.0 / n - odd_deficit(n)


def r_n(n: int) -> float:
    """Radius of the minimum enclosing Bloch ball (zero for a singleton)."""
    _check_n(n)
    if n == 1:
        return 0.0
    return 1.0 if n % 2 == 0 else 1.0 / math.hypot(1.0, _odd_offset(n))


def center(n: int) -> np.ndarray:
    """Return the dimensionless (x, y, z) center of the minimum Bloch ball."""
    _check_n(n)
    if n == 1:
        return np.array([0.0, 0.0, 1.0])
    if n % 2 == 0:
        return np.zeros(3)
    offset = _odd_offset(n)
    return np.array([0.0, offset, offset**2]) / (1.0 + offset**2)


def _pauli_contraction(vectors: np.ndarray) -> np.ndarray:
    return np.einsum("...i,ijk->...jk", vectors, _PAULI)


def _odd_povm_elements(n: int) -> np.ndarray:
    angle = math.pi / n
    cosine = math.cos(angle)
    sine = math.sin(angle)
    points = np.array([[0.0, 0.0, 1.0], [-sine * cosine, sine**2, -cosine],
                       [sine * cosine, sine**2, -cosine]])
    directions = (points - center(n)) / r_n(n)
    side_weight = 1.0 / ((1.0 + cosine) * (1.0 + _odd_offset(n)**2))
    weights = np.array([2.0 - 2.0 * side_weight, side_weight, side_weight])
    return 0.5 * weights[:, None, None] * (_IDENTITY + _pauli_contraction(directions))


def primal_povm(n: int) -> np.ndarray:
    """Return optimal POVM elements as an (n, 2, 2) complex array.

    The singleton has one identity outcome. Even n uses addressed north
    and south poles. Odd n uses address 0 and the two nearest to south.
    All other outcome matrices are exactly zero.
    """
    _check_n(n)
    elements = np.zeros((n, 2, 2), dtype=np.complex128)
    if n == 1:
        elements[0] = _IDENTITY
    elif n % 2 == 0:
        elements[0, 0, 0] = elements[n // 2, 1, 1] = 1.0
    else:
        elements[[0, n // 2, n // 2 + 1]] = _odd_povm_elements(n)
    return elements


def dual_operator(n: int) -> np.ndarray:
    """Return a (2, 2) Hermitian certificate Y >= rho_k/n, with trace p_opt."""
    _check_n(n)
    return ((1.0 + r_n(n)) * _IDENTITY + _pauli_contraction(center(n))) / (2 * n)


def srm_closed_form(n: int) -> float:
    """Average success of the square-root measurement on reference states."""
    _check_n(n)
    if n <= 2:
        return 1.0
    if n == 4:
        return (4.0 + math.sqrt(3.0)) / 12.0
    return (14.0 + 5.0 * math.sqrt(3.0)) / (12.0 * n)


def individual_success_probabilities(n: int) -> np.ndarray:
    """Return tr(rho_k M_k) for each address, using the average-optimal POVM."""
    states = reference_states(n)
    return np.einsum("ki,kij,kj->k", states.conj(), primal_povm(n), states).real
