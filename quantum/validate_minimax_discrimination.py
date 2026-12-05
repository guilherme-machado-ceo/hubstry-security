"""Independent numerical validation of the Q2b minimax discrimination values.

Run from the repository root with the research dependencies installed
(requirements-research-q2b.txt). The primal and dual SDPs are solved directly
for every address set: no symmetry, support, equalization, prior or reduced
solution is imposed, and nothing from minimax_discrimination.solve_reference
is passed to a solver. Analytic values are used only afterwards, to compare.

Three layers are kept separate in the output:
  sdp      primal and dual SDPs (CVXPY, Clarabel; SCS as second solver),
  socp     the Bloch-reduced dual (dependent on the Bloch reduction),
  reduced  the analytic characterization on the extended grid (not an SDP).
Floating-point intervals are padded by a fixed multiple of machine epsilon;
they are not rigorous interval arithmetic.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import time
import warnings

import numpy as np

from . import minimax_discrimination as minimax

SDP_SIZES = (*range(1, 33), 63, 64, 65)
REDUCED_SIZES = (*range(1, 33), 63, 64, 65, 128, 257, 512, 1024)
SECOND_SOLVER_SIZES = SDP_SIZES
SOLVER_TOLERANCES = (1e-11, 1e-9)
TOLERANCES = {"certificate": 1e-12, "repaired_solution": 1e-9, "interval_width": 1e-7}
MARGIN = 64 * np.finfo(float).eps
IDENTITY = np.eye(2)


def _encode(array):
    array = np.asarray(array)
    if np.iscomplexobj(array):
        return {"re": array.real.tolist(), "im": array.imag.tolist()}
    return array.tolist()


def _hermitian(matrix):
    return (matrix + matrix.conj().swapaxes(-1, -2)) / 2


def _hits(rhos, elements):
    return np.einsum("kij,kji->k", rhos, elements).real


def _solve_clarabel(cp, problem, tolerance):
    record = {"solver": "CLARABEL", "tolerance": tolerance, "max_iter": 500}
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        start = time.perf_counter()
        try:
            problem.solve(solver=cp.CLARABEL, tol_gap_abs=tolerance, tol_gap_rel=tolerance,
                          tol_feas=tolerance, max_iter=record["max_iter"], warm_start=False)
            record["status"] = problem.status
        except cp.error.SolverError as error:
            record.update(status="solver_error", error=str(error))
        record["seconds"] = time.perf_counter() - start
    record["warnings"] = [str(w.message) for w in captured]
    return record


def _solve(cp, problem):
    attempts = []
    for tolerance in SOLVER_TOLERANCES:
        record = _solve_clarabel(cp, problem, tolerance)
        attempts.append(record)
        if record["status"] in (cp.OPTIMAL, cp.OPTIMAL_INACCURATE):
            break
    return {"status": attempts[-1]["status"], "attempts": attempts}


def _primal_repair(rhos, elements):
    """Return a feasible POVM from solver output (PSD projection, then S^-1/2)."""
    hermitian = _hermitian(elements)
    values, vectors = np.linalg.eigh(hermitian)
    clipped = np.einsum("kij,kj,klj->kil", vectors, np.maximum(values, 0.0), vectors.conj())
    total = clipped.sum(axis=0)
    w, u = np.linalg.eigh(total)
    root = (u * (1.0 / np.sqrt(w))) @ u.conj().T
    return root @ clipped @ root


def _primal_record(rhos, elements):
    hermitian = _hermitian(elements)
    repaired = _primal_repair(rhos, elements)
    hits = _hits(rhos, hermitian)
    return {
        "value": float(hits.min()),
        "completeness_norm": float(np.linalg.norm(IDENTITY - hermitian.sum(axis=0), ord=2)),
        "minimum_eigenvalue": float(np.linalg.eigvalsh(hermitian).min()),
        "hit_dispersion_all": float(hits.max() - hits.min()),
        "feasible_lower": float(_hits(rhos, repaired).min() - MARGIN),
        "repaired_completeness_norm": float(np.linalg.norm(IDENTITY - repaired.sum(axis=0), ord=2)),
        "repaired_minimum_eigenvalue": float(np.linalg.eigvalsh(repaired).min()),
    }


def _dual_record(rhos, matrix, prior):
    matrix = _hermitian(matrix)
    prior = np.maximum(prior, 0.0)
    prior = prior / prior.sum()
    slack = np.linalg.eigvalsh(matrix - prior[:, None, None] * rhos)[:, 0]
    shift = max(0.0, -float(slack.min())) + MARGIN
    repaired = matrix + shift * IDENTITY
    return {
        "value": float(np.trace(matrix).real),
        "minimum_slack": float(slack.min()),
        "prior_sum_error": float(abs(prior.sum() - 1.0)),
        "feasible_upper": float(np.trace(repaired).real + MARGIN),
        "repaired_minimum_slack": float(np.linalg.eigvalsh(
            repaired - prior[:, None, None] * rhos)[:, 0].min()),
    }


def _primal_sdp(cp, rhos, solve):
    elements = [cp.Variable((2, 2), hermitian=True) for _ in rhos]
    level = cp.Variable()
    constraints = [sum(elements) == IDENTITY, *(element >> 0 for element in elements),
                   *(cp.real(cp.trace(rho @ element)) >= level for rho, element in zip(rhos, elements))]
    record = solve(cp, cp.Problem(cp.Maximize(level), constraints))
    if any(element.value is None for element in elements):
        return record, None
    stack = np.stack([element.value for element in elements])
    record.update(_primal_record(rhos, stack))
    record["povm"] = _encode(stack)
    return record, stack


def _dual_sdp(cp, rhos, solve):
    matrix = cp.Variable((2, 2), hermitian=True)
    prior = cp.Variable(len(rhos), nonneg=True)
    constraints = [cp.sum(prior) == 1, *(matrix - prior[k] * rhos[k] >> 0 for k in range(len(rhos)))]
    record = solve(cp, cp.Problem(cp.Minimize(cp.real(cp.trace(matrix))), constraints))
    if matrix.value is None or prior.value is None:
        return record, None
    record.update(_dual_record(rhos, matrix.value, prior.value))
    record["Y"] = _encode(matrix.value)
    record["prior"] = prior.value.tolist()
    return record, (matrix.value, prior.value)


def _complementarity(rhos, povm, dual_point):
    """Raw-solver complementarity and hit dispersion on the support of the prior."""
    matrix, prior = dual_point
    clean = np.maximum(prior, 0.0)
    slack = matrix - clean[:, None, None] * rhos
    hits = _hits(rhos, _hermitian(povm))
    return {"complementarity": float(max(np.linalg.norm(s @ e) for s, e in zip(slack, povm))),
            "hit_dispersion_support": float(np.ptp(hits[clean > 1e-7]))}


def _sdp_pair(cp, rhos, solve):
    """Solve primal and dual SDPs; solve(cp, problem) returns a status dict."""
    primal, povm = _primal_sdp(cp, rhos, solve)
    dual, dual_point = _dual_sdp(cp, rhos, solve)
    if povm is not None and dual_point is not None:
        primal.update(_complementarity(rhos, povm, dual_point))
    return primal, dual


def _solve_scs(cp, problem):
    record = {"solver": "SCS", "eps": 1e-9, "max_iters": 200000}
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        start = time.perf_counter()
        try:
            problem.solve(solver=cp.SCS, eps=record["eps"], max_iters=record["max_iters"])
            record["status"] = problem.status
        except cp.error.SolverError as error:
            record.update(status="solver_error", error=str(error))
        record["seconds"] = time.perf_counter() - start
    record["warnings"] = [str(w.message) for w in captured]
    return {"status": record["status"], "attempts": [record]}


def _socp(cp, vectors):
    """Bloch-reduced dual: min c s.t. c >= p_k + |w - p_k b_k|, sum p = 1."""
    prior = cp.Variable(len(vectors), nonneg=True)
    w = cp.Variable(3)
    c = cp.Variable()
    constraints = [cp.sum(prior) == 1,
                   *(cp.norm(w - prior[k] * vectors[k], 2) + prior[k] <= c for k in range(len(vectors)))]
    result = _solve(cp, cp.Problem(cp.Minimize(c), constraints))
    if c.value is not None:
        result.update(value=float(c.value), w=w.value.tolist(), prior=prior.value.tolist())
    return result


def _interval(row, analytic):
    primal, dual = row["primal"], row["dual"]
    if "feasible_lower" not in primal or "feasible_upper" not in dual:
        return {"resolved": False, "reason": "missing solver output"}
    lower, upper = primal["feasible_lower"], dual["feasible_upper"]
    width = upper - lower
    return {
        "lower": lower, "upper": upper, "width": width,
        "contains_analytic": bool(lower <= analytic <= upper),
        "resolved": bool(width <= TOLERANCES["interval_width"]
                         and lower <= analytic <= upper),
    }


def sdp_row(cp, encoding, n):
    vectors = minimax.bloch_vectors(n) if encoding == "reference" else minimax.equatorial_bloch_vectors(n)
    rhos = minimax.density_matrices(vectors)
    analytic = minimax.p_minimax(n) if encoding == "reference" else minimax.equatorial_value(n)
    primal, dual = _sdp_pair(cp, rhos, _solve)
    row = {"encoding": encoding, "n": n, "analytic": analytic, "primal": primal, "dual": dual,
           "socp": _socp(cp, vectors)}
    if "value" in primal and "value" in dual:
        row["primal_dual_gap"] = dual["value"] - primal["value"]
        row["primal_difference"] = primal["value"] - analytic
        row["dual_difference"] = dual["value"] - analytic
    row["interval"] = _interval(row, analytic)
    if "value" in row["socp"]:
        row["socp"]["difference"] = row["socp"]["value"] - analytic
    if n in SECOND_SOLVER_SIZES:
        row["second_solver"] = _second_solver(cp, rhos, analytic)
    return row


def _second_solver(cp, rhos, analytic):
    primal, dual = _sdp_pair(cp, rhos, _solve_scs)
    result = {"primal": {k: v for k, v in primal.items() if k != "povm"},
              "dual": {k: v for k, v in dual.items() if k not in ("Y", "prior")}}
    for side, item in (("primal", primal), ("dual", dual)):
        if "value" in item:
            result[side]["difference"] = item["value"] - analytic
    return result


def reduced_row(n):
    """Analytic characterization checked against its own certificate (not an SDP)."""
    solution = minimax.solve_reference(n)
    residuals = minimax.certificate_residuals(minimax.bloch_vectors(n), solution)
    return {
        "layer": "reduced", "n": n, "value": solution["value"],
        "n_times_value": n * solution["value"], "v": solution["v"].tolist(),
        "minimum_prior": residuals["minimum_prior"], "residuals": residuals,
        "newton_steps": solution.get("newton_steps", 0),
        "asymptotic_difference": n * solution["value"] - minimax.asymptotic_limit(),
    }


def _certificate_within_tolerance(residuals):
    worst = max(residuals["completeness"], residuals["hit_spread"], residuals["gap"],
                residuals["normalization"], residuals["complementarity"])
    negative = -min(residuals["dual_slack"], residuals["minimum_eigenvalue"], 0.0)
    return bool(max(worst, negative) <= TOLERANCES["certificate"])


def certificate_row(n):
    solution = minimax.solve_reference(n)
    rhos = minimax.density_matrices(minimax.bloch_vectors(n))
    residuals = minimax.certificate_residuals(minimax.bloch_vectors(n), solution)
    residuals["max_abs_below_tolerance"] = _certificate_within_tolerance(residuals)
    row = {"n": n, "value": solution["value"], "v": solution["v"].tolist(), "residuals": residuals,
           "prior": solution["prior"].tolist(), "Y": _encode(solution["dual_operator"]),
           "hits": _hits(rhos, solution["povm"]).tolist()}
    if n <= 65:
        row["povm"] = _encode(solution["povm"])
    return row


def _write_json(path, rows):
    with path.open("w", encoding="utf-8") as handle:
        handle.write("[\n")
        handle.write(",\n".join(json.dumps(row, separators=(",", ":"), allow_nan=False) for row in rows))
        handle.write("\n]\n")


def main():
    import cvxpy as cp

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--skip-sdp", action="store_true", help="only analytic layers")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    _write_json(args.output / "certificates.json", (certificate_row(n) for n in REDUCED_SIZES))
    _write_json(args.output / "reduced-results.json", (reduced_row(n) for n in REDUCED_SIZES))
    if not args.skip_sdp:
        rows = []
        for encoding in ("reference", "equatorial"):
            for n in SDP_SIZES:
                rows.append(sdp_row(cp, encoding, n))
                print(f"{encoding} n={n}: {rows[-1]['interval'].get('resolved')}", flush=True)
        _write_json(args.output / "sdp-results.json", rows)
    print("Done.")


if __name__ == "__main__":
    main()
