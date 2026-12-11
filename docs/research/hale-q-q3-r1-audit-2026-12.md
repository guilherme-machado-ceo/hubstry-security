# HALE-Q3-R1-AUD — Auditoria matemática independente da PR #45

**Status final: COMPLETO** (A1–A8 verificados; itens fora de A1–A8 não foram auditados, ver §5).

## 0. Identificação

| Item | Valor |
|---|---|
| Head original auditado | `67699cffda0dfff5a8eb1ea89959b00fe5b515bd` |
| Relatório auditado | `docs/research/hale-q-q3-r1-2026-12.md` (não alterado) |
| Branch atualizada | merge de `origin/main` `3650eb3` em `30b23de`, sem conflitos, sem rebase nem force-push; `67699cf` preservado no histórico |
| Rota própria | `tests/test_qrac_audit_independent.py`, commit `900bbb8` |
| CI | run `48815676356`, job `general tests` `150090593712` (1322 passed, 7 skipped); syntax, pqc e CodeScene ✅ |
| Digest da auditoria | `e468c7250cfbd6f32d4c9fae5a920ace8fc2c656463bda0ed333ab3f7f59cbc5` (bloco `HALE_Q3_AUD`) |
| Natureza | Segunda rota computacional **assistida por IA** (Claude). **Não** é revisão matemática humana nem validação externa. |

A rota própria não importa `quantum/qrac_balanced.py` nem `tests/test_qrac_balanced.py`. `quantum/harmonic_state.py` é usado só para comparar vetores de Bloch e para montar as matrizes densidade da rota de Helstrom direta (A1).

Componentes construídos de forma independente:
- **Estados exatos.** `cos`/`sin` de `2πk/n` são obtidos como potências de uma raiz primitiva `ω = c + i·s` em `Q(√d)[i]`. A raiz é reconhecida por busca em `(a + b√d)/4` e checada exatamente (`ωⁿ = 1`, `ωᵏ ≠ 1` para `0 < k < n`).
- **Enumeração.** Feita pelos padrões de sinais: `x₀` balanceado e, depois, `x₁` com `n/4` uns em cada nível de `x₀`. É um método distinto do recursivo original.
- **Comparações exatas.** `‖16·S_j‖² = R + Q√d`, com `R, Q` inteiros. Cada comparação `√M₀ + √M₁` contra `√K` é decidida por quadratura com sinais em `Q(√d)`, com aritmética de `Fraction`.

Classificação: **EXATO** (inteiros, racionais, `Q(√d)`), **NUMÉRICO** (float64, tolerância declarada), **NÃO VERIFICADO**.

## 1. Veredictos por item

| Item | Veredicto | Classe | Base |
|---|---|---|---|
| A1 Fórmula `P = 1/2 + (‖S₀‖+‖S₁‖)/(4n)` | CONFIRMADO | dedução conferida analiticamente; concordância NUMÉRICA | §1.1 |
| A2 Limite clássico 3/4 | CONFIRMADO | EXATO | 256 estratégias, `Fraction` |
| A3 Cota `cos²(π/8)` | CONFIRMADO | argumento conferido; EXATO por rotulação para n = 4, 8, 12 | §1.3 |
| A4 n = 4 | CONFIRMADO | EXATO | 24/24 em 3/4; equatorial 8 + 16 |
| A5 n = 8 e 12 | CONFIRMADO | máximos, mínimos, contagens e ótimos EXATOS; P médio NUMÉRICO | §3 |
| A6 Primeiro momento | CONFIRMADO | EXATO | seis valores |
| A7 Afirmação central | CONFIRMADA | EXATA | sinal exato classe a classe |
| A8 Revisão do código | sem erro bloqueante; 2 menores, 4 editoriais | leitura | §4 |

### 1.1 A1
A dedução do relatório (§2) foi conferida:
- Numa rotulação balanceada, condicionado a `x_j = b`, cada um dos `n/2` estados com `x_kj = b` sai com probabilidade `2/n`.
- Com `ρ_k = (I + b_k·σ)/2` e `Σ s_k = 0`, vale `ρ̄⁰_j − ρ̄¹_j = (S_j·σ)/n`, de autovalores `±‖S_j‖/n` e norma-traço `2‖S_j‖/n`.
- Helstrom com priors 1/2 dá `P_j = 1/2 + ‖S_j‖/(2n)`; a média em `j` dá a fórmula.

**NUMÉRICO:** rota direta por matrizes densidade com norma-traço via valores singulares (SVD), em todas as rotulações dos seis casos. Desvio máximo: `0` (n = 4), `1,1·10⁻¹⁶` (n = 8), `≤ 2,2·10⁻¹⁶` (n = 12); tolerância `1e-12`.

### 1.2 A2 — hipóteses do limite clássico
1. Mensagem: um único bit clássico de Alice para Bob.
2. Entradas `x = (x₀, x₁)` uniformes em `{0,1}²`.
3. Bit pedido `j` uniforme, revelado a Bob só depois do envio e desconhecido por Alice.
4. Nenhum outro recurso: sem canal lateral, sem emaranhamento e sem segunda mensagem. A aleatoriedade, privada ou compartilhada, é permitida, mas só mistura estratégias.

**Argumento.**
- Estratégia determinística = codificador `f: {0,1}² → {0,1}` (16) mais decodificadores `g₀, g₁: {0,1} → {0,1}` (4 × 4 = 16), num total de 256.
- O sucesso é linear na distribuição sobre as estratégias, então nenhuma mistura supera o máximo determinístico.

**EXATO:** máximo `3/4` sobre as 256 estratégias (`Fraction`).

### 1.3 A3
`(−1)^{x_k0} + (−1)^{x_k1}` vale `±2` nos rótulos 00 e 11 e `0` nos demais. Logo `S₀ + S₁` tem `n/2` termos de norma 2, com `‖S₀ + S₁‖ ≤ n`, e o mesmo vale para `S₀ − S₁` (rótulos 01 e 10).

Pelo paralelogramo, `‖S₀‖² + ‖S₁‖² ≤ n²`. Por Cauchy–Schwarz, `‖S₀‖ + ‖S₁‖ ≤ √2·n`, isto é, `P ≤ 1/2 + √2/4 = cos²(π/8)`. O argumento está correto.

**EXATO:** `‖16(S₀ ± S₁)‖² ≤ 256n²` em toda rotulação e nenhuma classe acima de `cos²(π/8)`, para n = 4, 8, 12.

## 2. Afirmação central (A7)
- **Referência:** `P < 3/4` estritamente em **todas** as 2.520 (n = 8) e 369.600 (n = 12) rotulações balanceadas. Em n = 4, `P = 3/4` em todas as 24. **EXATO**: sinal de `√M₀ + √M₁ − 16n` decidido em `Q(√d)`.
- **Equatorial:** excede 3/4 em 8 (n = 4), 208 (n = 8) e 2.184 (n = 12) rotulações. **EXATO**.
- O escopo é o mesmo do relatório: rotulações balanceadas, escolha uniforme dentro do rótulo, Helstrom por bit e n ∈ {4, 8, 12}.

## 3. Tabela comparativa (A4, A5, A6)

Os valores declarados vêm do relatório original, §5. Os valores recalculados vêm do bloco `HALE_Q3_AUD`.

| n | Cod. | P mín. decl. → recalc. | P máx. decl. (forma) → recalc. | P médio decl. → recalc. | `>`/`=`/`<` 3/4 | Ótimas | E‖S_j‖² |
|---|---|---|---|---|---|---|---|
| 4 | ref. | 0,75 → 0,75 (EXATO, 24) | 3/4 → igual (EXATO) | 0,75 → 0,75 | 0/24/0 ✓ | 24 ✓ | 4 ✓ |
| 4 | eq. | 0,6767766952966369 → igual; `1/2+√2/8` EXATO (16) | `1/2+√2/4` → EXATO | 0,7357022603955158 → igual | 8/0/16 ✓ | 8 ✓ | 16/3 ✓ |
| 8 | ref. | 0,5258883476483184 → igual; `7/16+√2/16` EXATO (16) | `9/16+√2/8` → EXATO | 0,6502097891352847 → igual | 0/0/2520 ✓ | 64 ✓ | 48/7 ✓ |
| 8 | eq. | 0,5 → 0,5 EXATO (24) | `1/2+√(16+8√2)/16` → EXATO | 0,6678599587756692 → igual | 208/0/2312 ✓ | 16 ✓ | 64/7 ✓ |
| 12 | ref. | 0,5 → 0,5 EXATO (48) | `2/3+√3/24` → EXATO | 0,6189930806992223 → igual | 0/0/369600 ✓ | 96 ✓ | 108/11 ✓ |
| 12 | eq. | 0,5 → 0,5 EXATO (168) | `1/2+√(32+16√3)/24` → EXATO | 0,6347198545908629 → igual | 2184/0/367416 ✓ | 24 ✓ | 144/11 ✓ |

Como ler a tabela:
- **Contagens entre parênteses** = rotulações exatamente no mínimo. São dados novos, não declarados no relatório original.
- **Máximos.** Para cada um, verificou-se exatamente que nenhuma classe excede `√K` e quantas o igualam, com `K = (64n(P − 1/2))²` derivado da forma declarada. sympy não está no ambiente de CI, por isso usou-se aritmética própria em `Q(√d)`.
- **P mín. e P máx. float, P médio:** NUMÉRICO, tolerância `1e-12`. Os floats impressos coincidem dígito a dígito com o relatório.
- **E‖S_j‖²:** EXATO, como média racional de `M_j/256` sobre todas as rotulações. `‖Σb_k‖² = n²/4` na referência e `0` no equatorial. Os seis valores coincidem com `(n² − ‖Σb_k‖²)/(n−1)`.

Hashes também conferidos (EXATO, mesma convenção de bytes):
- **Enumerações** (`uint8`, lexicográfica): `efc07edf…`, `fa371257…`, `4199e8e3…`, iguais aos declarados.
- **Conjuntos ótimos:** os seis SHA-256 da §6 do relatório coincidem.
- **Primeira rotulação ótima:** coincide nos cinco casos listados na §5. Para n = 4 referência, o relatório diz "todos os 24".

## 4. Achados (A8 e consistência)

| # | Severidade | Achado |
|---|---|---|
| 1 | menor | **"Ordem exata" é assistida por float.** `_levels` ordena primeiro por float e só compara exatamente dentro de agrupamentos com diferença ≤ `CLUSTER_GAP = 1e-9`. A ordem entre agrupamentos é decidida por float, com margem muito acima do erro de arredondamento; é confiável, mas não é estritamente "exata" como diz a §4 do relatório. O ótimo e o sinal contra 3/4 não são afetados: foram confirmados aqui exatamente. |
| 2 | menor | **Dependências compartilhadas.** Todas as rotas, as originais e esta, compartilham o modelo do cenário (escolha uniforme dentro do rótulo, Helstrom por bit) e a fórmula `b_k = (sinθcosθ, sin²θ, cosθ)`. A rota Helstrom original e a A1 desta auditoria usam `harmonic_state`. Um erro de modelagem do cenário não seria detectado por nenhuma delas. Os valores declarados foram transcritos manualmente do relatório para este teste. |
| 3 | editorial | **Convenção de quadrantes.** `q = ⌊4k/n⌋` usa intervalos semiabertos `[qπ/2, (q+1)π/2)`: os estados de fronteira `k = n/4, n/2, 3n/4` vão para o quadrante seguinte. Como `ρ_{n/4} = ρ_{3n/4}`, dois estados idênticos recebem rótulos de quadrantes distintos (1 e 3) em todo mapa de quadrante. Isso afeta apenas os resultados de quadrante, não o ótimo global, e convém declarar. |
| 4 | editorial | **Ordem dos bits.** `x₀` = primeiro caractere = `label >> 1`. É consistente no módulo, nos testes e nesta auditoria; o hash da enumeração bateu sob a mesma convenção. `P` é invariante à troca de bits, então a convenção não altera nenhum valor de `P`. |
| 5 | editorial | **"Estados de referência HALE-Q"** são a família implementada no repositório (`θ = φ = 2πk/n`). Pelo preflight HALE-Q4-00, ela é inspirada no whitepaper, mas não idêntica à fórmula `h/g` dele. Convém qualificar no relatório. |
| 6 | editorial | **Arredondamento.** "Floats de `P` por operações IEEE com arredondamento correto": cada operação é arredondada corretamente, mas o valor composto não é necessariamente o float mais próximo de `P`. |

Nenhum erro matemático ou de código foi encontrado que altere resultados declarados.

## 5. Limitações
- **Natureza da rota.** É uma segunda rota computacional assistida por IA, escrita por outra sessão do mesmo modelo de IA que auxiliou a implementação original. Não substitui revisão matemática humana nem validação externa.
- **Não verificados aqui** (fora de A1–A8):
  - número de classes e de níveis (1/27/1.148; 2/21/208 → 1/24/1.099; 2/18/176), porque esta rota agrupa por par ordenado `(M₀, M₁)`;
  - resultados de quadrante (tabela de posições);
  - menores separações float entre níveis;
  - o hash de resultados completos e o digest originais;
  - a contagem de testes do relatório original.
- **Exatidão:** sympy indisponível no CI (`requirements-quantum.txt` só tem numpy). As formas exatas foram conferidas com aritmética própria em `Q(√2)` e `Q(√3)`.
- **Escopo:** n ∈ {4, 8, 12} e a família de cenário do relatório. Nenhuma alegação sobre outros n, originalidade, vantagem quântica, hardware ou TRL.

## 6. CI e tempo
- Run `48815676356`, commit `900bbb8` (merge de teste do GitHub sobre a PR). Job `general tests`: 15:37:40–15:38:30 UTC, cerca de 50 s, com 1322 testes no total.
- Esta rota: 37 testes aprovados.
- Tempos da rota: enumeração n = 12 em 0,55 s; avaliação n = 12 em 0,51 s (equatorial) e 0,67 s (referência).
- Para conferir: `gh run view 48815676356 --log | sed -n '/HALE_Q3_AUD BEGIN/,/HALE_Q3_AUD END/p'`.
