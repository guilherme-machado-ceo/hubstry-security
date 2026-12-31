# Besu JSON-RPC TLS: which key exchange groups are accepted

Observation, not a claim about any deployment. Question: does a stock Besu node, with TLS enabled on JSON-RPC, negotiate the hybrid post-quantum group X25519MLKEM768, and does an OpenSSL-based reverse proxy in front of it?

## Method

`bench/besu_tls/probe.sh`, run by the manual workflow `besu-tls-probe.yml` on a disposable GitHub runner:

1. Image `hyperledger/besu:26.12.1` by default, P2P off, TLS on JSON-RPC with a test certificate generated in the run (P-256, one day, deleted at the end, never committed). The run records the image digest, `java -version` and `besu --version`, and stops if any of them is missing.
2. Client: OpenSSL 3.5.10 built from the official tarball checked by SHA-256 (`bench/tls_compare/build.sh ssl`).
3. Proxy: nginx with `ssl_protocols TLSv1.3` and `ssl_ecdh_curve X25519MLKEM768:X25519`, forwarding to the Besu node. The run records its digest and `nginx -V`, and stops if `nginx -V` does not show its OpenSSL version.
4. A service counts as ready only when `eth_chainId` returns a valid JSON-RPC answer (id 1, no error, hex result). Each `curl` and `s_client` call has its own time limit.

## Matrix

Eight probes with `openssl s_client`, the same four against each target:

| Probe | Besu direct | Through nginx (expected) |
|---|---|---|
| TLS 1.3, client default groups | observed | NEGOTIATED, X25519MLKEM768 |
| TLS 1.3, X25519MLKEM768 only | observed | NEGOTIATED, X25519MLKEM768 |
| TLS 1.3, X25519 only | observed | NEGOTIATED, X25519 |
| TLS 1.2 | observed | REJECTED (negative control) |

The nginx column holds controls: nginx is configured by the script, so a miss there means the setup is wrong and fails the run. The Besu column is the observation.

## States

`bench/besu_tls/classify.py` reads each `s_client` output and writes `results.tsv`:

- `NEGOTIATED`: the handshake completed with the requested TLS version and, when one group was forced, that group.
- `REJECTED`: the service was ready and the client received a TLS alert.
- `INCONCLUSIVE`: anything else (service not ready, timeout, another version or group, no evidence either way).

The workflow fails when any probe is `INCONCLUSIVE` or a control misses. `bench/besu_tls/test_classify.py` tests the classifier offline, with lines kept from real `s_client` runs against `openssl s_server`, including the case in which both services are down.

## Scope of the proxy probes

A probe through nginx observes only the connection from the client to nginx. nginx opens a separate TLS connection to Besu, which this probe does not observe. A hybrid group negotiated with nginx says nothing about the nginx-to-Besu connection, which uses whatever the Besu side accepts.

## Session data in the outputs

`openssl s_client` prints the session's master key, session ID and session ticket. They belong to a throwaway test session and are not needed to read the result. `bench/besu_tls/finalize.sh` runs on every exit of `probe.sh`, including a failed or inconclusive run: it calls `sanitize.py`, which replaces them with `[removed]`, then checks that no session master key or private key is left. Only then does it write `results/publish.ok`, and the workflow copies or uploads the results only when that file exists. `test_classify.py` checks that sanitizing does not change any classification; `test_probe_flow.py` runs `probe.sh` with stub tools, services down and a leaked master key, and checks that the run fails, the outputs are sanitized, and nothing is published when key material is present.

## Reproducibility

The image defaults are tags, and a tag can point to another image later (for nginx, possibly with another OpenSSL). The run records the digest actually used and marks each image `pinned=no` when it was given by tag. To repeat a run exactly, start the workflow with both images given as `name@sha256:...`, taken from `images.txt` of an earlier run.

## Results

One run: workflow run 52950656353 on main at `aced48e`, 31/12/2026. Evidence in `docs/research/evidence/besu-tls-probe-run-52950656353/`.

Versions: image `hyperledger/besu@sha256:48f37aeb4881bb69394928ae383b3255d0a5026158a83af37469ba32ad6350e3` (tag 26.12.1), `besu/v26.12.1/linux-x86_64/openjdk-java-25`, OpenJDK Temurin 25.0.5.1+2. Proxy `nginx@sha256:25a0ee122bb000ec1286aa01f6dd34c8e01fb1a2c730e723398c513093cdc2c8`, built with OpenSSL 3.5.9, running with OpenSSL 3.5.10. Client OpenSSL 3.5.10.

| Probe | Besu direct | Through nginx |
|---|---|---|
| TLS 1.3, client default groups | NEGOTIATED, X25519MLKEM768 | NEGOTIATED, X25519MLKEM768 |
| TLS 1.3, X25519MLKEM768 only | NEGOTIATED, X25519MLKEM768 | NEGOTIATED, X25519MLKEM768 |
| TLS 1.3, X25519 only | NEGOTIATED, X25519 | NEGOTIATED, X25519 |
| TLS 1.2 | NEGOTIATED, X25519 | REJECTED (control) |

Reading, limited to this image and this run:

- With the JDK in this image, the Besu JSON-RPC endpoint negotiates the hybrid group X25519MLKEM768 by itself, and a client that prefers it gets it. In this setup a proxy is not needed for a hybrid key exchange.
- With its default settings the same endpoint also accepts clients that offer only classical key exchange, over TLS 1.3 with X25519 or over TLS 1.2. This shows compatibility with classical clients; it is not a vulnerability finding. Whether a given connection is hybrid depends on what the client offers.
- Besu lets the operator choose the accepted TLS versions on JSON-RPC (`--rpc-http-tls-protocols`, default `TLSv1.3,TLSv1.2`, in `JsonRpcHttpOptions.java` and `DefaultCommandValues.java` at `fd5c6b0`) and the cipher suites (`--rpc-http-tls-cipher-suites`). Which key exchange groups are available depends on the cryptographic provider and its configuration. Neither a TLS 1.3-only setting nor a hybrid-only group policy was tested here.
- Another image or JDK may behave differently; this was not tested.

Limits: one image, one JDK, one runner, one run. The proxy rows observe only the client-to-nginx connection.
