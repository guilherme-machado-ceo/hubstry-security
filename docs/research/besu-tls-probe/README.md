# Besu JSON-RPC TLS: which key exchange groups are accepted

Observation, not a claim about any deployment. Question: does a stock Hyperledger Besu node, with TLS enabled on JSON-RPC, negotiate the hybrid post-quantum group X25519MLKEM768, and does an OpenSSL-based reverse proxy in front of it?

Method (`bench/besu_tls/probe.sh`, run by the manual workflow `besu-tls-probe.yml` on a disposable GitHub runner):

1. Official image `hyperledger/besu:26.12.1`, P2P off, TLS on JSON-RPC with a test certificate generated in the run (P-256, one day, deleted at the end; never committed). Image digests, `java -version` and `besu --version` are recorded.
2. Client: OpenSSL 3.5.10 built from the official tarball checked by SHA-256 (`bench/tls_compare/build.sh ssl`).
3. Probes with `openssl s_client`: TLS 1.3 with default groups, X25519MLKEM768 only, X25519 only, and TLS 1.2.
4. Same probes against `nginx:alpine` (digest and `nginx -V` recorded) configured with `ssl_ecdh_curve X25519MLKEM768:X25519`, proxying to the Besu node.

Results: NOT TESTED until the workflow runs on main. Limits: one image, one JDK (the one in the image), one runner; JDK 21 is not tested.
