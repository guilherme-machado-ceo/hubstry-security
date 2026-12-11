"""HALE-Q3-R1: tests of the balanced 2-to-1 QRAC evaluator (NumPy only).

Counts and an independent enumeration, the exact n = 4 checks, an independent
Helstrom route built from the frozen state formulas, invariances, negative
controls and a structured summary printed to the CI log on lines starting with
HALE_Q3_R1 (pytest capture is disabled only for that block).
"""

from fractions import Fraction as Q
from functools import lru_cache
import cmath
import hashlib
import importlib.metadata
import itertools
import json
import math
import os
from pathlib import Path
import platform
import time

import numpy as np
import pytest

from quantum import harmonic_state
from quantum import minimax_discrimination as minimax
from quantum import qrac_balanced as qrac

TOLERANCE = 1e-12
SIZES = (4, 8, 12)
ENCODINGS = ("reference", "equatorial")
CASES = [(n, encoding) for n in SIZES for encoding in ENCODINGS]
EXPECTED_COUNTS = {4: 24, 8: 2520, 12: 369600}
CHUNK = 3000
ROOT = Path(__file__).resolve().parents[1]
SOURCES = ("quantum/qrac_balanced.py", "quantum/minimax_discrimination.py",
           "quantum/harmonic_state.py", "tests/test_qrac_balanced.py")
N4_REFERENCE = ((0, 0, 1), (0, 1, 0), (0, 0, -1), (0, 1, 0))  # theta = 0, pi/2, pi, 3 pi/2


# --- independent implementations -------------------------------------------------------


def _next_permutation(sequence):
    """Knuth's Algorithm L: next lexicographic multiset permutation, in place."""
    i = len(sequence) - 2
    while i >= 0 and sequence[i] >= sequence[i + 1]:
        i -= 1
    if i < 0:
        return False
    j = len(sequence) - 1
    while sequence[j] <= sequence[i]:
        j -= 1
    sequence[i], sequence[j] = sequence[j], sequence[i]
    sequence[i + 1:] = sequence[:i:-1]
    return True


@lru_cache(maxsize=None)
def _independent_labelings(n):
    sequence = [label for label in range(4) for _ in range(n // 4)]
    rows = [tuple(sequence)]
    while _next_permutation(sequence):
        rows.append(tuple(sequence))
    return np.array(rows, dtype=np.uint8)


def _amplitudes(n, encoding):
    """Frozen state formulas, independent of the Bloch-vector code path."""
    if encoding == "reference":
        return np.array([harmonic_state.harmonic_qubit(k, n).amplitudes for k in range(n)])
    return np.array([(1.0, cmath.exp(2j * math.pi * k / n)) for k in range(n)]) / math.sqrt(2)


def _helstrom_values(labelings, amplitudes):
    """Independent route: P = mean_j [1/2 + ||rho_j^0 - rho_j^1||_1 / 4] from 2x2 eigenvalues."""
    n = labelings.shape[1]
    rhos = np.einsum("ki,kj->kij", amplitudes, amplitudes.conj()).reshape(n, 4)
    total = np.zeros(len(labelings))
    for shift in (1, 0):  # first bit, then second bit of the label index
        weights = np.where((labelings >> shift) & 1, -2.0 / n, 2.0 / n)
        difference = (weights @ rhos).reshape(-1, 2, 2)
        total += 0.5 + np.abs(np.linalg.eigvalsh(difference)).sum(axis=1) / 4
    return total / 2


def _reused_vectors(n, encoding):
    return minimax.bloch_vectors(n) if encoding == "reference" else minimax.equatorial_bloch_vectors(n)


def _route_values(case, table):
    n, encoding = case
    labelings = qrac.balanced_labelings(n)
    exact = np.array([record["P"] for record in table["records"]])[table["inverse"]]
    return {"evaluator": qrac.success_probabilities(labelings, _reused_vectors(n, encoding)),
            "exact": exact, "helstrom": _helstrom_values(labelings, _amplitudes(n, encoding))}


def _section(report, n, encoding):
    return report["results"]["sizes"][str(n)]["encodings"][encoding]


def _assert_same(values, reference):
    np.testing.assert_allclose(values, reference, rtol=0, atol=TOLERANCE)


@pytest.fixture(scope="module")
def report():
    """Module summary (results, digest, hashes, evaluator checks, wall times), computed once."""
    return qrac.summary()


@pytest.fixture(scope="module")
def tables():
    return {case: qrac.exact_table(qrac.balanced_labelings(case[0]), *case) for case in CASES}


@pytest.fixture(scope="module")
def routes(tables):
    """Per-labeling P from the NumPy evaluator, the exact layer and the Helstrom route."""
    start = time.perf_counter()
    values = {case: _route_values(case, tables[case]) for case in CASES}
    return {"values": values, "seconds": time.perf_counter() - start}


# --- enumeration and coordinates --------------------------------------------------------


@pytest.mark.parametrize("n", SIZES)
def test_counts_and_independent_enumeration(n):
    m = n // 4
    binomials = math.comb(n, m) * math.comb(3 * m, m) * math.comb(2 * m, m)
    assert qrac.balanced_count(n) == EXPECTED_COUNTS[n] == binomials
    labelings = qrac.balanced_labelings(n)
    assert labelings.shape == (EXPECTED_COUNTS[n], n)
    assert np.array_equal(labelings, _independent_labelings(n))


@pytest.mark.parametrize("n", SIZES)
def test_every_labeling_is_balanced_and_distinct(n):
    labelings = qrac.balanced_labelings(n)
    per_label = np.stack([(labelings == label).sum(axis=1) for label in range(4)])
    assert np.all(per_label == n // 4)
    assert len(np.unique(labelings, axis=0)) == len(labelings)


@pytest.mark.parametrize("n,encoding", CASES)
def test_exact_vectors_match_the_reused_float_vectors(n, encoding):
    exact = qrac.exact_bloch_vectors(n, encoding)
    reused = _reused_vectors(n, encoding)
    assert np.array_equal(qrac.float_vectors(n, encoding), reused)
    as_float = np.array([[float(x) for x in vector] for vector in exact])
    np.testing.assert_allclose(as_float, reused, rtol=0, atol=1e-14)
    assert all(x * x + y * y + z * z == qrac.Surd(1) for x, y, z in exact)


def test_surd_arithmetic_and_square_roots():
    surd = qrac.Surd
    root3 = surd(0, 1, 3)
    assert root3 * root3 == surd(3)
    assert (surd(1) + root3) * (surd(1) - root3) == surd(-2)
    roots = {surd(4, 2, 3): surd(1, 1, 3), surd(7, -4, 3): surd(2, -1, 3), surd(8): surd(0, 2, 2),
             surd(Q(1, 2)): surd(0, Q(1, 2), 2), surd(3): surd(0, 1, 3), surd(Q(9, 4)): surd(Q(3, 2))}
    assert all(qrac.exact_sqrt(value) == root for value, root in roots.items())
    assert [qrac.exact_sqrt(value) for value in (surd(6), surd(-1), surd(2, 1, 3))] == [None] * 3
    assert [surd(1, -1, 2).sign(), surd(-1, 1, 2).sign(), surd(3, -2, 2).sign()] == [-1, 1, 1]
    assert (str(qrac.QUBIT_VALUE), str(surd(7, -4, 3))) == ("1/2+1/4*sqrt(2)", "7-4*sqrt(3)")
    with pytest.raises(ValueError):
        surd(0, 1, 2) + root3


def test_exact_comparison_of_square_root_sums():
    surd, compare = qrac.Surd, qrac.compare_probabilities
    assert compare((surd(1), surd(9)), (surd(4), surd(4))) == 0  # 1 + 3 = 2 + 2
    assert compare((surd(2), surd(2)), (surd(1), surd(4))) == -1  # 2 sqrt(2) < 3
    assert compare((surd(1), surd(4)), (surd(2), surd(2))) == 1
    assert compare((surd(4, 2, 3), surd(0)), (surd(3), surd(1))) == 0  # 1 + sqrt(3) on both sides
    signs = [qrac.compare_with_classical((surd(a), surd(b)), 4) for a, b in ((8, 8), (4, 4), (0, 8))]
    assert signs == [1, 0, -1]


# --- exact n = 4 results and the classical bound -----------------------------------------


def _exact_n4_value(row):
    """P of one n = 4 labeling in exact integers: S_j = sum_k (-1)^(x_kj) b_k."""
    value = Q(1, 2)
    for shift in (1, 0):
        signs = [1 - 2 * ((int(label) >> shift) & 1) for label in row]
        s = [sum(sign * b[i] for sign, b in zip(signs, N4_REFERENCE)) for i in range(3)]
        squared = sum(x * x for x in s)
        assert math.isqrt(squared) ** 2 == squared
        value += Q(math.isqrt(squared), 16)
    return value


def test_n4_reference_is_three_quarters_for_every_labeling():
    """DERIVED: S_j = (0, s_1 + s_3, s_0 - s_2) with two plus signs has |S_j| = 2, so P = 3/4."""
    assert [tuple(qrac.Surd(x) for x in b) for b in N4_REFERENCE] == qrac.exact_bloch_vectors(4)
    assert {_exact_n4_value(row) for row in qrac.balanced_labelings(4)} == {Q(3, 4)}
    patterns = [s for s in itertools.product((1, -1), repeat=4) if sum(s) == 0]
    assert len(patterns) == 6
    assert {(s1 + s3) ** 2 + (s0 - s2) ** 2 for s0, s1, s2, s3 in patterns} == {4}


def test_n4_reference_exact_layer(report):
    exact = _section(report, 4, "reference")["exact"]
    assert exact["classes"] == [["4", "4", 24, 0, "3/4"]]
    assert exact["versus_classical"] == {"above": 0, "equal": 24, "below": 0}
    assert (exact["optimum"]["count"], exact["mean_squared_norms"]) == (24, ["4", "4"])


def test_n4_equatorial_control_reaches_the_qubit_value(report):
    """DERIVED control: opposite states need complementary labels; 8 of 24 reach 1/2 + sqrt(2)/4."""
    exact = _section(report, 4, "equatorial")["exact"]
    assert exact["classes"] == [["0", "8", 16, -1, "1/2+1/8*sqrt(2)"], ["8", "8", 8, 1, "1/2+1/4*sqrt(2)"]]
    assert (exact["levels"], exact["optimum"]["count"]) == ([[1], [0]], 8)
    assert (exact["quadrant"]["binary"]["level"], exact["quadrant"]["gray"]["level"]) == (1, 0)


def _majority_hits(encoder, inputs):
    """Correct guesses (out of 8) when Bob answers each bit by majority given the message."""
    hits = 0
    for j, message in itertools.product((0, 1), repeat=2):
        bits = [x[j] for x, f in zip(inputs, encoder) if f == message]
        hits += max(bits.count(0), bits.count(1))
    return hits


def test_classical_bound_two_routes():
    assert qrac.classical_bound() == Q(3, 4)
    inputs = list(itertools.product((0, 1), repeat=2))
    best = max(_majority_hits(encoder, inputs) for encoder in itertools.product((0, 1), repeat=4))
    assert Q(best, 8) == Q(3, 4)


# --- independent route, bounds and invariances --------------------------------------------


@pytest.mark.parametrize("n,encoding", CASES)
def test_three_routes_agree_on_every_labeling(routes, n, encoding):
    values = routes["values"][n, encoding]
    _assert_same(values["helstrom"], values["evaluator"])
    _assert_same(values["exact"], values["evaluator"])


def test_values_stay_between_one_half_and_the_qubit_bound(routes):
    """|S_0| + |S_1| <= sqrt(2) n gives P <= 1/2 + sqrt(2)/4, the known 2-to-1 qubit optimum."""
    upper = float(qrac.QUBIT_VALUE)
    for values in routes["values"].values():
        assert values["evaluator"].min() >= 0.5 - TOLERANCE
        assert values["evaluator"].max() <= upper + TOLERANCE


def _label_symmetries():
    """The 8 relabelings that keep P: flips of either bit, with or without swapping the bits."""
    identity, swap = np.arange(4, dtype=np.uint8), np.array([0, 2, 1, 3], dtype=np.uint8)
    return [np.bitwise_xor(base, np.uint8(mask)) for base in (identity, swap) for mask in range(4)]


@pytest.mark.parametrize("n,encoding", CASES)
def test_label_symmetries_preserve_every_value(routes, n, encoding):
    relabelings = _label_symmetries()
    assert len({relabel.tobytes() for relabel in relabelings}) == 8
    labelings, vectors = qrac.balanced_labelings(n), _reused_vectors(n, encoding)
    for relabel in relabelings:
        values = qrac.success_probabilities(relabel[labelings], vectors)
        _assert_same(values, routes["values"][n, encoding]["evaluator"])


def test_negative_control_other_relabelings_change_values():
    """Exchanging only labels 00 and 01 is not a symmetry: equatorial n = 4 values change."""
    exchange = np.array([1, 0, 2, 3], dtype=np.uint8)
    assert exchange.tobytes() not in {relabel.tobytes() for relabel in _label_symmetries()}
    labelings, vectors = qrac.balanced_labelings(4), minimax.equatorial_bloch_vectors(4)
    change = qrac.success_probabilities(exchange[labelings], vectors) - qrac.success_probabilities(
        labelings, vectors)
    assert np.abs(change).max() > 0.1


def _rotation(axis, angle):
    """Rodrigues rotation matrix about `axis`."""
    x, y, z = np.asarray(axis, dtype=float) / np.linalg.norm(axis)
    cross = np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]])
    return np.eye(3) + math.sin(angle) * cross + (1 - math.cos(angle)) * (cross @ cross)


@pytest.mark.parametrize("n,encoding", CASES)
def test_global_rotation_preserves_every_value(routes, n, encoding):
    rotation = _rotation((1.0, 2.0, 3.0), 0.7)
    np.testing.assert_allclose(rotation @ rotation.T, np.eye(3), rtol=0, atol=1e-14)
    rotated = _reused_vectors(n, encoding) @ rotation.T
    values = qrac.success_probabilities(qrac.balanced_labelings(n), rotated)
    _assert_same(values, routes["values"][n, encoding]["evaluator"])


def _state_symmetries(n, encoding):
    """Pairs (pi, R) with b_pi(k) = R b_k for every state k."""
    k = np.arange(n)
    if encoding == "reference":  # theta -> -theta and theta -> theta + pi
        return [((-k) % n, np.diag([-1.0, 1.0, 1.0])), ((k + n // 2) % n, np.diag([1.0, 1.0, -1.0]))]
    turn = 2 * math.pi / n  # rotation about Z by one step, and theta -> -theta
    rz = np.array([[math.cos(turn), -math.sin(turn), 0.0], [math.sin(turn), math.cos(turn), 0.0],
                   [0.0, 0.0, 1.0]])
    return [((k + 1) % n, rz), ((-k) % n, np.diag([1.0, -1.0, 1.0]))]


@pytest.mark.parametrize("n,encoding", CASES)
def test_state_symmetries_preserve_every_value(routes, n, encoding):
    vectors, labelings = _reused_vectors(n, encoding), qrac.balanced_labelings(n)
    for permutation, rotation in _state_symmetries(n, encoding):
        np.testing.assert_allclose(vectors[permutation], vectors @ rotation.T, rtol=0, atol=1e-12)
        moved = labelings[:, np.argsort(permutation)]  # x'_pi(k) = x_k
        _assert_same(qrac.success_probabilities(moved, vectors), routes["values"][n, encoding]["evaluator"])


# --- exact layer against floats ----------------------------------------------------------


@pytest.mark.parametrize("n,encoding", CASES)
def test_exact_first_moment_identity(report, n, encoding):
    """DERIVED: balanced signs have E[s_k s_l] = -1/(n-1), so E|S_j|^2 = (n^2 - |sum b_k|^2)/(n-1)."""
    vectors = qrac.exact_bloch_vectors(n, encoding)
    total = [sum((vector[i] for vector in vectors), qrac.Surd(0)) for i in range(3)]
    expected = (qrac.Surd(n * n) - sum((t * t for t in total), qrac.Surd(0))) / (n - 1)
    assert _section(report, n, encoding)["exact"]["mean_squared_norms"] == [str(expected)] * 2


def _assert_order_consistent(first, second):
    sign = qrac.compare_probabilities(first["norms"], second["norms"])
    difference = first["P"] - second["P"]
    if sign == 0:
        assert abs(difference) <= 1e-14
    elif abs(difference) > 1e-9:
        assert sign * difference > 0


@pytest.mark.parametrize("n,encoding", CASES)
def test_exact_order_agrees_with_floats(tables, n, encoding):
    records, levels = tables[n, encoding]["records"], tables[n, encoding]["levels"]
    for first, second in zip(records, records[1:]):
        _assert_order_consistent(first, second)
    heads = [records[level[0]]["norms"] for level in levels]
    assert all(qrac.compare_probabilities(a, b) == 1 for a, b in zip(heads, heads[1:]))
    assert all(qrac.compare_probabilities(records[i]["norms"], heads[position]) == 0
               for position, level in enumerate(levels) for i in level)


@pytest.mark.parametrize("n,encoding", CASES)
def test_exact_values_agree_with_float_values(tables, n, encoding):
    for record in tables[n, encoding]["records"]:
        if record["P_exact"] is not None:
            assert abs(float(record["P_exact"]) - record["P"]) <= 1e-14
        roots = [qrac.exact_sqrt(norm) for norm in record["norms"]]
        assert all(root is None or root * root == norm for root, norm in zip(roots, record["norms"]))


@pytest.mark.parametrize("n,encoding", CASES)
def test_sign_against_three_quarters_matches_floats(report, n, encoding):
    section = _section(report, n, encoding)
    tally = {"above": 0, "equal": 0, "below": 0}
    for row, value in zip(section["exact"]["classes"], section["float"]["class_P"]):
        tally[{1: "above", 0: "equal", -1: "below"}[row[3]]] += row[2]
        assert abs(value - 0.75) <= 1e-14 if row[3] == 0 else row[3] * (value - 0.75) > 0
    assert tally == section["exact"]["versus_classical"]
    assert sum(tally.values()) == EXPECTED_COUNTS[n]


@pytest.mark.parametrize("n,encoding", CASES)
def test_optimum_matches_the_float_evaluator(report, routes, n, encoding):
    optimum = _section(report, n, encoding)["exact"]["optimum"]
    values = routes["values"][n, encoding]["evaluator"]
    chosen = qrac.balanced_labelings(n)[values >= values.max() - qrac.OPTIMUM_TOLERANCE]
    assert len(chosen) == optimum["count"]
    assert hashlib.sha256(chosen.tobytes()).hexdigest() == optimum["sha256"]
    assert [qrac.format_labeling(row) for row in chosen[:qrac.FIRST_OPTIMA]] == optimum["first"]


# --- quadrant maps, determinism and the structured log summary ---------------------------


@pytest.mark.parametrize("n", SIZES)
def test_quadrant_labelings_are_balanced_and_follow_the_phase(n):
    balanced = sorted(label for label in range(4) for _ in range(n // 4))
    for order in itertools.permutations(range(4)):
        labeling = qrac.quadrant_labeling(n, order).tolist()
        assert sorted(labeling) == balanced
        assert [order.index(label) for label in labeling] == [4 * k // n for k in range(n)]


@pytest.mark.parametrize("n,encoding", CASES)
def test_quadrant_values_never_exceed_the_optimum(report, n, encoding):
    section = _section(report, n, encoding)
    floats, levels = section["float"]["quadrant"], section["exact"]["quadrant"]
    assert all(floats[name] <= section["float"]["P_max"] + TOLERANCE for name in floats)
    assert levels["best_of_24"]["level"] <= min(levels["binary"]["level"], levels["gray"]["level"])


def test_module_checks_and_determinism(report):
    checks = report["checks"].values()
    assert all(check["max_abs_difference"] <= TOLERANCE and check["same_optimal_set"] for check in checks)
    again = qrac.summary((4, 8))["results"]["sizes"]
    first = {n: report["results"]["sizes"][n] for n in ("4", "8")}
    assert qrac.canonical_json(again) == qrac.canonical_json(first)


def _source_hashes():
    """SHA-256 of each source with LF line endings, i.e. of the git blob bytes."""
    return {name: hashlib.sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for name in SOURCES}


def _provenance():
    event_file = Path(os.environ.get("GITHUB_EVENT_PATH") or os.devnull)
    event = json.loads(event_file.read_text(encoding="utf-8")) if event_file.is_file() else {}
    names = ("GITHUB_SHA", "GITHUB_REF", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "GITHUB_JOB")
    record = {name: os.environ.get(name) for name in names}
    record.update(pull_request_head_sha=event.get("pull_request", {}).get("head", {}).get("sha"),
                  python=platform.python_version(), platform=platform.platform(), numpy=np.__version__,
                  pytest=importlib.metadata.version("pytest"), source_sha256=_source_hashes())
    return record


def _row(n, encoding, section):
    exact, floats = section["exact"], section["float"]
    fields = {"n": n, "encoding": encoding, "count": exact["count"], "classes": len(exact["classes"]),
              "levels": len(exact["levels"]), "P_min": floats["P_min"], "P_max": floats["P_max"],
              "P_mean": floats["P_mean"], **exact["versus_classical"],
              "optimal_labelings": exact["optimum"]["count"]}
    fields.update({f"quadrant_{name}": floats["quadrant"][name] for name in ("binary", "gray", "best_of_24")})
    return " ".join(f"{key}={value}" for key, value in fields.items())


def _verification(report, routes):
    deviations = {f"n{n}_{encoding}": {route: float(np.max(np.abs(values[route] - values["evaluator"])))
                                       for route in ("exact", "helstrom")}
                  for (n, encoding), values in routes["values"].items()}
    enumeration = {str(n): bool(np.array_equal(qrac.balanced_labelings(n), _independent_labelings(n)))
                   for n in SIZES}
    return {"max_abs_vs_evaluator": deviations, "module_checks": report["checks"],
            "independent_enumeration": enumeration}


def test_emit_structured_summary(report, routes, capsys):
    """Print the HALE_Q3_R1 block: provenance, rows, chunked digest, hashes, checks and times."""
    text = qrac.canonical_json(report["digest"])
    assert qrac.sha256_text(text) == report["digest_sha256"]
    chunks = [text[start:start + CHUNK] for start in range(0, len(text), CHUNK)]
    rows = [_row(n, encoding, _section(report, n, encoding)) for n, encoding in CASES]
    lines = ["", f"HALE_Q3_R1 BEGIN schema={qrac.SCHEMA}",
             "HALE_Q3_R1 PROVENANCE " + qrac.canonical_json(_provenance()),
             *(f"HALE_Q3_R1 ROW {row}" for row in rows),
             *(f"HALE_Q3_R1 DIGEST_CHUNK {i:04d}/{len(chunks):04d} {chunk}"
               for i, chunk in enumerate(chunks, 1)),
             f"HALE_Q3_R1 DIGEST_SHA256 {report['digest_sha256']} chars={len(text)}",
             f"HALE_Q3_R1 RESULTS_SHA256 {report['results_sha256']}",
             f"HALE_Q3_R1 EXACT_SHA256 {report['exact_sha256']}",
             "HALE_Q3_R1 VERIFICATION " + qrac.canonical_json(_verification(report, routes)),
             "HALE_Q3_R1 TIMING " + qrac.canonical_json({**report["seconds"], "test_routes": routes["seconds"]}),
             "HALE_Q3_R1 END"]
    with capsys.disabled():
        print("\n".join(lines), flush=True)
