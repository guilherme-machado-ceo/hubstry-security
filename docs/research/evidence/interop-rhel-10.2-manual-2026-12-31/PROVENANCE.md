# Proveniência

Execução **manual**, feita pelo proprietário do repositório no próprio notebook. Não é execução de CI.

- Data: 31/12/2026.
- Sistema: Red Hat Enterprise Linux release 10.2 (Coughlan), no WSL 2 do Windows.
- OpenSSL: `openssl-3.5.8-2.el10_2.x86_64`. Na execução do UBI 10 era o 3.5.10.
- Comando: `bash ~/interop-final/rhel102-vectors/verify.sh`, com o pacote do artefato 18363083835 (SHA-256 do ZIP `2e2c521d278a35607e0703b7a4b089c9e54c66a04ab1bdbb95271bc2ce4e0085`), preservado em `../interop-ubi10-run-53048597085/`.
- Resultado: 92 de 92, falhas: 0. São 23 assinaturas válidas aceitas e 69 casos negativos recusados.

`verify-output.txt` é a saída copiada do terminal, sem as linhas do prompt.

## Limites

- Cobre um só sentido: o OpenSSL confere assinaturas ML-DSA-65 e SLH-DSA-SHA2-128s feitas pela liboqs. Não cobre ML-KEM-768 nem assinaturas feitas pelo OpenSSL.
- A saída não registra o SHA-256 do pacote usado. O vínculo com o artefato é declaração do proprietário, que forneceu o ZIP com esse SHA-256.
- A saída não foi gerada nem assinada por um sistema independente.
- No WSL 2, o kernel é o da Microsoft. O `openssl` usado é o pacote da Red Hat.
