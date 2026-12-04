"""Optional CPU validation of the Q1b formulas with CVXPY and Clarabel.

Run from the repository root. CVXPY is imported only by the command-line
entry point. No analytic optimum is passed to a solver.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import warnings

import numpy as np

from . import capacity, optimal_discrimination as optimal

SDP_SIZES = (*range(1, 32), 63, 64, 65)
SOLVER_TOLERANCES = (1e-11, 1e-9)
MARGIN = 64 * np.finfo(float).eps
IDENTITY = np.eye(2)


def _grid(n):
    theta = 2 * np.pi * np.arange(n) / n
    states = np.column_stack((np.cos(theta / 2), np.exp(1j * theta) * np.sin(theta / 2)))
    densities = states[:, :, None] * states.conj()[:, None, :]
    vectors = np.column_stack((2 * densities[:, 1, 0].real, 2 * densities[:, 1, 0].imag,
                               (densities[:, 0, 0] - densities[:, 1, 1]).real))
    return densities, vectors


def _solve_once(cp, problem, tolerance):
    record = {"tolerance": tolerance, "max_iter": 500}
    with warnings.catch_warnings(record=True) as captured:
        try:
            problem.solve(solver=cp.CLARABEL, tol_gap_abs=tolerance, tol_gap_rel=tolerance,
                          tol_feas=tolerance, max_iter=record["max_iter"], warm_start=False)
            record["status"] = problem.status
        except cp.error.SolverError as error:
            record.update(status="solver_error", error=str(error))
    record["warnings"] = [str(w.message) for w in captured]
    return record


def _solve(cp, problem):
    attempts = []
    for tolerance in SOLVER_TOLERANCES:
        record = _solve_once(cp, problem, tolerance)
        attempts.append(record)
        if record["status"] in (cp.OPTIMAL, cp.OPTIMAL_INACCURATE):
            break
    return {"status": attempts[-1]["status"], "attempts": attempts}


def _hermitian(matrix):
    return (matrix + matrix.conj().swapaxes(-1, -2)) / 2


def _expectations(rhos, elements):
    return np.einsum("kij,kji->k", rhos, elements).real


def _primal_result(rhos, elements):
    count = len(rhos)
    hermitian = _hermitian(elements)
    residual = IDENTITY - hermitian.sum(axis=0)
    normalized = hermitian + residual / count
    # Adding a common positive shift and rescaling preserves completeness.
    shift = max(0.0, -np.linalg.eigvalsh(normalized).min()) + MARGIN
    feasible = (normalized + shift * IDENTITY) / (1 + count * shift)
    return {
        "value": float(_expectations(rhos, hermitian).mean()),
        "completeness_norm": float(np.linalg.norm(residual, ord=2)),
        "minimum_eigenvalue": float(np.linalg.eigvalsh(hermitian).min()),
        "feasible_lower": float(_expectations(rhos, feasible).mean() - MARGIN),
        "repaired_completeness_norm": float(np.linalg.norm(IDENTITY - feasible.sum(axis=0), ord=2)),
        "repaired_minimum_eigenvalue": float(np.linalg.eigvalsh(feasible).min()),
    }


def _dual_result(rhos, matrix):
    hermitian = _hermitian(matrix)
    slack_min = float(np.linalg.eigvalsh(hermitian - rhos).min())
    shift = max(0.0, -slack_min) + MARGIN
    feasible = hermitian + shift * IDENTITY
    return {
        "value": float(np.trace(hermitian).real / len(rhos)),
        "minimum_slack": slack_min,
        "feasible_upper": float(np.trace(feasible).real / len(rhos) + MARGIN),
        "repaired_minimum_slack": float(np.linalg.eigvalsh(feasible - rhos).min()),
    }


def _primal_sdp(cp, rhos):
    elements = [cp.Variable((2, 2), hermitian=True) for _ in rhos]
    objective = cp.sum([cp.real(cp.trace(rho @ element)) for rho, element in zip(rhos, elements)])
    constraints = [sum(elements) == IDENTITY, *(element >> 0 for element in elements)]
    result = _solve(cp, cp.Problem(cp.Maximize(objective), constraints))
    if all(element.value is not None for element in elements):
        result.update(_primal_result(rhos, np.stack([element.value for element in elements])))
    return result


def _dual_sdp(cp, rhos):
    matrix = cp.Variable((2, 2), hermitian=True)
    problem = cp.Problem(cp.Minimize(cp.real(cp.trace(matrix))), [matrix - rho >> 0 for rho in rhos])
    result = _solve(cp, problem)
    if matrix.value is not None:
        result.update(_dual_result(rhos, matrix.value))
    return result


def _ball_bounds(points, location, constraints):
    distances = np.linalg.norm(points - location, axis=1)
    # For any normalized nonnegative weights, the weighted variance is a
    # lower bound on the squared enclosing radius. Use the solver's weights.
    weights = np.maximum([float(item.dual_value) for item in constraints], 0)
    if weights.sum() == 0:
        weights = np.ones(len(points))
    weights /= weights.sum()
    centered = points - weights @ points
    variance = weights @ np.sum(centered**2, axis=1)
    return max(0.0, math.sqrt(variance) - MARGIN), float(distances.max() + MARGIN)


def _minimum_ball(cp, points):
    location = cp.Variable(3)
    radius = cp.Variable()
    constraints = [cp.norm(point - location, 2) <= radius for point in points]
    result = _solve(cp, cp.Problem(cp.Minimize(radius), constraints))
    if location.value is not None:
        lower, upper = _ball_bounds(points, location.value, constraints)
        result.update(radius=float(radius.value), center=location.value.tolist(),
                      max_violation=upper - MARGIN - float(radius.value),
                      radius_lower=lower, radius_upper=upper)
    return result


def _deficit_result(n, lower, upper):
    # A narrow corrected interval must separate the dimension ceiling and
    # contain the analytic value. Float padding is not interval arithmetic.
    exact = optimal.odd_deficit(n)
    floor, ceiling = 2 / n - upper, 2 / n - lower
    resolved = 0 < floor <= exact <= ceiling and ceiling - floor <= 0.25 * exact
    return {"analytic": exact, "lower": floor, "upper": ceiling, "resolved": bool(resolved)}


def _compare_objectives(row, n):
    primal, dual = row["primal"], row["dual"]
    if "value" in primal:
        primal["difference"] = primal["value"] - row["formula"]
    if "value" in dual:
        dual["difference"] = dual["value"] - row["formula"]
    if "value" in primal and "value" in dual:
        row["primal_dual_gap"] = dual["value"] - primal["value"]
        if n >= 3 and n % 2:
            row["sdp_deficit"] = _deficit_result(n, primal["feasible_lower"], dual["feasible_upper"])


def _optimization_row(cp, n):
    rhos, points = _grid(n)
    row = {"n": n, "formula": optimal.p_opt(n), "primal": _primal_sdp(cp, rhos),
           "dual": _dual_sdp(cp, rhos), "ball": _minimum_ball(cp, points)}
    _compare_objectives(row, n)
    if "radius" in row["ball"]:
        ball = row["ball"]
        ball["radius_difference"] = ball["radius"] - optimal.r_n(n)
        ball["center_error_norm"] = float(np.linalg.norm(ball["center"] - optimal.center(n)))
        if n >= 3 and n % 2:
            row["ball_deficit"] = _deficit_result(n, (1 + ball["radius_lower"]) / n,
                                                  (1 + ball["radius_upper"]) / n)
    return row


def _certificate_row(n):
    rhos, _ = _grid(n)
    elements = optimal.primal_povm(n)
    dual = optimal.dual_operator(n)
    support = np.any(elements != 0, axis=(1, 2))
    slack = np.linalg.eigvalsh(dual - rhos / n)[:, 0]
    return {
        "n": n, "value": optimal.p_opt(n), "radius": optimal.r_n(n), "center": optimal.center(n).tolist(),
        "primal": _primal_result(rhos, elements), "dual": _dual_result(rhos, n * dual),
        "support": np.flatnonzero(support).tolist(),
        "weights": np.trace(elements[support], axis1=-2, axis2=-1).real.tolist(),
        "off_support_slacks": slack[~support].tolist(),
        "individual_success": optimal.individual_success_probabilities(n).tolist(),
        "srm": optimal.srm_closed_form(n),
        "srm_numeric": capacity.srm_success_probability(capacity.reference_states(n)),
    }


def _write_json(path, rows):
    with path.open("w", encoding="utf-8") as handle:
        handle.write("[\n")
        handle.write(",\n".join(json.dumps(row, separators=(",", ":"), allow_nan=False) for row in rows))
        handle.write("\n]\n")


def main():
    import cvxpy as cp

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    _write_json(args.output / "certificates.json", (_certificate_row(n) for n in range(1, 258)))
    _write_json(args.output / "sdp-results.json", (_optimization_row(cp, n) for n in SDP_SIZES))
    print(f"Recorded 257 analytic certificates and {len(SDP_SIZES)} independent solver cases.")


if __name__ == "__main__":
    main()
