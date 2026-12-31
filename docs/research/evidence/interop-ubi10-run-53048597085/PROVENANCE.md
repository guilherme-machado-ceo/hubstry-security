# Proveniência

- Workflow `interop-ubi10.yml`, execução [53048597085](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/53048597085), no PR #63, commit `d5f0b4627085e7dca16c5a31f1b2f4232cd5da1e`, 31/12/2026, runner `ubuntu-24.04`, contêiner UBI 10 (`sha256:4899a49568276cc5dfbf1e5baf0dab25668c9cedf8b4944963e1a872c8c8a02b`).
- Artefato 18363083835, `interop-ubi10-evidence`, SHA-256 do ZIP `2e2c521d278a35607e0703b7a4b089c9e54c66a04ab1bdbb95271bc2ce4e0085`. O GitHub o apaga em 31/03/2027.
- Os 153 arquivos foram extraídos do ZIP baixado pelo proprietário, depois de conferido esse SHA-256. Nenhum foi alterado. `SHA256SUMS` cobre os 153; este arquivo e o próprio `SHA256SUMS` foram acrescentados depois.
- Resultado: 305 casos aprovados, 0 reprovados, 0 ignorados. Os limites estão em `evidence.json`, campos `limits` e `secret_scan`.
- O pacote contém só material público de teste: chaves públicas, mensagens e assinaturas. As chaves privadas foram descartadas na execução.
- Cada execução gera chaves novas. Esta foi preservada porque seus vetores são os da conferência manual no RHEL 10.2, em `../interop-rhel-10.2-manual-2026-12-31/`.
- O merge do PR #63 (`f2709a3727b877e6c4f13c8e4747c8fae20c569f`) tem conteúdo idêntico ao de `d5f0b46`. A execução dele na `main`, [53050093935](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/53050093935), também registrou 305 aprovados (artefato 18364434251, SHA-256 `176860b8216608b9bc2d87d0df85ca8a8ba48d8d2061c19aea1e612ad51d4c1a`, não copiado).

Conferência, nesta pasta: `sha256sum -c SHA256SUMS`. Assinaturas, com OpenSSL 3.5 em `/usr/bin/openssl`: `bash rhel102-vectors/verify.sh`.
