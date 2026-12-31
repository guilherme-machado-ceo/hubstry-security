# Proveniência

- Workflow `besu-tls-probe.yml`, execução 52950656353, na main em `aced48e`, 31/12/2026, runner `ubuntu-24.04`.
- Artefato 18324660646, `besu-tls-probe-52950656353-1`, digest `sha256:dd55bc432c063dd2bb0d9c96883917c1fc3d93267e613b7be34646d13b1adcb0`.
- Estes arquivos foram reconstruídos da cópia em base64 impressa no log do job. O pacote reconstruído tem SHA-256 `7f4fae3106d7e2f63a8ed44e3df3047073111a5741fa69f32eca4309db57f7cf`, igual ao impresso no log.
- Os `probe-*.txt` contêm o certificado público de teste, gerado na execução e válido por um dia. Nenhuma chave privada está no pacote: o script confere isso antes de terminar.
- **Sanitização.** Esta execução é anterior à limpeza automática. Antes da publicação, `bench/besu_tls/sanitize.py` substituiu por `[removed]` o Session-ID, a Master-Key e o ticket de sessão de uma sessão de teste descartável. Só `probe-besu-tls12.txt` foi alterado (15 linhas). A classificação dos oito arquivos é a mesma antes e depois. Por isso o SHA-256 de `probe-besu-tls12.txt` não coincide com o do pacote original; `SHA256SUMS` nesta pasta descreve o conteúdo publicado.
