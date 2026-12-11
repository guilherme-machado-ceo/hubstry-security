"""
tests/test_hale_q_robustness.py — HALE-Q4-00 binary robustness checks.

Validates density matrices, channel limits, the Helstrom formula, the Bloch
closed forms (including the affine depolarizing prediction), the exact E-lit
table and the E-repo regression, then prints the evidence block to the CI log.

Run from repository root:  pytest tests/ -v
"""

from __future__ import annotations

import json
import math
import sys
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantum import hale_q_robustness as q4  # noqa: E402
from quantum.harmonic_state import harmonic_qubit  # noqa: E402

ATOL = 1e-12
CASES = list(product(q4.FAMILIES, q4.SIZES, q4.CHANNELS, q4.NOISE_GRID))


def _densities(case):
    family, n, channel, p = case
    return q4.noisy_densities(q4.FAMILY_BUILDERS[family](n), channel, p)


def _assert_valid_density(rho):
    assert np.allclose(rho, rho.conj().T, atol=ATOL)
    assert abs(np.trace(rho) - 1.0) < ATOL
    assert np.linalg.eigvalsh(rho).min() > -ATOL


@pytest.mark.parametrize("family,n", list(product(q4.FAMILIES, q4.SIZES)))
def test_states_are_normalized(family, n):
    for psi in q4.FAMILY_BUILDERS[family](n):
        assert abs(np.linalg.norm(psi) - 1.0) < ATOL


@pytest.mark.parametrize("case", CASES)
def test_noisy_densities_are_valid(case):
    for rho in _densities(case):
        _assert_valid_density(rho)


@pytest.mark.parametrize("family,n", list(product(q4.FAMILIES, q4.SIZES)))
def test_channel_limits(family, n):
    for psi in q4.FAMILY_BUILDERS[family](n):
        rho = q4.density(psi)
        assert np.allclose(q4.depolarize(rho, 0.0), rho, atol=ATOL)
        assert np.allclose(q4.dephase(rho, 0.0), rho, atol=ATOL)
        assert np.allclose(q4.depolarize(rho, 1.0), np.eye(2) / 2.0, atol=ATOL)
        assert np.allclose(q4.dephase(rho, 1.0), np.diag(np.diag(rho)), atol=ATOL)


@pytest.mark.parametrize("case", CASES)
def test_helstrom_and_bloch_closed_forms(case):
    rhos = _densities(case)
    clean = q4.FAMILY_BUILDERS[case[0]](case[1])
    for i, j in combinations(range(len(rhos)), 2):
        t = q4.trace_distance(rhos[i], rhos[j])
        assert abs(q4.helstrom_direct(rhos[i], rhos[j]) - (0.5 + t / 2.0)) < ATOL
        ra, rb = q4.bloch(q4.density(clean[i])), q4.bloch(q4.density(clean[j]))
        assert abs(q4.predicted_trace_distance(ra, rb, case[2], case[3]) - t) < ATOL


@pytest.mark.parametrize("family,n", list(product(q4.FAMILIES, q4.SIZES)))
def test_depolarizing_is_affine(family, n):
    states = q4.FAMILY_BUILDERS[family](n)
    base = q4.pair_distances(q4.noisy_densities(states, "depolarizing", Fraction(0)))
    for p in q4.NOISE_GRID:
        noisy = q4.pair_distances(q4.noisy_densities(states, "depolarizing", p))
        for pair, t in noisy.items():
            assert abs(t - (1 - float(p)) * base[pair]) < ATOL


@pytest.mark.parametrize("case", [c for c in CASES if c[0] == "E-lit"])
def test_lit_matches_exact_table(case):
    _, n, channel, p = case
    distances = q4.pair_distances(_densities(case))
    for (i, j), t in distances.items():
        exact = q4.lit_exact_trace_distance(i + 1, j + 1, channel, p)
        assert abs(t - float(exact)) < ATOL


@pytest.mark.parametrize("n", q4.SIZES)
def test_lit_collapses_to_two_rays(n):
    states = q4.lit_family(n)
    for k, psi in enumerate(states, start=1):
        z = q4.bloch(q4.density(psi))
        assert np.allclose(z, [0.0, 0.0, q4.lit_exact_z(k)], atol=ATOL)
    assert q4.distinct_rays(states) == 2


@pytest.mark.parametrize("n", q4.SIZES)
def test_repo_regression(n):
    for k, psi in enumerate(q4.repo_family(n)):
        theta = 2.0 * math.pi * k / n
        assert np.allclose(psi, q4.amplitudes(theta, theta), atol=ATOL)
        assert np.allclose(psi, harmonic_qubit(k, n).amplitudes, atol=ATOL)
    assert q4.duplicate_pairs(q4.repo_family(n)) == {(n // 4, 3 * n // 4)}


@pytest.mark.parametrize("n", q4.SIZES)
def test_ratio_and_equatorial_are_injective(n):
    assert q4.distinct_rays(q4.ratio_family(n)) == n
    assert q4.distinct_rays(q4.equatorial_family(n)) == n


@pytest.mark.parametrize("n", q4.SIZES)
def test_ratio_noiseless_minimum(n):
    row = q4.noise_row("E-ratio", n, "depolarizing", Fraction(0))
    expected = math.sin(math.pi / (2 * n * (n - 1)))
    assert abs(row["t_min_distinct"] - expected) < 1e-11


def test_evidence_block(capsys):
    results = q4.run_experiment()
    with capsys.disabled():
        print("\n=== HALE_Q4_00 BEGIN ===")
        for row in results["degeneracy"] + results["noise"]:
            print(json.dumps(row, sort_keys=True))
        print(f"qrac={results['qrac']}")
        print(f"digest={q4.digest(results)}")
        print("=== HALE_Q4_00 END ===")
    assert results["qrac"] == "NOT_TESTED"
