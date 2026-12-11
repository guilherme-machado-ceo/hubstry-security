# HALE-Q4-00 — Robustez binária de famílias HALE-Q sob despolarização e desfasamento

**Data:** 2026-12-11
**Base:** `origin/main` `1282148`
**Código:** `quantum/hale_q_robustness.py`, `tests/test_hale_q_robustness.py`
**Evidência:** bloco `HALE_Q4_00` no log do job `general tests` do CI (GitHub Actions). Nenhum teste ou simulação foi executado localmente.

Rótulos epistêmicos: DERIVED (dedução matemática), OBSERVED (valor no log do CI), HYPOTHESIS, DOCUMENTARY_LIMITATION, NOT_TESTED.

## 1. Procedência e ambiguidade documental

O corpus autoral (privado, não copiado para o repositório) define em HALE-Q v1.0, Sec. 2.1, o estado
`cos(θ/2)|0⟩ + e^{iφ} sin(θ/2)|1⟩` com `θ = π·h(r)`, `φ = 2π·g(r)`, `h(r) = 1 − 1/r`, `g(r) = r mod 1`, e escreve o argumento como `f₀/n`, isto é, uma frequência onde se espera uma razão.

**Conferência de procedência (2026-12-11).** Na revisão documental assistida por ChatGPT, foram conferidas diretamente as fórmulas da Sec. 2.1 e as regras de endereçamento e normalização `frequency/f₀` da Sec. 4.1 no whitepaper HALE-Q v1.0 de outubro de 2025, disponibilizado pelo pesquisador principal. A transcrição acima e as regras de bit abaixo correspondem ao texto consultado. O corpus permanece privado.

**DOCUMENTARY_LIMITATION.** A Sec. 2.1 usa uma frequência como argumento de funções descritas como razões; a Sec. 4.1 usa uma razão normalizada. Nenhuma leitura é tratada como canônica; ambas são reportadas separadamente. A decisão interpretativa permanece com o pesquisador principal.

| Família | Definição | Índices | Procedência |
|---|---|---|---|
| E-lit | `r = 1/k` | `k = 1..n` | v1.0 Sec. 2.1 com `f₀ = 1`; o protocolo Sec. 4.1 usa a mesma razão `frequency/f₀` |
| E-ratio | `r = k` | `k = 1..n` | mesma fórmula, leitura de razão harmônica |
| E-repo | `θ_k = 2πk/n`, fase `e^{iθ_k}` | `k = 0..n−1` | `quantum/harmonic_state.py`; **inspirada no paper, não idêntica** |
| equatorial | `(|0⟩ + e^{2πik/n}|1⟩)/√2`, `k = 0` em `+x` | `k = 0..n−1` | controle com orientação predefinida |

`k` é o índice harmônico (ou de grade) de um estado; `n` é a cardinalidade do conjunto. `D = {1..N}` segue a definição "típica" do divisor em HALE v2.0, Sec. 2.1.

Fora de escopo por falta de definição no corpus: Shruti (λᵢ ausentes), Maqam (δ|m_context⟩ indefinido), QHT, d_harmonic, criptografia, estados de Bell harmônicos e preservação de emaranhamento.

## 2. Canais e grade

- Despolarização: `D_p(ρ) = (1 − p)ρ + p·I/2`; Bloch `r → (1 − p) r`.
- Desfasamento: `Z_p(ρ) = (1 − p/2)ρ + (p/2)·ZρZ`; `(x, y) → (1 − p)(x, y)`, `z` inalterado.

Nos dois canais, `p = 0` é a identidade. Em `p = 1`, a despolarização leva a `I/2` e o desfasamento é completo (`ρ → diag ρ`).

Grade `p ∈ {0, 1/4, 1/2, 3/4, 1}`: **escolha metodológica deste experimento, não parâmetro autoral.** Tamanhos `n ∈ {4, 8, 12}`.

Métricas binárias: distância de traço `T` por par não ordenado e sucesso de Helstrom equiprovável `1/2 + T/2`. As métricas reportadas são:
- `t_min_all_pairs`, que inclui pares fisicamente idênticos;
- `t_min_distinct` e `t_mean_distinct`, somente sobre pares de raios distintos;
- `helstrom_worst_distinct`;
- `collapsed_distinct_pairs`: pares distintos em `p = 0` que ficam indistinguíveis por causa do ruído.

Essa separação distingue a **degenerescência do endereçamento**, já presente sem ruído, da **perda causada pelo ruído**.

## 3. Resultados

### 3.1 Degenerescência sem ruído (OBSERVED; DERIVED onde indicado)

| Família | n=4 | n=8 | n=12 | Pares duplicados |
|---|---|---|---|---|
| E-lit | 2 raios | 2 raios | 2 raios | todos os pares de mesma paridade de `k` |
| E-ratio | 4 | 8 | 12 | nenhum |
| E-repo | 3 | 7 | 11 | `(n/4, 3n/4)` |
| equatorial | 4 | 8 | 12 | nenhum |

- **E-lit (DERIVED).** `θ = π(1 − k)`. Para `k` ímpar o estado é `±|0⟩`; para `k` par é `|1⟩` com fase global. A fase `φ = 2π/k` não tem efeito físico.
  - Na leitura literal, a família tem exatamente dois estados físicos, `|0⟩` e `|1⟩`, para `n ≥ 2`; para `n = 1` existe apenas `|0⟩`.
  - **DERIVED / DOCUMENTARY_LIMITATION:** `θ = π(1 − k)` sai do intervalo polar usual `[0, π]` já em `k = 2`. A fórmula de estado continua matematicamente avaliável, mas isso reforça a ambiguidade interpretativa; não prova que uma leitura específica era pretendida.
  - Os endereços individuais da Sec. 4.1 (bit 0 ↦ `f₀/(2i+1)`, bit 1 ↦ `f₀/(2i+2)`), quando mapeados isoladamente pela fórmula de estado da leitura E-lit, correspondem aos raios da base computacional: bit 0 → `|0⟩`, bit 1 → `|1⟩`.
  - Não há subdivisão microtonal nos estados individuais resultantes. Isso não demonstra a equivalência de toda a sequência de operações, portas, quantização ou decodificação do pseudocódigo autoral, que está **NOT_TESTED**.
- **E-repo (OBSERVED, consistente com Q1b).** A colisão `ρ_{n/4} = ρ_{3n/4}` para `4 | n` é a mesma já registrada em `hale-q-optimal-discrimination-2026-12.md`.
- **E-ratio (DERIVED).** `θ_k = π(1 − 1/k)` é estritamente crescente e `φ = 0`, então a família é injetiva. O pior par sem ruído é `(n−1, n)`, com `T = sin(π/(2n(n−1)))`: 0,1305 / 0,0280 / 0,0119 para n = 4 / 8 / 12. Os estados se acumulam perto de `|1⟩`.

### 3.2 Despolarização (DERIVED + OBSERVED)

**DERIVED.** Para todo par, `T(p) = (1 − p)·T(0)` e `P_Helstrom(p) = 1/2 + (1 − p)·T(0)/2`. Para `0 ≤ p < 1`, a ordenação das distâncias iniciais é preservada: todas sofrem a mesma contração relativa (quando a distância inicial é não nula). As distâncias absolutas podem ser diferentes. Em `p = 1` todos os pares colapsam, com `T = 0` e `P_Helstrom = 1/2`, de modo que todas as famílias empatam. A despolarização é isotrópica e a comparação dessas métricas independe de uma rotação global dos estados.

**OBSERVED.** O teste `test_depolarizing_is_affine` confirma a relação para todos os pares, famílias e `n`, com tolerância de `1e-12`.

`t_min_distinct` em p = 0 → 3/4 (fator 1/4):

| Família | n=4 | n=8 | n=12 |
|---|---|---|---|
| E-lit | 1 → 0,25 | 1 → 0,25 | 1 → 0,25 |
| E-ratio | 0,1305 → 0,0326 | 0,0280 → 0,0070 | 0,0119 → 0,0030 |
| E-repo | 0,7071 → 0,1768 | 0,3827 → 0,0957 | 0,2588 → 0,0647 |
| equatorial | 0,7071 → 0,1768 | 0,3827 → 0,0957 | 0,2588 → 0,0647 |

### 3.3 Desfasamento (OBSERVED)

`t_min_distinct` para `p = 0, 1/4, 1/2, 3/4, 1`, e pares distintos colapsados em `p = 1`:

| Família | n | t_min_distinct | Colapsados em p=1 |
|---|---|---|---|
| E-lit | 4, 8, 12 | 1, 1, 1, 1, 1 (exato) | 0 |
| E-ratio | 4 | 0,1305 · 0,1195 · 0,1109 · 0,1054 · 0,1036 | 0 |
| E-ratio | 8 | 0,0280 · 0,0224 · 0,0172 · 0,0131 · 0,0115 | 0 |
| E-ratio | 12 | 0,0119 · 0,0092 · 0,0066 · 0,0043 · 0,0032 | 0 |
| E-repo | 4 | 0,7071 · 0,625 · 0,5590 · 0,5154 · 0,5 | 0 |
| E-repo | 8 | 0,3827 · 0,3029 · 0,2296 · 0,125 · 0 | 2 |
| E-repo | 12 | 0,2588 · 0,1991 · 0,1418 · 0,0916 · 0 | 4 |
| equatorial | 4, 8, 12 | igual à despolarização | todos (6 / 28 / 66) |

Interpretação (DERIVED a partir da contração de Bloch):
- O desfasamento preserva `z` e só afeta a informação transversal.
  - E-lit (só `z`) fica intacto.
  - A equatorial (só `x, y`) perde tudo em `p = 1`.
  - E-ratio mantém pares distintos porque os `z_k = −cos(π/k)` são distintos.
  - Em E-repo, `k` e `n − k` têm o mesmo `z = cos(2πk/n)` e colapsam em `p = 1`. Os pares colapsados são `(1,7)` e `(3,5)` para n=8; `(1,11)`, `(2,10)`, `(4,8)` e `(5,7)` para n=12. O par `(3,9)` já era duplicado.

### 3.4 Robustez × capacidade de distinguir endereços

Na orientação testada, E-lit conserva seus dois raios distintos sob desfasamento no eixo Z, mas possui apenas dois estados físicos para `n ≥ 2`. E-ratio não colapsa nesse canal, embora suas margens binárias já sejam pequenas sem ruído (`T_min` ≈ 0,012 em n=12). **Resistência ao ruído não deve ser lida como capacidade de endereçamento.** E-lit coincide, como conjunto de raios, com a codificação binária na base computacional. Não se demonstrou vantagem nas métricas binárias por par e nos dois canais avaliados, nem a superioridade geral de uma família sobre outras codificações.

**DERIVED — dependência da orientação do canal (revisão científica).** O desfasamento em Z preserva apenas a componente longitudinal no limite `p = 1`; a ordenação observada depende da orientação relativa entre estados e eixo de ruído, não somente da família. Como ilustração analítica, girando rigidamente a grade equatorial do plano xy para o plano xz, com projeções `z_k = cos(2πk/n)` (ou com sinal global oposto), apenas os pares `(k,n−k)` com `1 ≤ k < n/2` colapsam completamente: `n/2 − 1`, isto é, 1, 3 e 5 para `n = 4, 8, 12`, contra 6, 28 e 66 na orientação xy. Essa ilustração foi levantada na revisão, não integra as tabelas ou o digest do CI original.

Analogamente E-lit é preservada pelo desfasamento em Z porque vive sobre esse eixo. Sob o canal de inversão de bit `(1 − p/2)ρ + (p/2)XρX` em `p = 1` (mistura equiprovável de identidade e X), os dois raios mapeiam para `I/2` e perdem a distinguibilidade. Uma porta X determinística apenas troca os dois estados e preserva a distinção. Trata-se de um exemplo **DERIVED**, não de campanha adicional. Entre os dois canais testados, apenas a despolarização independe da orientação; uma comparação sob desfasamento é válida quando o eixo físico é fixado e declarado, sem generalização para outras orientações.

## 4. Validação (OBSERVED, CI)

Testes em `tests/test_hale_q_robustness.py` (CI verde no commit de código `2595979`, [run 48805497787](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/48805497787), e no SHA anterior à revisão documental `84450a380413bbf4236b19f2f2e4917c7646aa6b`, [run 48805881888](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/48805881888)):
- normalização dos vetores de estado;
- hermiticidade, traço unitário e positividade de todas as matrizes ruidosas (4 famílias × 3 `n` × 2 canais × 5 `p`);
- limites dos canais em `p = 0` e `p = 1`;
- fórmula de Helstrom: o sucesso do projetor na parte positiva de `ρ − σ` coincide com `1/2 + T/2`;
- forma fechada de Bloch para os dois canais, conferida contra autovalores;
- relação afim da despolarização;
- tabela exata de E-lit com `Fraction`, incluindo os valores de Bloch `(0, 0, (−1)^{k−1})`;
- regressão E-repo: amplitudes idênticas a `harmonic_qubit`, com a duplicata `(n/4, 3n/4)` de Q1b;
- injetividade de E-ratio e da equatorial, e o mínimo analítico de E-ratio sem ruído.

O conjunto `tests/` existente continua passando no mesmo job (1199 passed, 7 skipped). Digest SHA-256 dos resultados: `71339fbbfe729b4796aaf257cbbf82d1cd4b86f9d8191d8d72a025de9fbdb0cd`. Os valores são arredondados a 12 casas antes do hash. Ambos os runs citados registraram o mesmo digest e a mesma contagem de testes gerais. O segundo revisor (Claude Chat, em sessão distinta da executora) informou recomputação numericamente concordante por implementação própria, sem importar o código da PR; essa conferência assistida por IA não substitui revisão humana ou externa. A presente revisão documental não altera código, testes, tabelas nem digest.

Aritmética: exata (`Fraction`) para a grade de `p`, para `h`, `g` e para toda a família E-lit. As famílias trigonométricas usam float64, com conferência cruzada por autovalores e tolerância de `1e-12`.

## 5. Limitações e NOT_TESTED

- **NOT_TESTED:** QRAC 2→1. O avaliador `quantum/qrac_balanced.py` (PR #45) não está integrado à `main`.
- **NOT_TESTED:** discriminação global de `n` rótulos sob ruído. Apenas métricas binárias por par foram calculadas.
- **DOCUMENTARY_LIMITATION:** a leitura de `r` e a escolha `D = {1..n}` não são fixadas pelo corpus.
- **HYPOTHESIS (não avaliada):** a afirmação do whitepaper de que "distinções microtonais finas se perdem mais rapidamente". Sob despolarização a perda relativa é a mesma para todos os pares; diferenças absolutas refletem só a separação inicial.
- **NOT_TESTED no CI original:** varredura de orientações, canal X, amortecimento de amplitude e média sobre rotações. Os exemplos derivados da §3.4 servem exclusivamente para delimitar a interpretação.
- Somente canais ideais de um qubit, sem modelo de hardware. Nenhuma alegação de robustez física geral, correção de erros, vantagem quântica, originalidade ou promoção de TRL.
