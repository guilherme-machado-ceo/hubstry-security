# Tamarin — HSL Auth v2 (M2-F)

## Escopo

Os modelos representam o protocolo HSL Auth v2 no modelo simbólico Dolev-Yao. Eles não verificam o código Python, o parser de bytes, ML-DSA-65 concreto, liboqs, disponibilidade, relógios, expiração, reinício ou canais laterais.

O modelo principal usa estado linear (`I_Pending`, `R_Pending`, `ReplayLock`) e o registro por `digest(M1)`, em que `M1` contém versão, tipo, algoritmo, identidade declarada, slot, nonce e timestamp. O transcript contém os 14 campos definidos na especificação. Os três modelos usam assinatura ideal **aleatorizada** `sign(m,sk,r)` e a action `Eq(verify(m,sig,pk),ok)`, limitada pela restriction `equality`; não há `Eq` em premissas. A abstração permite assinaturas simbólicas distintas para o mesmo corpo, mas não prova SUF-CMA, maleabilidade concreta ou ML-DSA-65 computacional.

A main M4 adiciona quotas globais/por identidade, `occupancy()` e rejeições locais antes de criar estado ou emitir mensagens. O Tamarin não modela essas quotas, expiração ou disponibilidade. A correspondência DERIVED limita-se aos traços M4 admitidos **antes de qualquer readmissão após expiração**: sob configuração fixa, relógio monotônico e ausência de falha/reentrada não modelada, os ramos M4 de rejeição não adicionam aceitações nesse recorte. O modelo não justifica uma inclusão irrestrita através de expiração, limpeza e readmissão.

## Requisitos e instalação temporária

A execução registrada usou Tamarin Prover 1.12.0 e Maude 3.5.1 no Amazon Linux 2023 x86_64. Não havia Tamarin ou Maude pré-instalados.

O script `run_tamarin.sh` baixa a cada execução, valida SHA-256 e extrai em `mktemp`; não instala dependência permanente no repositório ou no sistema:

```bash
bash formal/tamarin/run_tamarin.sh MODEL PREFIX LEMMA_OR_ALL WALL_LIMIT_SECONDS
```

Fontes oficiais e hashes:

- Tamarin 1.12.0: <https://github.com/tamarin-prover/tamarin-prover/releases/download/1.12.0/tamarin-prover-1.12.0-linux64-ubuntu.tar.gz>, SHA-256 `201be06f469e47cff554df6ca93db8366fc2c69d70c61fcbd1370a1074b469c6`.
- Maude 3.5.1: <https://github.com/maude-lang/Maude/releases/download/Maude3.5.1/Maude-3.5.1-linux-x86_64.zip>, SHA-256 `72ed1ca87e3b3d0dfc6ee1436baf154bf04c45ff97d521bec040c5e8dfc8f92c`.

## Comandos de reprodução

```bash
# Alcançabilidade observada do handshake A -> B
bash formal/tamarin/run_tamarin.sh formal/tamarin/hsl_auth_v2.spthy repro-main-reach executable_honest_handshake_a_b 120

# Uma tentativa limitada para todas as consultas do modelo principal
bash formal/tamarin/run_tamarin.sh formal/tamarin/hsl_auth_v2.spthy repro-main-all all 600

# Consultas isoladas de P1 e P2
bash formal/tamarin/run_tamarin.sh formal/tamarin/hsl_auth_v2.spthy repro-p1 p1_a_accepts_only_corresponding_b 120
bash formal/tamarin/run_tamarin.sh formal/tamarin/hsl_auth_v2.spthy repro-p2 p2_b_accepts_only_corresponding_a 120

# Controles negativos
bash formal/tamarin/run_tamarin.sh formal/tamarin/control_v2_nonatomic_replay.spthy repro-nonatomic duplicate_replay_registration_exists 600
bash formal/tamarin/run_tamarin.sh formal/tamarin/control_v2_no_verify.spthy repro-noverify p2_fails_without_m3_verification 600
```

Cada execução grava `<PREFIX>.stdout`, `<PREFIX>.stderr` e `<PREFIX>.metadata` em `formal/tamarin/results/`. O arquivo metadata contém hash do modelo, comando, versões, origem, hashes de download, código de saída, limite e tempo. As saídas históricas desta missão estão versionadas nesse diretório.

## Estado das evidências versionadas

As tentativas anteriores continuam preservadas. Após o saneamento M2-F-R, `r-main-02-wellformed.*`, `r-nonatomic-02-wellformed.*` e `r-noverify-02-wellformed.*` confirmam **wellformedness sem warnings** e `Setup` alcançável nos três modelos. `r-main-03-a-b.*` e `r-main-04-b-a.*` observaram handshakes honestos nos dois sentidos em 25 s e 26 s. As consultas de C e variantes de M1 excederam 90 s; os controles negativos foram encerrados com exit 137 em tentativas paralelas ou timeout em tentativa serial. Exit 137 é um impedimento observado, não diagnóstico confirmado de OOM.

Assim, a alcançabilidade A→B e B→A é OBSERVED. Entre P3, somente `p3_response_signature_cannot_be_accepted_as_verify` foi verificada; as demais consultas P3 continuam inconclusivas. Entre P4, somente `p4_replay_registration_unique` foi verificada, com interpretação DERIVED da restriction e atomicidade do modelo; as consultas de consumo de `I_Pending` e `R_Pending` não foram concluídas. A consulta de variantes M1 excedeu o limite e, além disso, sua fórmula não liga explicitamente `d1`/`d2` ao nonce e timestamps emitidos, portanto não caracteriza R-01 de modo suficiente. Os controles negativos seguem inconclusivos e não permitem inferir ausência de ataques. Consulte o relatório científico para a classificação completa.
