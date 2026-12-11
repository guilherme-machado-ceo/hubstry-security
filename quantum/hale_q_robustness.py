"""HALE-Q4-00 — binary robustness of HALE-Q single-qubit families under noise.

Four families are evaluated and reported separately. None is canonical: the
authorial corpus writes h(f0/n) with a frequency where a ratio is expected,
so the reading of r is a DOCUMENTARY_LIMITATION, not a choice made here.

  E-lit       r = 1/k, theta = pi*h(r), phi = 2*pi*g(r),
              h(r) = 1 - 1/r, g(r) = r mod 1
              (HALE-Q whitepaper v1.0, Sec. 2.1, with f0 normalised to 1;
              the Sec. 4.1 protocol uses the same ratio frequency/f0).
  E-ratio     same h, g with the harmonic-ratio reading r = k.
  E-repo      theta_k = 2*pi*k/n, amplitudes cos(theta/2), exp(i*theta)
              sin(theta/2) (quantum/harmonic_state.py). Inspired by the
              paper, not identical to it.
  equatorial  control (|0> + exp(2*pi*i*k/n)|1>)/sqrt(2), k = 0 on +x.

k is the harmonic (or grid) index of one state; n is the cardinality of the
set. E-lit and E-ratio use k = 1..n (divisor set D = {1..N}, HALE v2.0
Sec. 2.1); E-repo and the control use k = 0..n-1.

Channels, with p = 0 noiseless and p = 1 complete:
  depolarizing  D_p(rho) = (1 - p) rho + p I/2           Bloch r -> (1-p) r
  dephasing     Z_p(rho) = (1 - p/2) rho + (p/2) Z rho Z  (x, y) -> (1-p)(x, y)

The grid p in {0, 1/4, 1/2, 3/4, 1} is a methodological choice of this
experiment, not a parameter of the authorial corpus.

Only binary, equiprobable metrics are computed: the trace distance T of each
unordered pair and the Helstrom success 1/2 + T/2. Nothing here measures
n-label discrimination or QRAC performance (QRAC: NOT_TESTED, the evaluator
is not integrated in main).
"""

from __future__ import annotations

import cmath
import hashlib
import json
import math
from fractions import Fraction
from itertools import combinations, product

import numpy as np

from .harmonic_state import harmonic_qubit

SIZES = (4, 8, 12)
NOISE_GRID = tuple(Fraction(i, 4) for i in range(5))
CHANNELS = ("depolarizing", "dephasing")
FAMILIES = ("E-lit", "E-ratio", "E-repo", "equatorial")
QRAC_STATUS = "NOT_TESTED"
TOL = 1e-12

IDENTITY = np.eye(2, dtype=np.complex128)
PAULIS = (
    np.array([[0, 1], [1, 0]], dtype=np.complex128),
    np.array([[0, -1j], [1j, 0]], dtype=np.complex128),
    np.diag([1.0, -1.0]).astype(np.complex128),
)


def h(r: Fraction) -> Fraction:
    """Polar map of HALE-Q v1.0 Sec. 2.1."""
    return 1 - 1 / r


def g(r: Fraction) -> Fraction:
    """Phase map of HALE-Q v1.0 Sec. 2.1."""
    return r % 1


def paper_angles(r: Fraction) -> tuple[float, float]:
    """(theta, phi) = (pi*h(r), 2*pi*g(r))."""
    return math.pi * float(h(r)), 2.0 * math.pi * float(g(r))


def amplitudes(theta: float, phi: float) -> np.ndarray:
    return np.array(
        [math.cos(theta / 2.0), cmath.exp(1j * phi) * math.sin(theta / 2.0)],
        dtype=np.complex128,
    )


def lit_family(n: int) -> list[np.ndarray]:
    return [amplitudes(*paper_angles(Fraction(1, k))) for k in range(1, n + 1)]


def ratio_family(n: int) -> list[np.ndarray]:
    return [amplitudes(*paper_angles(Fraction(k))) for k in range(1, n + 1)]


def repo_family(n: int) -> list[np.ndarray]:
    return [np.array(harmonic_qubit(k, n).amplitudes, dtype=np.complex128) for k in range(n)]


def equatorial_family(n: int) -> list[np.ndarray]:
    return [amplitudes(math.pi / 2.0, 2.0 * math.pi * k / n) for k in range(n)]


FAMILY_BUILDERS = {
    "E-lit": lit_family,
    "E-ratio": ratio_family,
    "E-repo": repo_family,
    "equatorial": equatorial_family,
}


def lit_exact_z(k: int) -> int:
    """Exact Bloch z of E-lit: theta = pi*(1 - k), so x = y = 0, z = (-1)^(k-1)."""
    return (-1) ** (k - 1)


def lit_exact_trace_distance(a: int, b: int, channel: str, p: Fraction) -> Fraction:
    """Exact T for E-lit indices a, b; dephasing leaves z-states unchanged."""
    base = Fraction(abs(lit_exact_z(a) - lit_exact_z(b)), 2)
    return base * (1 - p) if channel == "depolarizing" else base


def density(psi: np.ndarray) -> np.ndarray:
    return np.outer(psi, psi.conj())


def depolarize(rho: np.ndarray, p: float) -> np.ndarray:
    return (1.0 - p) * rho + p * IDENTITY / 2.0


def dephase(rho: np.ndarray, p: float) -> np.ndarray:
    z = PAULIS[2]
    return (1.0 - p / 2.0) * rho + (p / 2.0) * (z @ rho @ z)


CHANNEL_MAPS = {"depolarizing": depolarize, "dephasing": dephase}


def noisy_densities(states: list[np.ndarray], channel: str, p: Fraction) -> list[np.ndarray]:
    apply = CHANNEL_MAPS[channel]
    return [apply(density(psi), float(p)) for psi in states]


def bloch(rho: np.ndarray) -> np.ndarray:
    return np.array([np.real(np.trace(rho @ pauli)) for pauli in PAULIS])


def trace_distance(rho: np.ndarray, sigma: np.ndarray) -> float:
    return 0.5 * float(np.sum(np.abs(np.linalg.eigvalsh(rho - sigma))))


def helstrom_direct(rho: np.ndarray, sigma: np.ndarray) -> float:
    """Success of the projector onto the positive eigenspace of rho - sigma."""
    values, vectors = np.linalg.eigh(rho - sigma)
    positive = vectors[:, values > 0]
    projector = positive @ positive.conj().T
    guess_rho = np.trace(projector @ rho)
    guess_sigma = np.trace((IDENTITY - projector) @ sigma)
    return 0.5 * float(np.real(guess_rho + guess_sigma))


def predicted_trace_distance(ra: np.ndarray, rb: np.ndarray, channel: str, p: Fraction) -> float:
    """Closed form from the Bloch contraction of each channel."""
    d = ra - rb
    scale = 1.0 - float(p)
    if channel == "depolarizing":
        return scale * float(np.linalg.norm(d)) / 2.0
    return math.hypot(scale * math.hypot(d[0], d[1]), d[2]) / 2.0


def fidelity(a: np.ndarray, b: np.ndarray) -> float:
    return float(abs(np.vdot(a, b)) ** 2)


def duplicate_pairs(states: list[np.ndarray]) -> set[tuple[int, int]]:
    """Pairs of indices that are the same physical state (fidelity 1)."""
    pairs = combinations(range(len(states)), 2)
    return {(i, j) for i, j in pairs if fidelity(states[i], states[j]) > 1.0 - TOL}


def distinct_rays(states: list[np.ndarray]) -> int:
    later_copies = {j for _, j in duplicate_pairs(states)}
    return len(states) - len(later_copies)


def pair_distances(rhos: list[np.ndarray]) -> dict[tuple[int, int], float]:
    pairs = combinations(range(len(rhos)), 2)
    return {(i, j): trace_distance(rhos[i], rhos[j]) for i, j in pairs}


def _clean(value: float) -> float:
    return round(value, 12) + 0.0


def summarize(distances: dict, duplicates: set) -> dict:
    """Separate p = 0 degeneracy (duplicates) from noise-induced collapse."""
    distinct = [t for pair, t in distances.items() if pair not in duplicates]
    t_min = min(distinct)
    return {
        "t_min_all_pairs": _clean(min(distances.values())),
        "t_min_distinct": _clean(t_min),
        "t_mean_distinct": _clean(sum(distinct) / len(distinct)),
        "helstrom_worst_distinct": _clean(0.5 + t_min / 2.0),
        "collapsed_distinct_pairs": sum(1 for t in distinct if t < TOL),
    }


def degeneracy_row(family: str, n: int) -> dict:
    states = FAMILY_BUILDERS[family](n)
    return {
        "family": family,
        "n": n,
        "distinct_rays": distinct_rays(states),
        "duplicate_pairs": sorted(duplicate_pairs(states)),
    }


def noise_row(family: str, n: int, channel: str, p: Fraction) -> dict:
    states = FAMILY_BUILDERS[family](n)
    distances = pair_distances(noisy_densities(states, channel, p))
    row = {"family": family, "n": n, "channel": channel, "p": str(p)}
    row.update(summarize(distances, duplicate_pairs(states)))
    return row


def run_experiment() -> dict:
    degeneracy = [degeneracy_row(f, n) for f, n in product(FAMILIES, SIZES)]
    grid = product(FAMILIES, SIZES, CHANNELS, NOISE_GRID)
    noise = [noise_row(*case) for case in grid]
    return {"qrac": QRAC_STATUS, "degeneracy": degeneracy, "noise": noise}


def digest(results: dict) -> str:
    payload = json.dumps(results, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
