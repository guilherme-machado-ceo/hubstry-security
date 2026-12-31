# Proveniência

- Workflow `besu-pq-bench.yml`, execução 52950653774, na main em `aced48e`, 31/12/2026, runner `ubuntu-24.04` (AMD EPYC 7763).
- Artefato 18325060159, `besu-pq-52950653774-1`, digest `sha256:6161a54cba27cf4265660207d9e3a109b0bde04e76d41485468d3197c3c70222`.
- Estes arquivos foram reconstruídos da cópia em base64 impressa no log do job. O pacote reconstruído tem SHA-256 `ddab071a14605e5cc8287ea738c4dc59c6802d1a67add0de66165213d5016928`, igual ao impresso no log, e `sha256sum -c SHA256SUMS` passa.
- Inclui os 100 corpos RPC brutos em `blocks/`. Com eles, `python3 -m bench.besu_pq.test_measure docs/research/evidence/besu-pq-run-52950653774` confere também cada resposta.
