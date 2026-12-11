"""HALE-Q3-R1-AUD: independent audit route for PR #45 (NumPy, itertools, fractions only).

Does not import quantum/qrac_balanced.py or tests/test_qrac_balanced.py.
quantum/harmonic_state.py is used only to compare Bloch vectors and to build the
density matrices of the direct Helstrom route.

Own constructions:
  states     exact cos/sin of 2 pi k / n as powers of a recognised primitive root
             omega = c + i s in Q(sqrt d)[i], checked exactly (omega^n = 1, primitive);
  labelings  enumerated as (x_0, x_1) sign patterns: x_0 balanced, then x_1 with
             n/4 ones on each x_0 level;
  exactness  |16 S_j|^2 = R + Q sqrt(d) with integers; every comparison of
             sqrt(M_0) + sqrt(M_1) with sqrt(K) is decided by squaring with signs.
The HALE_Q3_AUD block printed to the CI log carries the recomputed values.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import math
import time
from fractions import Fraction as F

import numpy as np
import pytest

from quantum import harmonic_state

SIZES = (4, 8, 12)
ENCODINGS = ("reference", "equatorial")
CASES = [(n, e) for n in SIZES for e in ENCODINGS]
ROOT_OF = {4: 2, 8: 2, 12: 3}  # d of Q(sqrt d); n = 4 coordinates are rational
SCALE = 16  # coordinates are (A + B sqrt d) / 16 with integers A, B
TOL = 1e-12

# Values declared in Sec. 5 of docs/research/hale-q-q3-r1-2026-12.md (head 67699cf).
# Exact forms: ("field", p, q) means P = p + q sqrt(d); ("radical", c, (a, b)) means
# P = 1/2 + c sqrt(a + b sqrt(d)).
DECLARED = {
    (4, "reference"): {"min": ("field", F(3, 4), F(0)), "max": ("field", F(3, 4), F(0)),
                       "P_min": 0.75, "P_max": 0.75, "P_mean": 0.75, "tally": (0, 24, 0), "optimal": 24},
    (4, "equatorial"): {"min": ("field", F(1, 2), F(1, 8)), "max": ("field", F(1, 2), F(1, 4)),
                        "P_min": 0.6767766952966369, "P_max": 0.8535533905932737,
                        "P_mean": 0.7357022603955158, "tally": (8, 0, 16), "optimal": 8},
    (8, "reference"): {"min": ("field", F(7, 16), F(1, 16)), "max": ("field", F(9, 16), F(1, 8)),
                       "P_min": 0.5258883476483184, "P_max": 0.7392766952966369,
                       "P_mean": 0.6502097891352847, "tally": (0, 0, 2520), "optimal": 64},
    (8, "equatorial"): {"min": ("field", F(1, 2), F(0)), "max": ("radical", F(1, 16), (16, 8)),
                        "P_min": 0.5, "P_max": 0.8266407412190941,
                        "P_mean": 0.6678599587756692, "tally": (208, 0, 2312), "optimal": 16},
    (12, "reference"): {"min": ("field", F(1, 2), F(0)), "max": ("field", F(2, 3), F(1, 24)),
                        "P_min": 0.5, "P_max": 0.7388354503153699,
                        "P_mean": 0.6189930806992223, "tally": (0, 0, 369600), "optimal": 96},
    (12, "equatorial"): {"min": ("field", F(1, 2), F(0)), "max": ("radical", F(1, 24), (32, 16)),
                         "P_min": 0.5, "P_max": 0.8219752754296894,
                         "P_mean": 0.6347198545908629, "tally": (2184, 0, 367416), "optimal": 24},
}
DECLARED_HASHES = {
    "enumeration": {4: "efc07edf6fd3b9cf94b2d04390eead17ae403b9a939f4ca5f652eb9f041e7af4",
                    8: "fa37125737df3b1c5936e59f5e852e45e739e2c49973d28b067272031cef3885",
                    12: "4199e8e3706c481f1ac859496b86bc100f33798b3d0c733129cd6176d29871db"},
    "optimum": {(4, "reference"): "efc07edf6fd3b9cf94b2d04390eead17ae403b9a939f4ca5f652eb9f041e7af4",
                (4, "equatorial"): "de41084ae7216cc25a4f2cf257905c4639ef8bf5da96756740390c4aa3f09628",
                (8, "reference"): "5c111e72c558984dbcc163b6096c85690510484036932d3b49c0d683b77284af",
                (8, "equatorial"): "13fc74b5c94d61e0b7389b77b502016a67f53c5c1345300b6d19dc66f5c446be",
                (12, "reference"): "464ed14c98b8d6553e33a38a3ccb02bd8e0b3b79eb78dc2098c7711958ee1c4f",
                (12, "equatorial"): "eb0ad647c0f2ce907fd61b1f79360966cc689db682e6e87e828162f326241d15"},
}
DECLARED_MOMENTS = {(4, "reference"): F(4), (8, "reference"): F(48, 7), (12, "reference"): F(108, 11),
                    (4, "equatorial"): F(16, 3), (8, "equatorial"): F(64, 7),
                    (12, "equatorial"): F(144, 11)}
TIMES: dict[str, float] = {}
DEVIATIONS: dict[str, float] = {}


# --- arithmetic in Q(sqrt d): elements are pairs (p, q) = p + q sqrt(d) ---------------


def f_add(x, y):
    return (x[0] + y[0], x[1] + y[1])


def f_sub(x, y):
    return (x[0] - y[0], x[1] - y[1])


def f_mul(x, y, d):
    return (x[0] * y[0] + d * x[1] * y[1], x[0] * y[1] + x[1] * y[0])


def f_sign(x, d) -> int:
    """Exact sign of p + q sqrt(d), d not a square."""
    sp, sq = (x[0] > 0) - (x[0] < 0), (x[1] > 0) - (x[1] < 0)
    if sp * sq >= 0:
        return sp or sq
    return sp if x[0] * x[0] > d * x[1] * x[1] else sq


def root_sum_sign(m0, m1, k, d) -> int:
    """Exact sign of sqrt(m0) + sqrt(m1) - sqrt(k) for nonnegative m0, m1, k in Q(sqrt d).

    Both sides are nonnegative, so the sign is that of 2 sqrt(m0 m1) - D with
    D = k - m0 - m1; for D >= 0 it is the sign of 4 m0 m1 - D^2.
    """
    assert min(f_sign(m0, d), f_sign(m1, d), f_sign(k, d)) >= 0
    gap = f_sub(f_sub(k, m0), m1)
    if f_sign(gap, d) < 0:
        return 1
    return f_sign(f_sub(f_mul((4 * m0[0], 4 * m0[1]), m1, d), f_mul(gap, gap, d)), d)


def sign_array(a: np.ndarray, b: np.ndarray, d: int) -> np.ndarray:
    """Vectorised exact sign of a + b sqrt(d) for integer arrays."""
    sa, sb = np.sign(a), np.sign(b)
    dominant = np.where(a * a > d * b * b, sa, sb)
    return np.where(sa * sb < 0, dominant, np.where(sa != 0, sa, sb))


# --- exact states -------------------------------------------------------------------------


def recognise(value: float, d: int) -> tuple[F, F]:
    """The unique (a + b sqrt d) / 4, |a|, |b| <= 4, equal to value within 1e-9."""
    hits = [(F(a, 4), F(b, 4)) for a, b in itertools.product(range(-4, 5), repeat=2)
            if abs(a + b * math.sqrt(d) - 4 * value) < 1e-9]
    assert len(hits) == 1
    return hits[0]


def g_mul(z, w, d):
    """(c + i s)(c' + i s') with c, s in Q(sqrt d)."""
    re = f_sub(f_mul(z[0], w[0], d), f_mul(z[1], w[1], d))
    return (re, f_add(f_mul(z[0], w[1], d), f_mul(z[1], w[0], d)))


ONE = ((F(1), F(0)), (F(0), F(0)))


def unit_powers(n: int) -> list:
    """Exact (cos, sin) of 2 pi k / n, k = 0..n-1, as powers of a primitive root."""
    d = ROOT_OF[n]
    omega = (recognise(math.cos(2 * math.pi / n), d), recognise(math.sin(2 * math.pi / n), d))
    powers = [ONE]
    for _ in range(n):
        powers.append(g_mul(powers[-1], omega, d))
    assert powers[n] == ONE and ONE not in powers[1:n]
    return powers[:n]


def exact_vectors(n: int, encoding: str) -> list:
    d, zero = ROOT_OF[n], (F(0), F(0))
    rows = []
    for c, s in unit_powers(n):
        rows.append((f_mul(s, c, d), f_mul(s, s, d), c) if encoding == "reference" else (c, s, zero))
    return rows


def to_float(x, d) -> float:
    return float(x[0]) + float(x[1]) * math.sqrt(d)


def integer_arrays(n: int, encoding: str) -> tuple[np.ndarray, np.ndarray]:
    """Integer A, B of shape (n, 3) with b_k = (A_k + B_k sqrt d) / SCALE."""
    flat = [x for row in exact_vectors(n, encoding) for x in row]
    for x in flat:
        assert (x[0] * SCALE).denominator == 1 and (x[1] * SCALE).denominator == 1
    a = np.array([int(x[0] * SCALE) for x in flat], dtype=np.int64).reshape(n, 3)
    b = np.array([int(x[1] * SCALE) for x in flat], dtype=np.int64).reshape(n, 3)
    return a, b


# --- own enumeration of balanced labelings ------------------------------------------------


def _second_bits(x0: np.ndarray, n: int) -> np.ndarray:
    """All x_1 rows with n/4 ones where x_0 = 0 and n/4 ones where x_0 = 1."""
    zeros, ones = np.flatnonzero(x0 == 0), np.flatnonzero(x0 == 1)
    rows = []
    for low, high in itertools.product(itertools.combinations(zeros, n // 4),
                                       itertools.combinations(ones, n // 4)):
        row = np.zeros(n, dtype=np.uint8)
        row[list(low + high)] = 1
        rows.append(row)
    return np.array(rows)


def labelings(n: int) -> np.ndarray:
    """(count, n) uint8 label index 2 x_0 + x_1, rows in lexicographic order."""
    blocks = []
    for ones in itertools.combinations(range(n), n // 2):
        x0 = np.zeros(n, dtype=np.uint8)
        x0[list(ones)] = 1
        blocks.append(2 * x0 + _second_bits(x0, n))
    rows = np.vstack(blocks).astype(np.uint8)
    return np.ascontiguousarray(rows[np.lexsort(rows.T[::-1])])


_CACHE: dict = {}


def cached_labelings(n: int) -> np.ndarray:
    if n not in _CACHE:
        start = time.perf_counter()
        _CACHE[n] = labelings(n)
        TIMES[f"enumerate_n{n}"] = time.perf_counter() - start
    return _CACHE[n]


def signs(rows: np.ndarray) -> np.ndarray:
    """(2, count, n) int64 of (-1)^(x_kj): x_0 = label >> 1, x_1 = label & 1."""
    bits = np.stack(((rows >> 1) & 1, rows & 1)).astype(np.int64)
    return 1 - 2 * bits


def squared_norms(rows: np.ndarray, n: int, encoding: str) -> tuple[np.ndarray, np.ndarray]:
    """M_j = |16 S_j|^2 = R_j + Q_j sqrt(d), as (2, count) integer arrays."""
    a, b = integer_arrays(n, encoding)
    s = signs(rows)
    sa, sb = s @ a, s @ b
    return (sa * sa).sum(-1) + ROOT_OF[n] * (sb * sb).sum(-1), 2 * (sa * sb).sum(-1)


# --- per-case evaluation ------------------------------------------------------------------


def target_square(claim, n: int, d: int) -> tuple[F, F]:
    """K = X^2, X = 64 n (P - 1/2) = sqrt(M_0) + sqrt(M_1), for a declared exact P."""
    if claim[0] == "radical":
        _, c, (a, b) = claim
        factor = (64 * n * c) ** 2
        return (factor * a, factor * b)
    x = (64 * n * (claim[1] - F(1, 2)), 64 * n * claim[2])
    assert f_sign(x, d) >= 0
    return f_mul(x, x, d)


def float_probability(key, n: int, d: int) -> float:
    r0, q0, r1, q1 = key
    root = math.sqrt(d)
    return 0.5 + (math.sqrt(r0 + q0 * root) + math.sqrt(r1 + q1 * root)) / (64 * n)


def class_signs(keys: np.ndarray, k, d: int) -> np.ndarray:
    pairs = [((F(r0), F(q0)), (F(r1), F(q1))) for r0, q0, r1, q1 in keys.tolist()]
    return np.array([root_sum_sign(m0, m1, k, d) for m0, m1 in pairs])


def tally(sign: np.ndarray, counts: np.ndarray) -> tuple[int, int, int]:
    return tuple(int(counts[sign == value].sum()) for value in (1, 0, -1))


def _classes(rows: np.ndarray, n: int, encoding: str):
    """Labelings grouped by the exact ordered pair (M_0, M_1)."""
    r, q = squared_norms(rows, n, encoding)
    keys, inverse, counts = np.unique(np.stack((r[0], q[0], r[1], q[1]), axis=1), axis=0,
                                      return_inverse=True, return_counts=True)
    return keys, inverse.reshape(-1), counts, (r, q)


def _mean_text(r: np.ndarray, q: np.ndarray, d: int) -> str:
    """Exact mean of M_j / 256 = |S_j|^2 over all labelings."""
    scale = 256 * len(r)
    return f"{F(int(r.sum()), scale)}+{F(int(q.sum()), scale)}*sqrt({d})"


def evaluate(n: int, encoding: str) -> dict:
    start = time.perf_counter()
    d, rows, claim = ROOT_OF[n], cached_labelings(n), DECLARED[n, encoding]
    keys, inverse, counts, (r, q) = _classes(rows, n, encoding)
    floats = np.array([float_probability(key, n, d) for key in keys.tolist()])
    vs_max = class_signs(keys, target_square(claim["max"], n, d), d)
    vs_min = class_signs(keys, target_square(claim["min"], n, d), d)
    optimal = rows[np.isin(inverse, np.flatnonzero(vs_max == 0))]
    result = {
        "n": n, "encoding": encoding, "count": int(len(rows)),
        "P_min": float(floats.min()), "P_max": float(floats.max()),
        "P_mean": math.fsum((counts * floats).tolist()) / len(rows),
        "tally_vs_3_4": tally(class_signs(keys, (F(256 * n * n), F(0)), d), counts),
        "max_exact": {"above": int((vs_max > 0).sum()), "equal_labelings": int(counts[vs_max == 0].sum())},
        "min_exact": {"below": int((vs_min < 0).sum()), "equal_labelings": int(counts[vs_min == 0].sum())},
        "qubit_bound_violations": int((class_signs(keys, (F(512 * n * n), F(0)), d) > 0).sum()),
        "optimum_sha256": hashlib.sha256(optimal.tobytes()).hexdigest(),
        "first_optimum": ",".join(f"{v >> 1}{v & 1}" for v in optimal[0].tolist()),
        "mean_squared_norm": [_mean_text(r[0], q[0], d), _mean_text(r[1], q[1], d)],
    }
    TIMES[f"evaluate_n{n}_{encoding}"] = time.perf_counter() - start
    return result


_RESULTS: dict = {}


def result(n: int, encoding: str) -> dict:
    if (n, encoding) not in _RESULTS:
        _RESULTS[n, encoding] = evaluate(n, encoding)
    return _RESULTS[n, encoding]


# --- A2: classical bound ------------------------------------------------------------------


def classical_optimum() -> tuple[F, int]:
    """Best of the 16 x 16 = 256 deterministic one-bit strategies, uniform x and j."""
    inputs = list(itertools.product((0, 1), repeat=2))
    maps = list(itertools.product((0, 1), repeat=2))  # decoder g_j: message -> bit
    best, count = F(0), 0
    for encoder in itertools.product((0, 1), repeat=4):
        for g0, g1 in itertools.product(maps, repeat=2):
            hits = sum(int(g0[m] == x[0]) + int(g1[m] == x[1]) for m, x in zip(encoder, inputs))
            best, count = max(best, F(hits, 8)), count + 1
    return best, count


# --- tests --------------------------------------------------------------------------------


@pytest.mark.parametrize("n", SIZES)
def test_enumeration_count_uniqueness_balance_and_hash(n):
    rows = cached_labelings(n)
    assert len(rows) == math.factorial(n) // math.factorial(n // 4) ** 4
    assert len(np.unique(rows, axis=0)) == len(rows)
    assert all(np.all((rows == label).sum(1) == n // 4) for label in range(4))
    assert hashlib.sha256(rows.tobytes()).hexdigest() == DECLARED_HASHES["enumeration"][n]


def _direct_vectors(n: int, encoding: str) -> np.ndarray:
    """b_k written directly from theta_k = 2 pi k / n."""
    theta = 2 * np.pi * np.arange(n) / n
    if encoding == "reference":
        return np.stack((np.sin(theta) * np.cos(theta), np.sin(theta) ** 2, np.cos(theta)), 1)
    return np.stack((np.cos(theta), np.sin(theta), np.zeros(n)), 1)


def _harmonic_state_vectors(n: int) -> np.ndarray:
    """Bloch vectors of harmonic_state.harmonic_qubit amplitudes."""
    amps = np.array([harmonic_state.harmonic_qubit(k, n).amplitudes for k in range(n)])
    cross = amps[:, 0].conj() * amps[:, 1]
    return np.stack((2 * cross.real, 2 * cross.imag, np.abs(amps[:, 0]) ** 2 - np.abs(amps[:, 1]) ** 2), 1)


def _norm_squared(row, d):
    return f_add(f_add(f_mul(row[0], row[0], d), f_mul(row[1], row[1], d)), f_mul(row[2], row[2], d))


@pytest.mark.parametrize("n,encoding", CASES)
def test_exact_states_match_formula(n, encoding):
    d = ROOT_OF[n]
    exact = np.array([[to_float(x, d) for x in row] for row in exact_vectors(n, encoding)])
    np.testing.assert_allclose(_direct_vectors(n, encoding), exact, rtol=0, atol=TOL)
    assert all(_norm_squared(row, d) == (1, 0) for row in exact_vectors(n, encoding))


@pytest.mark.parametrize("n", SIZES)
def test_reference_matches_harmonic_state(n):
    d = ROOT_OF[n]
    exact = np.array([[to_float(x, d) for x in row] for row in exact_vectors(n, "reference")])
    np.testing.assert_allclose(_harmonic_state_vectors(n), exact, rtol=0, atol=TOL)


def _amplitudes(n, encoding):
    if encoding == "reference":
        return np.array([harmonic_state.harmonic_qubit(k, n).amplitudes for k in range(n)])
    return np.array([(1.0, np.exp(2j * np.pi * k / n)) for k in range(n)]) / math.sqrt(2)


def _direct_helstrom(rows, n, encoding):
    """A1 route: Helstrom from density matrices, trace norm by singular values."""
    amps = _amplitudes(n, encoding)
    rhos = np.einsum("ki,kj->kij", amps, amps.conj()).reshape(n, 4)
    total = np.zeros(len(rows))
    for s in signs(rows):
        delta = ((2.0 / n) * s @ rhos).reshape(-1, 2, 2)
        total += 0.5 + np.linalg.svd(delta, compute_uv=False).sum(1) / 4
    return total / 2


@pytest.mark.parametrize("n,encoding", CASES)
def test_a1_formula_against_direct_helstrom(n, encoding):
    rows = cached_labelings(n)
    r, q = squared_norms(rows, n, encoding)
    root = math.sqrt(ROOT_OF[n])
    formula = 0.5 + (np.sqrt(r[0] + q[0] * root) + np.sqrt(r[1] + q[1] * root)) / (64 * n)
    deviation = float(np.abs(formula - _direct_helstrom(rows, n, encoding)).max())
    DEVIATIONS[f"a1_n{n}_{encoding}"] = deviation
    assert deviation <= TOL


def test_a2_classical_bound():
    best, strategies = classical_optimum()
    assert (best, strategies) == (F(3, 4), 256)


@pytest.mark.parametrize("n,encoding", CASES)
def test_a3_parallelogram_bounds_exactly(n, encoding):
    """|S_0 + S_1|, |S_0 - S_1| <= n for every labeling, exactly; P <= cos^2(pi/8)."""
    rows, d = cached_labelings(n), ROOT_OF[n]
    a, b = integer_arrays(n, encoding)
    s = signs(rows)
    for combined in (s[0] + s[1], s[0] - s[1]):
        assert set(np.unique(np.abs(combined))) <= {0, 2}
        sa, sb = combined @ a, combined @ b
        r = (sa * sa).sum(-1) + d * (sb * sb).sum(-1) - 256 * n * n
        assert np.all(sign_array(r, 2 * (sa * sb).sum(-1), d) <= 0)
    assert result(n, encoding)["qubit_bound_violations"] == 0


@pytest.mark.parametrize("n,encoding", CASES)
def test_a4_a5_a7_against_declared_table(n, encoding):
    got, claim = result(n, encoding), DECLARED[n, encoding]
    for key in ("P_min", "P_max", "P_mean"):
        assert abs(got[key] - claim[key]) <= TOL
    assert got["tally_vs_3_4"] == claim["tally"]
    assert got["max_exact"] == {"above": 0, "equal_labelings": claim["optimal"]}
    assert got["min_exact"]["below"] == 0 and got["min_exact"]["equal_labelings"] > 0
    assert got["optimum_sha256"] == DECLARED_HASHES["optimum"][n, encoding]


@pytest.mark.parametrize("n,encoding", CASES)
def test_a6_first_moment(n, encoding):
    d = ROOT_OF[n]
    vectors = exact_vectors(n, encoding)
    total = [vectors[0][i] for i in range(3)]
    for row in vectors[1:]:
        total = [f_add(t, x) for t, x in zip(total, row)]
    sq = _norm_squared(total, d)
    assert sq == ((F(n * n, 4) if encoding == "reference" else F(0)), 0)
    expected = (F(n * n) - sq[0]) / (n - 1)
    assert expected == DECLARED_MOMENTS[n, encoding]
    text = f"{expected}+0*sqrt({d})"
    assert result(n, encoding)["mean_squared_norm"] == [text, text]


def test_emit_audit_block(capsys):
    rows = [result(n, encoding) for n, encoding in CASES]
    best, strategies = classical_optimum()
    payload = {"classical_bound": str(best), "strategies": strategies, "cases": rows}
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    with capsys.disabled():
        print("\n=== HALE_Q3_AUD BEGIN ===")
        print(f"classical_bound={best} strategies={strategies}")
        for row in rows:
            print(json.dumps(row, sort_keys=True))
        print("A1_MAX_ABS_DEVIATION " + json.dumps(DEVIATIONS, sort_keys=True))
        print("TIMES " + json.dumps(TIMES, sort_keys=True))
        print(f"digest={hashlib.sha256(text.encode()).hexdigest()}")
        print("=== HALE_Q3_AUD END ===")
    assert len(rows) == 6
