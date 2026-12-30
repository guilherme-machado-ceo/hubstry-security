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

## Reproducibility

The image defaults are tags, and a tag can point to another image later (for nginx, possibly with another OpenSSL). The run records the digest actually used and marks each image `pinned=no` when it was given by tag. To repeat a run exactly, start the workflow with both images given as `name@sha256:...`, taken from `images.txt` of an earlier run.

## Results

NOT TESTED until the workflow runs on main. Limits: one image, one JDK (the one in the image), one runner.
