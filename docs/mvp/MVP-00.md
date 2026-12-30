# MVP-00 — HSL Auth v2 Demonstrator

## Purpose and scope

This MVP is a minimal command-line demonstrator for technical presentations to
partners, researchers and companies. It executes the repository's existing
HSL Auth v2 implementation with the existing real ML-DSA-65 liboqs backend.
It does not modify the HSL protocol, the PQC provider, DLT artifacts or formal
models.

The demonstrator is experimental research software. It does not claim quantum
advantage, a security proof, production readiness or system-level TRL 4.

## Current execution

From the repository root, run:

```bash
python -m demo.hsl_auth_v2
```

The command creates two ephemeral signing keypairs, runs the existing
three-message HSL Auth v2 handshake through its strict wire codecs, and prints:

- protocol version (`2`);
- signature algorithm (`ML-DSA-65`);
- detected liboqs backend mechanism and versions;
- handshake result;
- session identifier, when the handshake succeeds;
- duration in milliseconds; and
- classification `OBSERVED_CURRENT_RUN`.

The `session_id` is a public correlation identifier. It is not a cryptographic
key or secret. The command never prints signing keys or other private key
material.

A usable real liboqs backend is mandatory. When it is unavailable, the command
writes an error to standard error and exits with status `2`. There is no
simulated cryptography, mock backend, or cryptographic fallback.

The repository CI configures liboqs 0.16.0 and `liboqs-python` 0.16.0.2 for its
PQC job. A local equivalent is:

```bash
HUBSTRY_REQUIRE_PQC=1 python -m pytest tests/pqc/test_demo_hsl_auth_v2.py -v
```

Do not treat a successful local run as evidence beyond that run and its printed
environment. CI results remain the remote validation record for this MVP.

## Offline historical evidence

Use the following command to query versioned artifacts only:

```bash
python -m demo.hsl_auth_v2 --historical
```

This mode is separate from a current execution. It performs no handshake and
loads no cryptographic backend. Each record is labelled
`HISTORICAL_OBSERVATION` and includes fields when the source artifact records
them: origin, commit, start/end date, environment, backend, command, status,
reason and verdicts. A top-level `limitations` field is displayed only when
it exists in the source manifest. The separate `m5b_context` field cites the
M5b report for the campaign scope and Gate A status. Missing metadata is not
inferred.

The current offline query reads these artifacts:

| Artifact | Recorded outcome |
| --- | --- |
| `docs/research/evidence/hsl-v2-dlt/qualification-01/manifest.json` | `ready`; ML-DSA-65 recorded as available; qualification verdicts PASS |
| `docs/research/evidence/hsl-v2-dlt/backend-absent/manifest.json` | `invalid`; recorded reason `BackendUnavailable` |

Both artifacts record commit `d5fabef59429c697e29de8a27f983361f1eb4604`.
They are historical records, not results created by the CLI invocation.

The [M5b Gate A report](../research/hsl-v2-dlt-gate-a-2026-12.md) records
that this was a **reduced** campaign, not an integral qualification campaign.
Its positive PASS verdicts cover only `POS-01`, `CAP-02a` and
`TRANSPORT-SPLIT`; the full matrix and Gate B remain outside its scope. The
report records Gate A as pending and concludes that Gate A is not qualified.
The historical CLI output repeats this M5b source, reduced-scope statement and
Gate A status for every displayed artifact.

For machine-readable presentation or archival output, add `--json` to either
mode.

## Validation boundaries

- `tests/demo/test_hsl_auth_v2.py` verifies the offline CLI contract,
  evidence classifications, unrecorded-metadata handling and no-backend error
  exit behavior without invoking cryptography.
- `tests/pqc/test_demo_hsl_auth_v2.py` runs the real ML-DSA-65 handshake
  through both the Python entry point and the executable CLI subprocess. It
  skips locally when the backend is absent, but fails collection when
  `HUBSTRY_REQUIRE_PQC=1`, as in CI.
- Existing GitHub Actions jobs discover these tests. Workflows are intentionally
  unchanged.
- The MVP performs one handshake per execution. It is not a benchmark and does
  not provide a performance or security claim.
