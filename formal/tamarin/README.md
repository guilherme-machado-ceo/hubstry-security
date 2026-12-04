# Tamarin — HSL Auth v2 (M2-F)

## Escopo

Os modelos representam o protocolo HSL Auth v2 no modelo simbólico Dolev-Yao. Eles não verificam o código Python, o parser de bytes, ML-DSA-65 concreto, liboqs, disponibilidade, relógios, expiração, reinício ou canais laterais.

O modelo principal usa estado linear (`I_Pending`, `R_Pending`, `ReplayLock`) e o registro por `digest(M1)`, em que `M1` contém versão, tipo, algoritmo, identidade declarada, slot, nonce e timestamp. O transcript contém os 14 campos definidos na especificação. O modelo usa assinaturas **determinísticas** ideais (`sign(m,sk)`). Isso preserva a verificação e os domínios `l_resp`/`l_ver`, mas não demonstra unicidade de assinaturas de ML-DSA-65 real nem modela sua aleatoriedade.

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

`main-attempt-05-executable` é uma execução válida, sem avisos de wellformedness, que encontrou um traço de handshake honesto A→B em 38 s. `main-attempt-06-all` foi encerrada pelo ambiente após 277 s (exit 137); `main-attempt-07-p1` e `main-attempt-08-p2` atingiram seus limites de 120 s. Portanto, somente a alcançabilidade indicada é OBSERVED nesta entrega; as consultas de correspondência não devem ser lidas como provas concluídas.

As primeiras versões dos controles preservadas em `results/nonatomic-attempt-01-duplicate.*` e `results/noverify-attempt-01-p2.*` documentam tentativas exploratórias. A segunda contém avisos de wellformedness, e a primeira atingiu timeout. Elas são evidência de impedimento, não de contraexemplo ou propriedade verificada. Consulte o relatório científico para a interpretação e limitações.
