"""HALE-Q3-R1: deterministic evaluator of the balanced 2-to-1 QRAC on HALE-Q states.

Scenario (communication only): one qubit, no entanglement, no side channel and no
shared randomness. Alice holds two uniform bits x = (x_0, x_1). A balanced
labeling gives each label 00, 01, 10, 11 to exactly n/4 of the n states; Alice
sends a uniformly chosen state carrying her label, so each state is sent with
probability 1/n. Bob learns one uniformly chosen bit j with the optimal
(Helstrom) binary measurement:

    P = 1/2 + (|S_0| + |S_1|) / (4n),    S_j = sum_k (-1)^(x_kj) b_k,

with b_k from minimax_discrimination.bloch_vectors(n) (reference encoding) or
equatorial_bloch_vectors(n) (control). One classical bit, even with shared
randomness, gives at most 3/4 (classical_bound).

Two layers are kept apart:
  exact  integers, fractions, Q(sqrt 2) and Q(sqrt 3): counts, |S_j|^2, classes
         of labelings, exact order and ties of P, the optimum, quadrant ranks,
         the sign of P - 3/4 and P itself when it lies in such a field;
  float  P values (square roots) from the exact |S_j|^2 by correctly rounded
         IEEE operations; the NumPy evaluator on the reused float vectors is
         compared with them.
`python -m quantum.qrac_balanced` prints the digest and the hashes.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from fractions import Fraction
from functools import cmp_to_key, lru_cache
import hashlib
import itertools
import json
import math
import time

import numpy as np

from .minimax_discrimination import bloch_vectors, equatorial_bloch_vectors

SCHEMA = "hale-q3-r1/1"
FORMULA = "P=1/2+(|S_0|+|S_1|)/(4n);S_j=sum_k(-1)^(x_kj)*b_k"
LABELS = ("00", "01", "10", "11")
SIZES = (4, 8, 12)
ENCODINGS = ("reference", "equatorial")
QUADRANT_ORDERS = {"binary": (0, 1, 2, 3), "gray": (0, 1, 3, 2)}
CLUSTER_GAP = 1e-9  # float gaps above this order classes; closer classes are compared exactly
OPTIMUM_TOLERANCE = 1e-12  # float selection of the optimum, compared with the exact one
HISTOGRAM_BINS = 400  # bins of width 1/400 for P in [1/2, 1]
FIRST_OPTIMA = 8
TOP_LEVELS = 5
MEMBERS_SHOWN = 12
_BITS = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=np.int8)  # _BITS[label, j] = x_j
_VERSUS = {1: "above", 0: "equal", -1: "below"}


@dataclass(frozen=True)
class Surd:
    """Exact a + b sqrt(d) with rational a, b; d is 2 or 3, and d = 1 exactly when b = 0."""

    a: Fraction
    b: Fraction = Fraction(0)
    d: int = 1

    def __post_init__(self):
        b = Fraction(self.b)
        d = self.d if b else 1
        if d not in (1, 2, 3):
            raise ValueError("only sqrt(2) and sqrt(3) are supported")
        if b and d == 1:
            raise ValueError("a nonzero irrational part needs d = 2 or d = 3")
        object.__setattr__(self, "a", Fraction(self.a))
        object.__setattr__(self, "b", b)
        object.__setattr__(self, "d", d)

    def _root(self, other: Surd) -> int:
        roots = {self.d, other.d} - {1}
        if len(roots) > 1:
            raise ValueError("cannot combine sqrt(2) and sqrt(3)")
        return roots.pop() if roots else 1

    def __add__(self, other):
        other = as_surd(other)
        return Surd(self.a + other.a, self.b + other.b, self._root(other))

    __radd__ = __add__

    def __neg__(self):
        return Surd(-self.a, -self.b, self.d)

    def __sub__(self, other):
        return self + -as_surd(other)

    def __rsub__(self, other):
        return as_surd(other) - self

    def __mul__(self, other):
        other = as_surd(other)
        d = self._root(other)
        return Surd(self.a * other.a + d * self.b * other.b, self.a * other.b + self.b * other.a, d)

    __rmul__ = __mul__

    def __truediv__(self, divisor):
        divisor = Fraction(divisor)
        return Surd(self.a / divisor, self.b / divisor, self.d)

    def __float__(self):
        return float(self.a) + float(self.b) * math.sqrt(self.d)

    def sign(self) -> int:
        """Exact sign: -1, 0 or 1."""
        sa, sb = _sign(self.a), _sign(self.b)
        if sa * sb >= 0:
            return sa or sb
        return sa if self.a * self.a > self.d * self.b * self.b else sb

    def __str__(self):
        if not self.b:
            return str(self.a)
        root = f"{self.b}*sqrt({self.d})"
        if not self.a:
            return root
        return f"{self.a}{'' if self.b < 0 else '+'}{root}"


def as_surd(value) -> Surd:
    """Integers and fractions as exact surds."""
    return value if isinstance(value, Surd) else Surd(Fraction(value))


def _sign(value: Fraction) -> int:
    return (value > 0) - (value < 0)


def _text(value) -> str | None:
    return None if value is None else str(value)


QUBIT_VALUE = Surd(Fraction(1, 2), Fraction(1, 4), 2)  # 1/2 + sqrt(2)/4 = cos^2(pi/8)


# --- exact square roots and comparisons -------------------------------------------------


def _rational_sqrt(value: Fraction) -> Fraction | None:
    if value < 0:
        return None
    num, den = math.isqrt(value.numerator), math.isqrt(value.denominator)
    if num * num != value.numerator or den * den != value.denominator:
        return None
    return Fraction(num, den)


def _signed(value: Fraction | None, sign: int) -> Fraction | None:
    return None if value is None else sign * value


def _rational_candidates(a: Fraction) -> list[tuple]:
    """Roots of a rational a: p, or q sqrt(2), or q sqrt(3)."""
    return [(_rational_sqrt(a), Fraction(0), 1), (Fraction(0), _rational_sqrt(a / 2), 2),
            (Fraction(0), _rational_sqrt(a / 3), 3)]


def _irrational_candidates(value: Surd) -> list[tuple]:
    """Roots p + q sqrt(d) of a + b sqrt(d): p^2 and d q^2 solve t^2 - a t + d b^2 / 4 = 0."""
    disc = _rational_sqrt(value.a * value.a - value.d * value.b * value.b)
    if disc is None:
        return []
    sign = _sign(value.b)
    return [(_rational_sqrt(p2), _signed(_rational_sqrt((value.a - p2) / value.d), sign), value.d)
            for p2 in ((value.a + disc) / 2, (value.a - disc) / 2)]


def _sqrt_candidates(value: Surd) -> list[tuple]:
    """Triples (p, q, e) with p + q sqrt(e) a possible root: p^2 + e q^2 = a, 2pq = b."""
    return _irrational_candidates(value) if value.b else _rational_candidates(value.a)


def exact_sqrt(value: Surd) -> Surd | None:
    """Principal square root inside Q, Q(sqrt 2) or Q(sqrt 3); None when it is not there."""
    if value.sign() < 0:
        return None
    for p, q, e in _sqrt_candidates(value):
        if p is None or q is None:
            continue
        root = Surd(p, q, e)
        root = -root if root.sign() < 0 else root
        if root * root == value:
            return root
    return None


def _root_term_sign(w: Surd, k: Surd, u: Surd) -> int:
    """Exact sign of w + k sqrt(u), for u >= 0."""
    sw, sk = w.sign(), k.sign() * (u.sign() != 0)
    if sw * sk >= 0:
        return sw or sk
    return sw * (w * w - k * k * u).sign()


def compare_probabilities(first: tuple[Surd, Surd], second: tuple[Surd, Surd]) -> int:
    """Exact sign of P(first) - P(second) for pairs of squared norms (N_0, N_1).

    With X = sqrt(A_0) + sqrt(A_1) and Y = sqrt(B_0) + sqrt(B_1), sign(X - Y) is the
    sign of X^2 - Y^2 = c + 2 sqrt(u) - 2 sqrt(v), c = A_0 + A_1 - B_0 - B_1,
    u = A_0 A_1, v = B_0 B_1, resolved by squaring with explicit sign checks.
    """
    (a0, a1), (b0, b1) = first, second
    c, u, v = a0 + a1 - b0 - b1, a0 * a1, b0 * b1
    if _root_term_sign(c, Surd(2), u) < 0:
        return -1
    return _root_term_sign(c * c + 4 * u - 4 * v, 4 * c, u)


def compare_with_classical(norms: tuple[Surd, Surd], n: int) -> int:
    """Exact sign of P - 3/4; P = 3/4 exactly when sqrt(N_0) + sqrt(N_1) = n."""
    half = Surd(Fraction(n * n, 4))
    return compare_probabilities(norms, (half, half))


# --- exact and reused coordinates --------------------------------------------------------

_COS_FIRST_QUADRANT = {0: Surd(1), 30: Surd(0, Fraction(1, 2), 3), 45: Surd(0, Fraction(1, 2), 2),
                       60: Surd(Fraction(1, 2)), 90: Surd(0)}


def exact_cos(degrees: int) -> Surd:
    """cos of a whole number of degrees that is a multiple of 30 or 45, exactly."""
    t = degrees % 360
    t = 360 - t if t > 180 else t
    if t > 90:
        return -exact_cos(180 - t)
    if t not in _COS_FIRST_QUADRANT:
        raise ValueError("the angle must be a multiple of 30 or 45 degrees")
    return _COS_FIRST_QUADRANT[t]


def exact_sin(degrees: int) -> Surd:
    return exact_cos(90 - degrees)


def _degrees(k: int, n: int) -> int:
    if (360 * k) % n:
        raise ValueError("2 pi k / n must be a whole number of degrees")
    return 360 * k // n


def _check_encoding(encoding: str) -> None:
    if encoding not in ENCODINGS:
        raise ValueError(f"encoding must be one of {ENCODINGS}")


def exact_bloch_vectors(n: int, encoding: str = "reference") -> list[tuple[Surd, Surd, Surd]]:
    """Exact Bloch vectors (X, Y, Z), with the formulas of the reused float functions."""
    _check_encoding(encoding)
    vectors = []
    for k in range(n):
        c, s = exact_cos(_degrees(k, n)), exact_sin(_degrees(k, n))
        vectors.append((s * c, s * s, c) if encoding == "reference" else (c, s, Surd(0)))
    return vectors


def float_vectors(n: int, encoding: str = "reference") -> np.ndarray:
    """The reused float vectors: bloch_vectors(n) or equatorial_bloch_vectors(n)."""
    _check_encoding(encoding)
    return bloch_vectors(n) if encoding == "reference" else equatorial_bloch_vectors(n)


def _common_root(values: list[Surd]) -> int:
    roots = {value.d for value in values} - {1}
    if len(roots) > 1:
        raise ValueError("the coordinates mix sqrt(2) and sqrt(3)")
    return roots.pop() if roots else 1


def _scaled(values: list[Fraction], m: int, n: int) -> np.ndarray:
    """Rational coordinates times m as an integer (n, 3) array."""
    return np.array([int(value * m) for value in values], dtype=np.int64).reshape(n, 3)


def integer_coordinates(vectors) -> tuple[np.ndarray, np.ndarray, int, int]:
    """Write exact vectors as (A + B sqrt d) / m with integer (n, 3) arrays A and B."""
    values = list(itertools.chain.from_iterable(vectors))
    rational, irrational = [value.a for value in values], [value.b for value in values]
    m = math.lcm(*(value.denominator for value in rational + irrational))
    return _scaled(rational, m, len(vectors)), _scaled(irrational, m, len(vectors)), _common_root(values), m


# --- balanced labelings ------------------------------------------------------------------


def _check_size(n: int) -> None:
    if isinstance(n, bool) or not isinstance(n, int):
        raise ValueError("n must be an integer")
    if n < 4 or n % 4:
        raise ValueError("n must be a positive multiple of 4")


def balanced_count(n: int) -> int:
    """Number of balanced labelings, n! / ((n/4)!)^4."""
    _check_size(n)
    return math.factorial(n) // math.factorial(n // 4) ** 4


def _placements(free: tuple[int, ...], label: int, size: int):
    """Yield {position: label} for the free positions, `size` of each label from `label` to 3."""
    if label == 3:
        yield dict.fromkeys(free, 3)
        return
    for chosen in itertools.combinations(free, size):
        rest = tuple(position for position in free if position not in chosen)
        for placement in _placements(rest, label + 1, size):
            placement.update(dict.fromkeys(chosen, label))
            yield placement


def enumerate_balanced(n: int) -> np.ndarray:
    """All balanced labelings as (count, n) uint8 label indices, rows in lexicographic order."""
    _check_size(n)
    labelings = np.array([[placement[k] for k in range(n)]
                          for placement in _placements(tuple(range(n)), 0, n // 4)], dtype=np.uint8)
    return labelings[np.lexsort(labelings.T[::-1])]


@lru_cache(maxsize=None)
def balanced_labelings(n: int) -> np.ndarray:
    """Cached, read-only enumerate_balanced(n)."""
    labelings = enumerate_balanced(n)
    labelings.flags.writeable = False
    return labelings


def quadrant_labeling(n: int, order: tuple[int, ...] = (0, 1, 2, 3)) -> np.ndarray:
    """State k (theta_k = 2 pi k / n) gets label order[q], with quadrant q = floor(4k / n)."""
    _check_size(n)
    return np.array([order[(4 * k) // n] for k in range(n)], dtype=np.uint8)


def format_labeling(row) -> str:
    return ",".join(LABELS[int(label)] for label in row)


def bit_signs(labelings: np.ndarray) -> np.ndarray:
    """(2, count, n) int8 array of (-1)^(x_kj); j = 0 is the first bit of the label."""
    bits = _BITS[np.asarray(labelings, dtype=np.intp)]
    return np.moveaxis(1 - 2 * bits, -1, 0)


# --- evaluators --------------------------------------------------------------------------


def success_probabilities(labelings: np.ndarray, vectors: np.ndarray) -> np.ndarray:
    """Float evaluator: P = 1/2 + (|S_0| + |S_1|) / (4n) for each labeling."""
    labelings = np.atleast_2d(labelings)
    vectors = np.asarray(vectors, dtype=float)
    n = labelings.shape[1]
    if vectors.shape != (n, 3):
        raise ValueError("need one Bloch vector per labeled state")
    norms = np.linalg.norm(bit_signs(labelings) @ vectors, axis=-1)
    return 0.5 + (norms[0] + norms[1]) / (4 * n)


def exact_squared_norms(labelings: np.ndarray, coordinates) -> tuple[np.ndarray, np.ndarray]:
    """Exact m^2 |S_j|^2 = R_j + Q_j sqrt(d), as int64 arrays R and Q of shape (2, count)."""
    a, b, d, _ = coordinates
    signs = bit_signs(np.atleast_2d(labelings))
    sa, sb = signs @ a, signs @ b
    return (sa * sa).sum(axis=-1) + d * (sb * sb).sum(axis=-1), 2 * (sa * sb).sum(axis=-1)


def _class_keys(r: np.ndarray, q: np.ndarray) -> np.ndarray:
    """The unordered pair {(R_0, Q_0), (R_1, Q_1)} of each labeling as an ordered int64 row."""
    first = np.stack((r[0], q[0]), axis=1)
    second = np.stack((r[1], q[1]), axis=1)
    tie = (r[0] == r[1]) & (q[0] > q[1])
    swap = ((r[0] > r[1]) | tie)[:, None]
    return np.hstack((np.where(swap, second, first), np.where(swap, first, second)))


def _exact_probability(norms: tuple[Surd, Surd], n: int) -> Surd | None:
    roots = [exact_sqrt(norm) for norm in norms]
    if roots[0] is None or roots[1] is None:
        return None
    try:
        return Surd(Fraction(1, 2)) + (roots[0] + roots[1]) / (4 * n)
    except ValueError:  # one root in Q(sqrt 2), the other in Q(sqrt 3)
        return None


def _float_probability(key: list[int], n: int, field: tuple[int, int]) -> float:
    """P from the exact R + Q sqrt(d), by correctly rounded IEEE operations."""
    d, m = field
    root = math.sqrt(d)
    r0, q0, r1, q1 = key
    norms = math.sqrt(max(0.0, r0 + q0 * root)) + math.sqrt(max(0.0, r1 + q1 * root))
    return 0.5 + norms / (4 * n * m)


def _class_record(key: list[int], n: int, field: tuple[int, int]) -> dict:
    d, m = field
    norms = tuple(Surd(Fraction(key[i], m * m), Fraction(key[i + 1], m * m), d) for i in (0, 2))
    return {"norms": norms, "P_exact": _exact_probability(norms, n),
            "versus_classical": compare_with_classical(norms, n), "P": _float_probability(key, n, field)}


def _float_clusters(order: list[int], records: list[dict]) -> list[list[int]]:
    clusters = []
    for index in order:
        if clusters and records[clusters[-1][-1]]["P"] - records[index]["P"] <= CLUSTER_GAP:
            clusters[-1].append(index)
        else:
            clusters.append([index])
    return clusters


def _exact_ties(cluster: list[int], records: list[dict]) -> list[list[int]]:
    """Sort one float cluster exactly (descending P) and group exactly equal values."""
    def descending(i, j):
        return compare_probabilities(records[j]["norms"], records[i]["norms"])

    levels = []
    for index in sorted(cluster, key=cmp_to_key(descending)):
        if levels and descending(levels[-1][0], index) == 0:
            levels[-1].append(index)
        else:
            levels.append([index])
    return levels


def _levels(records: list[dict]) -> list[list[int]]:
    """Class indices grouped by exactly equal P, in exactly descending order of P.

    Floats order classes whose values differ by more than CLUSTER_GAP (rounding
    errors are far below it); classes closer than that are compared exactly.
    """
    order = sorted(range(len(records)), key=lambda index: (-records[index]["P"], index))
    levels = []
    for cluster in _float_clusters(order, records):
        levels.extend(_exact_ties(cluster, records))
    return levels


def exact_table(labelings: np.ndarray, n: int, encoding: str) -> dict:
    """Group labelings by the exact unordered pair {|S_0|^2, |S_1|^2} and order the classes.

    keys: int64 rows (R, Q, R', Q') with m^2 |S|^2 = R + Q sqrt(d); inverse: class of
    each labeling; counts; field (d, m); sums of R and Q per bit; records: exact
    norms, exact P when it lies in Q, Q(sqrt 2) or Q(sqrt 3), exact sign of P - 3/4
    and P as a correctly rounded float; levels: classes with exactly equal P, in
    exactly descending order; rank: level of each class.
    """
    coordinates = integer_coordinates(exact_bloch_vectors(n, encoding))
    r, q = exact_squared_norms(labelings, coordinates)
    keys, inverse, counts = np.unique(_class_keys(r, q), axis=0, return_inverse=True, return_counts=True)
    field = coordinates[2:]
    records = [_class_record(key, n, field) for key in keys.tolist()]
    levels = _levels(records)
    rank = {member: position for position, level in enumerate(levels) for member in level}
    return {"keys": keys, "inverse": inverse.reshape(-1), "counts": counts.tolist(), "field": field,
            "sums": (r.sum(axis=1).tolist(), q.sum(axis=1).tolist()), "records": records,
            "levels": levels, "rank": [rank[index] for index in range(len(records))]}


def classical_bound() -> Fraction:
    """Best 2-to-1 success with one classical bit, by exhaustive search (exact).

    Deterministic strategies are an encoder f: {0,1}^2 -> {0,1} and decoders
    g_0, g_1: {0,1} -> {0,1}. Shared or private randomness only mixes them, and the
    success is linear in the mixture, so the maximum is attained deterministically.
    """
    inputs = tuple(itertools.product((0, 1), repeat=2))
    decoders = tuple(itertools.product((0, 1), repeat=2))
    best = Fraction(0)
    for encoder in itertools.product((0, 1), repeat=4):
        for g0, g1 in itertools.product(decoders, repeat=2):
            hits = sum((g0[f] == x[0]) + (g1[f] == x[1]) for f, x in zip(encoder, inputs))
            best = max(best, Fraction(hits, 8))
    return best


# --- result sections ---------------------------------------------------------------------


def _class_row(record: dict, count: int) -> list:
    """[N_0, N_1, labelings, sign of P - 3/4, exact P or null]."""
    return [str(record["norms"][0]), str(record["norms"][1]), count, record["versus_classical"],
            _text(record["P_exact"])]


def _exact_section(labelings: np.ndarray, table: dict) -> dict:
    d, m = table["field"]
    records, counts, levels = table["records"], table["counts"], table["levels"]
    tally = dict.fromkeys(_VERSUS.values(), 0)
    for record, count in zip(records, counts):
        tally[_VERSUS[record["versus_classical"]]] += count
    scale = len(labelings) * m * m
    optimal = labelings[np.isin(table["inverse"], levels[0])]
    return {
        "coordinate_field": "Q" if d == 1 else f"Q(sqrt({d}))", "denominator": m, "count": len(labelings),
        "classes": [_class_row(record, count) for record, count in zip(records, counts)],
        "levels": levels, "level_counts": [sum(counts[i] for i in level) for level in levels],
        "versus_classical": tally,
        "mean_squared_norms": [str(Surd(Fraction(r, scale), Fraction(q, scale), d))
                               for r, q in zip(*table["sums"])],
        "optimum": {"classes": levels[0], "count": len(optimal),
                    "first": [format_labeling(row) for row in optimal[:FIRST_OPTIMA]],
                    "sha256": hashlib.sha256(optimal.tobytes()).hexdigest()},
    }


def _histogram(values: list[float], counts: list[int]) -> list[list]:
    """Sparse [lower edge, labelings] bins of width 1/HISTOGRAM_BINS, half open."""
    bins = {}
    for value, count in zip(values, counts):
        index = math.floor((value - 0.5) * HISTOGRAM_BINS)
        bins[index] = bins.get(index, 0) + count
    return [[0.5 + index / HISTOGRAM_BINS, bins[index]] for index in sorted(bins)]


def _float_section(table: dict) -> dict:
    values = [record["P"] for record in table["records"]]
    counts = table["counts"]
    grouped = [[values[i] for i in level] for level in table["levels"]]
    gaps = [min(upper) - max(lower) for upper, lower in zip(grouped, grouped[1:])]
    return {
        "class_P": values, "level_P": [max(group) for group in grouped],
        "level_spread": [max(group) - min(group) for group in grouped],
        "min_level_gap": min(gaps) if gaps else None,
        "P_min": min(values), "P_max": max(values),
        "P_mean": math.fsum(count * value for count, value in zip(counts, values)) / sum(counts),
        "histogram": _histogram(values, counts),
    }


def _classes_of(labelings: np.ndarray, n: int, encoding: str, table: dict) -> list[int]:
    """Class index in `table` of each given balanced labeling."""
    coordinates = integer_coordinates(exact_bloch_vectors(n, encoding))
    position = {tuple(key): index for index, key in enumerate(table["keys"].tolist())}
    keys = _class_keys(*exact_squared_norms(labelings, coordinates))
    return [position[tuple(key)] for key in keys.tolist()]


def _quadrant_entry(order: tuple[int, ...], index: int, table: dict) -> dict:
    record = table["records"][index]
    return {"order": format_labeling(order), "class": index, "level": table["rank"][index],
            "P_exact": _text(record["P_exact"]), "versus_classical": record["versus_classical"]}


def _quadrant_section(n: int, encoding: str, table: dict) -> tuple[dict, dict]:
    """Fixed quadrant maps (quadrant q = floor(4k/n) gets label order[q]) against all 24 maps."""
    orders = list(itertools.permutations(range(4)))
    classes = _classes_of(np.array([quadrant_labeling(n, order) for order in orders]), n, encoding, table)
    ranks = [table["rank"][index] for index in classes]
    named = {name: classes[orders.index(order)] for name, order in QUADRANT_ORDERS.items()}
    exact = {name: _quadrant_entry(QUADRANT_ORDERS[name], index, table) for name, index in named.items()}
    exact["best_of_24"] = {"level": min(ranks), "orders": [format_labeling(order) for order, rank
                                                           in zip(orders, ranks) if rank == min(ranks)]}
    exact["worst_of_24"] = {"level": max(ranks)}
    values = [table["records"][index]["P"] for index in classes]
    floats = {name: table["records"][index]["P"] for name, index in named.items()}
    floats.update(best_of_24=max(values), worst_of_24=min(values))
    return exact, floats


def _evaluator_checks(labelings: np.ndarray, vectors: np.ndarray, exact_route: np.ndarray,
                      optimal: np.ndarray) -> dict:
    """The NumPy evaluator on the reused float vectors against the exact layer."""
    evaluator = success_probabilities(labelings, vectors)
    chosen = evaluator >= evaluator.max() - OPTIMUM_TOLERANCE
    return {"max_abs_difference": float(np.max(np.abs(evaluator - exact_route))),
            "same_optimal_set": bool(np.array_equal(chosen, optimal))}


def evaluate(n: int, encoding: str = "reference", labelings: np.ndarray | None = None) -> dict:
    """Exact and float results for every balanced labeling of one encoding.

    Returns {"results": deterministic data, "checks": NumPy evaluator comparison,
    "seconds": wall time}; only "results" enters the hashes.
    """
    start = time.perf_counter()
    labelings = balanced_labelings(n) if labelings is None else labelings
    table = exact_table(labelings, n, encoding)
    results = {"exact": _exact_section(labelings, table), "float": _float_section(table)}
    results["exact"]["quadrant"], results["float"]["quadrant"] = _quadrant_section(n, encoding, table)
    exact_route = np.array(results["float"]["class_P"])[table["inverse"]]
    optimal = np.isin(table["inverse"], table["levels"][0])
    checks = _evaluator_checks(labelings, float_vectors(n, encoding), exact_route, optimal)
    return {"results": results, "checks": checks, "seconds": time.perf_counter() - start}


# --- summary, digest and hashes ----------------------------------------------------------


def canonical_json(data) -> str:
    """Sorted keys, no whitespace, ASCII only, no NaN: the text that is hashed."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def _level_members(exact: dict, index: int) -> dict:
    members = exact["levels"][index]
    return {"labelings": exact["level_counts"][index], "classes": len(members),
            "members": [exact["classes"][member] for member in members[:MEMBERS_SHOWN]]}


def _digest_section(section: dict) -> dict:
    exact, floats = section["exact"], section["float"]
    levels = exact["levels"]
    shown = sorted(set(range(min(TOP_LEVELS, len(levels)))) | {len(levels) - 1})
    keep = ("coordinate_field", "versus_classical", "mean_squared_norms", "optimum", "quadrant")
    exact_digest = {key: exact[key] for key in keep}
    exact_digest.update(classes=len(exact["classes"]), levels=len(levels),
                        class_table_sha256=sha256_text(canonical_json(exact["classes"])),
                        shown_levels={str(i): _level_members(exact, i) for i in shown})
    float_digest = {key: floats[key] for key in ("P_min", "P_max", "P_mean", "min_level_gap",
                                                  "histogram", "quadrant")}
    float_digest["shown_level_P"] = {str(i): floats["level_P"][i] for i in shown}
    return {"exact": exact_digest, "float": float_digest}


def digest(results: dict) -> dict:
    """Bounded, deterministic summary of the results; exact and float parts stay apart."""
    head = {key: results[key] for key in ("schema", "formula", "labels", "classical_bound",
                                          "qubit_bound", "qubit_bound_float")}
    head["sizes"] = {n: {"count": size["count"], "multinomial": size["multinomial"],
                         "enumeration_sha256": size["enumeration_sha256"],
                         "encodings": {encoding: _digest_section(section)
                                       for encoding, section in size["encodings"].items()}}
                     for n, size in results["sizes"].items()}
    return head


def _exact_projection(results: dict) -> dict:
    """Only the exact parts of the results: platform independent by construction."""
    return {"classical_bound": results["classical_bound"],
            "sizes": {n: {"count": size["count"], "enumeration_sha256": size["enumeration_sha256"],
                          "exact": {encoding: section["exact"]
                                    for encoding, section in size["encodings"].items()}}
                      for n, size in results["sizes"].items()}}


def _size_results(n: int, labelings: np.ndarray, checks: dict, seconds: dict) -> dict:
    size = {"count": len(labelings), "multinomial": balanced_count(n),
            "enumeration_sha256": hashlib.sha256(labelings.tobytes()).hexdigest(), "encodings": {}}
    for encoding in ENCODINGS:
        evaluation = evaluate(n, encoding, labelings)
        size["encodings"][encoding] = evaluation["results"]
        checks[f"n{n}_{encoding}"] = evaluation["checks"]
        seconds[f"n{n}_{encoding}"] = evaluation["seconds"]
    return size


def summary(sizes: tuple[int, ...] = SIZES) -> dict:
    """Results and digest (both hashed), plus evaluator checks and wall times (not hashed)."""
    results = {"schema": SCHEMA, "formula": FORMULA, "labels": list(LABELS),
               "classical_bound": str(classical_bound()), "qubit_bound": str(QUBIT_VALUE),
               "qubit_bound_float": float(QUBIT_VALUE), "sizes": {}}
    checks, seconds = {}, {}
    for n in sizes:
        start = time.perf_counter()
        labelings = enumerate_balanced(n)
        seconds[f"n{n}_enumeration"] = time.perf_counter() - start
        results["sizes"][str(n)] = _size_results(n, labelings, checks, seconds)
    summary_digest = digest(results)
    return {"results": results, "digest": summary_digest,
            "results_sha256": sha256_text(canonical_json(results)),
            "digest_sha256": sha256_text(canonical_json(summary_digest)),
            "exact_sha256": sha256_text(canonical_json(_exact_projection(results))),
            "checks": checks, "seconds": seconds}


def main() -> None:
    parser = argparse.ArgumentParser(description="HALE-Q3-R1 balanced 2-to-1 QRAC evaluator")
    parser.add_argument("--full", action="store_true", help="print the full results, not the digest")
    args = parser.parse_args()
    report = summary()
    print(canonical_json(report["results"] if args.full else report["digest"]))
    for name in ("digest_sha256", "results_sha256", "exact_sha256"):
        print(name, report[name])
    print(canonical_json({"checks": report["checks"], "seconds": report["seconds"]}))


if __name__ == "__main__":
    main()
