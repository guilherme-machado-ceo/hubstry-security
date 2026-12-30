# HSL Channel v1: verification

Experimental record layer, not a key exchange. Pass a completed HSL Auth v3
session to `HSLChannelV1.from_session(sock, session)`. Supply a connected
stream socket with a finite positive timeout. The factory reads role,
k_i2r, k_r2i and transcript_hash once, without importing Auth v3. The hash is
SHA-256 of the canonical HSL-v3/key transcript; the channel validates the
32-byte length only. It does not authenticate the session object itself.

The sending key (not the pair, role or transcript) is claimed atomically by
SHA-256 fingerprint. Each claim costs 32 digest bytes plus Python overhead.
No reset, eviction or release on termination. Opposite endpoints may share
one process. One interpreter's registry cannot coordinate with other
interpreters, other processes or restarts. Fork waits for an active claim,
then each side releases its own lock. This protects the snapshot only:
later claims are not synchronized. Only a trusted handshake issuing fresh keys once to
the correct endpoints can enforce this contract across those boundaries.

## Test inventory

Original patch: 47 channel tests, 750 NIST cases and 1 corpus integrity
test (798). This revision: 66 channel tests, the same 750 NIST cases,
1 corpus integrity test and 1 real Auth v3 integration test (818 collected).
The NIST cases exercise AESGCM directly, including native InvalidTag.
The channel instead terminates and raises ChannelError on a rejected tag.
The corpus source and archive digest are recorded in test_nist.py.

Only tests import lab/hsl_v2_dlt/envelope.py for independent wire framing:
uint32 big-endian length, maximum 16384 bytes, including a 13-byte header
and 16-byte tag. The module has no dependency on lab. Standalone tests
provision real random keys out of band; they do not implement a handshake.
The two-process TCP test and the full 2**20 record test run independently.
The final slot is reserved for authenticated CLOSE.

## Reproduce

From the repository root on Linux x86-64 with CPython 3.12 in a fresh venv:

    python -m pip install --require-hashes --only-binary=:all: -r tests_channel/requirements.txt
    python -m pytest -q -rs tests_channel

The only expected Linux skip on the standalone base is the missing
hsl/hsl_auth_v3.py. With that file installed, the workflow builds pinned
liboqs 0.16.0 (ML-KEM-768 and ML-DSA-65), adds liboqs-python 0.16.0.2 with
the same pip flags and exports OQS_INSTALL_PATH and LD_LIBRARY_PATH.
See .github/workflows/hsl-channel-v1.yml for exact build commands.
The integration test serializes all three handshake messages and exercises
bidirectional traffic and CLOSE. A broken import, missing backend or failed
handshake is a failure, not a skip. The minimal build is for this test,
not the repository's separate full PQC suite.

Locks target ubuntu-24.04 x64, CPython 3.12, not arbitrary platforms.
When updating, resolve binary wheels for the runner's ABI, verify their
SHA-256 against PyPI metadata and rerun both installations in clean venvs.
