<div align="center">

# Hubstry Security Platform

**Post-quantum readiness, built on evidence**

*Prontidão pós-quântica, construída sobre evidência*

[![CI](https://github.com/guilherme-machado-ceo/hubstry-security/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/guilherme-machado-ceo/hubstry-security/actions/workflows/ci.yml)
[![Formal](https://github.com/guilherme-machado-ceo/hubstry-security/actions/workflows/formal.yml/badge.svg?branch=main)](https://github.com/guilherme-machado-ceo/hubstry-security/actions/workflows/formal.yml)
[![NIST PQC](https://img.shields.io/badge/NIST-FIPS%20203%2F204%2F205-informational)](post-quantum/README.md)
[![Security](https://img.shields.io/badge/Security-Policy-blue)](SECURITY.md)
[![License: CC BY-NC-SA 4.0](https://img.shields.io/badge/License-CC_BY--NC--SA_4.0-lightgrey.svg)](LICENSE)

</div>

---

## The problem

The transition to post-quantum cryptography (PQC, cryptography designed to resist attacks by future quantum computers) is an engineering migration problem as much as a cryptographic one. Systems that protect long-lived data today may face a future in which cryptographically relevant quantum computing changes the threat model: data intercepted now could be decrypted later ("harvest now, decrypt later").

For constrained systems, such as IoT (Internet of Things) devices and resource-limited networks, the challenge is broader. Authentication, key establishment, protocol framing, implementation correctness and reproducibility all have to work together, and each step has to be backed by evidence before it becomes a claim.

## What this repository is

An experimental, evidence-oriented research platform for post-quantum migration. All cryptographic security in it rests only on published standards: ML-KEM (NIST FIPS 203), ML-DSA (NIST FIPS 204), SLH-DSA (NIST FIPS 205), X25519 (RFC 7748), HKDF-SHA-256 (RFC 5869) and AES-256-GCM (NIST SP 800-38D). No new cryptographic primitive is proposed. The code is used as an isolated test bench, with test data only.

## What already works

| Verified project result | Evidence |
|---|---|
| HSL Auth v3, an experimental hybrid key exchange: ML-KEM-768 + X25519, mutual authentication with ML-DSA-65 over out-of-band pinned public keys (no X.509), HKDF-SHA-256 and separate directional session keys; 176 v3 tests within the 386-test PQC suite, run in CI with the liboqs backend required | [HSL Auth v3 specification](docs/specs/hsl-auth-v3-spec.md), [`hsl/`](hsl/) |
| HSL Channel v1, an experimental AES-256-GCM record layer over TCP built from an HSL Auth v3 session: v3 transcript hash in the authenticated data, nonce from direction and sequence, strict in-order receive, authenticated close against truncation, protection against sending-key reuse (including after `fork`); 818 tests, of which 750 are NIST AES-GCM vectors (functional conformance of the primitive, not FIPS validation) and one is a real integration test with HSL Auth v3 | [`tests_channel/`](tests_channel/) |
| HSL Auth v2, mutual authentication with ML-DSA-65 signatures through the PQC provider, with 165 tests and symbolic analysis with ProVerif (some queries inconclusive); 6792 bytes on the wire, measured on a single machine | [HSL Auth v2 specification](docs/specs/hsl-auth-v2-spec.md) |
| Digital Laboratory Twin (`lab/hsl_v2_dlt`) for HSL Auth v2: Gate A items R01 and R03 implemented, with verdicts that stay INCONCLUSIVE or NOT TESTED when evidence is missing; 87 tests. Gate A is not declared | [Gate A readiness](docs/research/gate-a-trl4-readiness-2026-12.md) |
| Experimental provider for the three NIST (National Institute of Standards and Technology) post-quantum standards: ML-KEM-768 (key establishment, FIPS 203), ML-DSA-65 (signatures, FIPS 204) and SLH-DSA-SHA2-128s (hash-based signatures, FIPS 205), on the open-source liboqs 0.16.0 library, with 19 tests independently reproduced | [PQC reproduction report](docs/research/pr5-pqc-reproduction-report-2026-10.md) |
| HSL Auth v1, an experimental three-message handshake using a PSK (pre-shared key) and HMAC-SHA-256 (keyed message authentication), with 62 tests (the original 32-test suite detected 5 of 5 deliberately introduced defects; 30 tests cover the fixes to findings H-1, H-5 and H-6) | [HSL v1 execution report](docs/research/hsl-v1-execution-report-2026-10.md) |
| Quantum-research track (harmonic phase encodings and a 64-profile lattice on 6 qubits), with 136 tests reproduced across three independent environments | [PR1 research record](docs/research/pr1-quantum-encoding.md) |
| Formal specification of HSL Auth v1 (sequence diagram, wire syntax, semantics, pseudocode, threat model) and symbolic verification with ProVerif 2.05 in the Dolev-Yao attacker model: injective correspondence for mutual authentication in both directions, with session binding embedded in those queries, and PSK secrecy as a model sanity check. Two control models make the verifier find the expected attacks when assumptions are violated | [HSL Auth v1 specification](docs/specs/hsl-auth-v1-spec.md), [models](formal/proverif/) |
| Implementation findings identified during specification and code review, subsequently fixed and covered by regression tests: pending state consumed only after full verification (H-1), replay protection covering the whole acceptance window (H-5), and validated, immutable configuration (H-6) | [Specification, section 10](docs/specs/hsl-auth-v1-spec.md) |
| Catalog of 14 attack vectors mapped against ENISA (European Union Agency for Cybersecurity) 2025 and OWASP (Open Worldwide Application Security Project) 2025 | [attack-vectors/](attack-vectors/) |
| Regulatory mapping for NIS2 (EU network and information security directive), LGPD (Brazil's General Data Protection Law), NIST CSF 2.0 (Cybersecurity Framework) and ISO/IEC 27001, with an incident-response playbook | [compliance/](compliance/) |

Component-level results are tracked separately from protocol integration and laboratory validation; see [Maturity and limitations](#maturity-and-limitations).

### Current limits

1. Experimental Python implementation on liboqs, with no guarantee that secrets are erased from memory. **For isolated test benches with test data only; not for production or real data.**
2. The 750 NIST AES-GCM vectors check functional conformance of the primitive call; they are not FIPS 140-3 / CMVP validation. There is no external cryptographic audit.
3. Symbolic verification with ProVerif covers HSL Auth v1 and v2. **There is no formal model of HSL Auth v3 or HSL Channel v1.**
4. HSL Channel v1 has no rekeying (limit of 2^20 records per direction). There is no CNSA 2.0 Category 5 profile (ML-KEM-1024 / ML-DSA-87).
5. In the laboratory, the NEG-01, NEG-02 and GA-05 executors are still skeletons and campaigns qualification-07/08 have not run. **Gate A is not declared and TRL 4 is not established.**
6. No equivalence with TLS 1.3 is claimed. A byte and round-trip comparison against TLS 1.3 is planned, not done.

## Evidence-oriented engineering

The repository applies an explicit evidence discipline:

- **Independent reproduction:** no experimental result produced by a single agent is promoted to baseline evidence without independent reproduction, where technically feasible.
- **Required CI gates:** three CI (continuous integration) checks — syntax, general tests, and PQC tests with the liboqs backend required — must pass before any change enters `main`. This is enforced by the repository's branch ruleset.
- **Formal verification in CI:** the ProVerif models run on every change to the specification, models or reference implementation; each model's results are compared line by line with versioned expected results. The verifier source package is pinned by SHA-256, with an informative cross-check against an independent source.
- **Specification–code correspondence guard:** the specification records the SHA-256 of the reference implementation, and the formal workflow fails if the code changes without the specification being revised. This keeps the two in sync; it is not a proof of code correctness.
- **Status separation:** implementation status, research hypothesis, measured result and validation maturity are documented separately, with a documentation audit that classifies each claim.
- **Human approval:** every merge requires explicit approval by the principal investigator.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the evidence rule and the CI gate definitions.

## Architecture and modules

```mermaid
flowchart TD
    H[Hubstry Security Platform]

    H --> PQC[Post-Quantum Cryptography]
    H --> HSL[HSL protocols]
    H --> LAB[Digital Laboratory Twin]
    H --> AV[Attack Vectors]
    H --> CM[Compliance Mapping]
    H -.-> QR["Separate research track: HALE / quantum"]

    PQC --> PQC1["ML-KEM · ML-DSA · SLH-DSA (NIST FIPS 203/204/205)"]
    HSL --> HSL3["HSL Auth v3: ML-KEM-768 + X25519, ML-DSA-65"]
    HSL3 --> CH1["HSL Channel v1: AES-256-GCM records"]
    HSL --> HSL12["HSL Auth v1 (PSK-HMAC) · v2 (ML-DSA-65)"]
    LAB --> LAB1["lab/hsl_v2_dlt: Gate A R01 · R03"]
    AV --> AV1["ENISA / OWASP analysis"]
    CM --> CM1["NIS2 · LGPD · NIST CSF · ISO/IEC 27001"]
```

| Module | Description |
|---|---|
| [`post-quantum/`](post-quantum/) | Experimental NIST PQC provider (ML-KEM, ML-DSA, SLH-DSA) on liboqs, with crypto-agility, canonical transcript and HKDF (HMAC-based key derivation) |
| [`hsl/`](hsl/) | HSL Auth v1 (PSK-HMAC), v2 (ML-DSA-65) and v3 (ML-KEM-768 + X25519, ML-DSA-65); HSL Channel v1 record layer; prototypes of phase-deviation intrusion detection and LFSR-based (Linear Feedback Shift Register) key rotation; historical v0 simulation |
| [`lab/`](lab/) | Digital Laboratory Twin for HSL Auth v2 (`lab/hsl_v2_dlt`) |
| [`tests_channel/`](tests_channel/) | HSL Channel v1 suite: channel tests, NIST AES-GCM vectors and the v3 integration test, with hash-pinned requirements |
| [`quantum/`](quantum/) | Separate research track (see below): harmonic phase encodings and the 64-profile lattice |
| [`attack-vectors/`](attack-vectors/) | Attack-vector catalog mapped against ENISA 2025 and OWASP 2025 |
| [`compliance/`](compliance/) | Multi-framework regulatory mapping with incident-response playbook |
| [`docs/`](docs/) | Architecture, threat model, formal specifications, research records, decision records, validation plans and the ownership record |
| [`formal/`](formal/) | ProVerif models of HSL Auth v1 and v2, control models and expected results |
| [`tests/`](tests/) | Test suites, including the PQC suite and HSL v1 tests |
| [`roadmap/`](roadmap/) | Development roadmap and TRL (Technology Readiness Level) progression |

## Quick start

### Prerequisites

- Git 2.40+
- Python 3.10+
- For the PQC suite: liboqs 0.16.0 and liboqs-python 0.16.0.2. Without them the PQC suite is skipped locally; with `HUBSTRY_REQUIRE_PQC=1` (as in CI) a missing backend is a failure.

### Clone and run

```bash
git clone https://github.com/guilherme-machado-ceo/hubstry-security.git
cd hubstry-security

# General test suite
python -m pytest tests/ --ignore=tests/pqc -v

# PQC suite (requires liboqs 0.16.0 and liboqs-python 0.16.0.2)
HUBSTRY_REQUIRE_PQC=1 python -m pytest tests/pqc -v

# HSL Channel v1 suite (hash-pinned dependencies; see tests_channel/README.md)
python -m pip install --require-hashes --only-binary=:all: -r tests_channel/requirements.txt
python -m pytest -q -rs tests_channel

# Laboratory tests
python -m pytest tests/lab -q

# HSL Auth v1 demonstration
python hsl/hsl_auth_v1.py
```

## Next milestones

1. **Comparison against TLS 1.3:** bytes on the wire and round trips for TLS 1.3 hybrid (X25519MLKEM768) with an ML-DSA-65 X.509 chain, TLS 1.3 hybrid with a single pinned certificate, and HSL Auth v3 + HSL Channel v1, under emulated network conditions in CI.
2. **Gate A campaigns:** real NEG-01, NEG-02 and GA-05 executors and the qualification-07/08 campaigns in the Digital Laboratory Twin.
3. **Formal model of HSL Auth v3 + HSL Channel v1**, to be reviewed by an independent specialist.
4. **Code-level formal verification (future work, not yet done):** property-based testing and fuzzing of the implementation against the specification, a computational security proof, and verification that ties the model directly to the code.

Dates for these milestones will be set after technical validation; the roadmap history is in [roadmap/2026-2027.md](roadmap/2026-2027.md).

## Ecosystem and compliance

Hubstry Security is part of the Hubstry research ecosystem:

| Repository | Role |
|---|---|
| [hubstry-hale-ecosystem](https://github.com/guilherme-machado-ceo/hubstry-hale-ecosystem) | HALE mathematical framework |
| [iot-protocol-hubstry](https://github.com/guilherme-machado-ceo/iot-protocol-hubstry) | IoT protocol research |
| [qualia-hub-ecosystem](https://github.com/guilherme-machado-ceo/qualia-hub-ecosystem) | Qualia Hub platform |
| [hubstry-security](https://github.com/guilherme-machado-ceo/hubstry-security) | This cybersecurity platform |

Frameworks mapped in [compliance/](compliance/):

- **NIS2** — EU network and information security measures (Directive (EU) 2022/2555)
- **LGPD** — Lei Geral de Proteção de Dados (Brazil, Law 13.709/2018)
- **NIST CSF 2.0** — Cybersecurity Framework v2.0 (2024)
- **ISO/IEC 27001:2022** — Information Security Management System
- **OWASP ASVS 4.0** — Application Security Verification Standard

## Pilots and corporate evaluation

**Hubstry Deep Tech** is a pre-seed startup focused on evidence-based post-quantum readiness. We run technical diagnostics and post-quantum impact tests on isolated test benches, with test data only, aligned with NIST IR 8547. This repository is published under **CC BY-NC-SA 4.0**; corporate evaluation and technical pilots are available on request.

Contact: **guilhermemachado.ceo@hubstry.dev**

## Separate research track: HALE and quantum

This track is independent of the cryptographic security of HSL, which rests only on the standards listed above. The project originates in **HALE** (Harmonic Addressing & Labeling Equation), the mathematical framework developed by Hubstry Deep Tech since 2023, which studies rational harmonic subdivisions of a fundamental frequency *f0*. The name HSL (Harmonic Security Layer) comes from that line. In HSL Auth v1, *f0* and the harmonic phases are protocol context, not secrets; HSL Auth v2, v3 and HSL Channel v1 do not use them for security. The quantum-research track in [`quantum/`](quantum/) is a research record; it makes no claim of quantum security or quantum advantage (see [`docs/STATUS.md`](docs/STATUS.md)).

## Resumo em português

A **Hubstry Security Platform** é uma plataforma experimental de pesquisa para a migração à criptografia pós-quântica, com desenvolvimento orientado a evidência. Toda a segurança criptográfica se apoia apenas em padrões publicados (NIST FIPS 203, 204 e 205, X25519, HKDF-SHA-256 e AES-256-GCM); nenhuma primitiva nova é proposta.

Novos resultados: **HSL Auth v3**, troca de chaves híbrida (ML-KEM-768 + X25519) com autenticação mútua por ML-DSA-65 e chaves públicas fixadas fora de banda, sem X.509; **HSL Channel v1**, camada de registros AES-256-GCM sobre TCP, com 818 testes, dos quais 750 são vetores do NIST (conformidade funcional, não certificação FIPS) e um é a integração real com a v3; e o laboratório `lab/hsl_v2_dlt`, com os itens R01 e R03 do Gate A implementados. O Gate A não está declarado e o TRL 4 não está estabelecido. Não há modelo formal da v3 nem do canal, nem auditoria externa. **Uso apenas em bancada isolada, com dados de teste; não usar em produção nem com dados reais.**

Resultados anteriores: provedor experimental com os três padrões pós-quânticos do NIST (ML-KEM-768, ML-DSA-65 e SLH-DSA), com 19 testes reproduzidos de forma independente; handshake HSL Auth v1 com 62 testes, especificação formal e verificação simbólica com o ProVerif (autenticação mútua no modelo Dolev-Yao), e com os achados H-1, H-5 e H-6, identificados na revisão da especificação e do código, corrigidos e cobertos por testes de regressão; trilha de pesquisa quântica com 136 testes em três ambientes; catálogo de 14 vetores de ataque; e mapeamento regulatório (NIS2, LGPD, NIST CSF 2.0, ISO/IEC 27001). Três verificações automáticas são obrigatórias antes de qualquer alteração entrar na versão principal, e a verificação formal roda a cada mudança na especificação, nos modelos ou no código de referência. A titularidade e o inventário de ativos estão em [`docs/IP.md`](docs/IP.md).

A **Hubstry Deep Tech** é uma startup pré-seed. Avaliação corporativa e pilotos técnicos em bancada isolada, sob consulta: **guilhermemachado.ceo@hubstry.dev**. A linha HALE e a trilha quântica são pesquisa separada, independente da segurança criptográfica do HSL.

## Maturity and limitations

Current technical status, non-claims and historical records: [`docs/STATUS.md`](docs/STATUS.md). TRL assessment: [`docs/TRL.md`](docs/TRL.md) — system-level TRL 4 is not yet established; component results are tracked separately from protocol and laboratory validation. HSL Auth v3 and HSL Channel v1 have no formal model and no external review. The formal verification of HSL Auth v1 applies to the symbolic model and its documented assumptions; it is not a verification of the Python code nor a computational proof, and finding H-7 (state created before authentication) remains open — see the [specification](docs/specs/hsl-auth-v1-spec.md), sections 10 and 12.5.

## Security, contributing and license

- **Security:** report vulnerabilities as described in [SECURITY.md](SECURITY.md).
- **Contributing:** see [CONTRIBUTING.md](CONTRIBUTING.md).
- **License:** [CC BY-NC-SA 4.0](LICENSE) (non-commercial use). Corporate evaluation terms are available on request.
- **Ownership and asset inventory:** [docs/IP.md](docs/IP.md).

---

<div align="center">

**Hubstry Deep Tech** · Pre-seed startup · Founded in 2023 · Brazil

[hubstry.dev](https://www.hubstry.dev) · [LinkedIn](https://www.linkedin.com/in/guilhermegoncalvesmachado)

</div>
