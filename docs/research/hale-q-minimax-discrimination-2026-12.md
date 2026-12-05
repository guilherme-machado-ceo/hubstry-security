# HALE-Q Q2b: discriminação minimax ótima dos endereços de referência (edição revisada)

Arquivo: `docs/research/hale-q-minimax-discrimination-2026-12.md`
Ramo: `research/hale-q-minimax-q2b`. Base científica imutável: `30bec922c104ed71251240ed200e79a5a77d37dd`.

---

## 1. Identificação, autoria e procedência

| Item | Valor |
|---|---|
| Autor | Guilherme Gonçalves Machado (ORCID 0009-0008-1083-0784), autor único e responsável pela direção científica |
| Ferramentas | Claude (Anthropic) e ChatGPT (OpenAI) como instrumentos de derivação, implementação e revisão. Não são autores nem coautores. |
| Situação | **Rascunho para revisão independente.** Nenhuma ratificação humana ocorreu até esta edição. |
| Originalidade | **Pendente.** Nenhuma auditoria bibliográfica da discriminação minimax de estados quânticos foi feita. Não se reivindica prioridade nem novidade. |

**Originais preservados** (byte a byte, `docs/research/evidence/hale-q-q2/original/`, com `.gitattributes` `* -text`):

| Arquivo | sha256 | Situação |
|---|---|---|
| `Q2B-MISSION.md` | `2d95010674629695…` (hash completo em `validation/SHA256SUMS`) | missão Q2b |
| `attempt-01/q2-metadados.json` | `d5d35ab45b5b720d…` | primeira tentativa: `stop_reason=max_tokens`, `documento_promovido=false`. **Incompleta, não promovida.** O documento parcial declarado (`…2026-12.partial.md`, `sha256_resultado` do arquivo vazio `e3b0c442…`) não foi recebido e não é reconstruído. |
| `attempt-02/hale-q-minimax-discrimination-2026-12.md` | `49e0794a60da24d8…` | `stop_reason=end_turn`, marcador `HALE_Q2_DOCUMENT_COMPLETE`, promovido; confere com `sha256_resultado` dos metadados |
| `attempt-02/q2-metadados.json` | `c5d1cfcb98a79f5a…` | metadados da segunda tentativa |
| `attempt-02/q2-thinking-summary.partial.md` | `a7fd85d9901d9747…` | resumo do raciocínio; confere com `sha256_resumo_raciocinio` |

O resumo de raciocínio **não** é o raciocínio interno integral nem prova matemática. Foi inspecionado integralmente antes da publicação: não contém credenciais, chaves, caminhos locais nem dados pessoais. Nenhuma retenção privada foi necessária. Os metadados das tentativas também foram inspecionados (apenas hashes, contagens de tokens e custos). Os hashes dos blobs do corpus, listados nos metadados, não foram recalculados aqui, exceto onde o corpus Q1b está no repositório.

**Esta edição não substitui nem edita o original.** O original da tentativa 2 contém limites (n=3, 5, 7, 8) e afirmações provisórias superadas pelos resultados normativos da Q2b (seção 10).

## 2. Resultados normativos (DERIVED)

Estados de referência: `θ_k = 2πk/n`, `b_k = (sin θ_k cos θ_k, sin² θ_k, cos θ_k)`, `ρ_k = (I + b_k·σ)/2`, `P_minimax(n) = max_E min_k Tr(ρ_k E_k)` sobre POVMs.

- n = 1, 2: valor 1. n = 3: **3/5**. n = 4: **4/9**.
- n ≥ 3: `F_n(v) = (1 − |v|²) Σ_k 1/(1 − v·b_k)` em `|v| < 1`, `P_minimax = 2 / max F_n`. `F_n` é estritamente côncava; o máximo é interior e único.
- Com `q = 1 − |v|²`, `d_k = 1 − v·b_k`, `A = I − v·σ`, `t = 2/F_n(v*)`: no ótimo, `p_k = q/(F_n d_k)`, `E_k = t A ρ_k A / d_k²`, `Y = t (I + v·σ)/2`. A prior é positiva e única; dual e POVM são únicos; todos os acertos são iguais a `t`.
- n = 3: `v = (0, 2/5, −1/5)`, `F = 10/3`, `p = (1/5, 2/5, 2/5)`. n = 4: `v = (0, 1/2, 0)`, `F = 9/2`, `p = (1/6, 1/3, 1/6, 1/3)`.
- Equatorial, n ≥ 2: valor `2/n`.
- Limite: `n·P_minimax(n) → 3√6/4 ≈ 1,8371`.
- Para n par, `v_z = 0` por simetria e unicidade. **Não se generaliza `v_z ≠ 0` para todos os ímpares** (para n = 5 e 7, `v_z` é pequeno e positivo ou negativo conforme o caso; ver `reduced-results.json`).
- **Não** se reivindica fórmula elementar fechada geral para n arbitrário nem originalidade.

## 3. Definições, primal e dual

POVM: `E_k ⪰ 0`, `Σ E_k = I`. Primal (P): `max t` sujeito a `Tr(ρ_k E_k) ≥ t`. Dual (D): `min Tr Y` sujeito a `Y ⪰ p_k ρ_k`, `p_k ≥ 0`, `Σ p_k = 1`. Os mesmos conjuntos são os do documento original, seção 6, cuja derivação lagrangiana permanece válida.

- **Dualidade fraca.** `Tr Y − t = Σ_k Tr[(Y − p_k ρ_k) E_k] + Σ_k p_k (s_k − t) ≥ 0`, com `s_k = Tr(ρ_k E_k)`.
- **Slater.** `E_k = I/n`, `t = 1/n − ε` é estritamente viável (`E_k ≻ 0`, folgas positivas). Logo não há gap de dualidade e o dual atinge o ótimo. O primal atinge por compacidade.
- **Complementaridade.** Em ótimos, `(Y − p_k ρ_k) E_k = 0` e `p_k > 0 ⇒ s_k = t*`.
- **Jogo minimax.** `min_k s_k = min_{p∈Δ} Σ p_k s_k`; o payoff é bilinear em conjuntos convexos compactos; logo `P_minimax = min_p P_opt(p)` (von Neumann/Sion, resultado padrão).
- **Redução de Bloch.** Com `Y = (cI + w·σ)/2`: `Y − p_kρ_k ⪰ 0 ⟺ c ≥ p_k + |w − p_k b_k|`. Esta redução é verificada separadamente como SOCP e é **dependente** dela.

## 4. Y positiva definida: cota da prior

Para `Y ≻ 0` e `ρ = |ψ⟩⟨ψ|`: `Y − pρ ⪰ 0 ⟺ p⟨ψ|Y⁻¹|ψ⟩ ≤ 1`, isto é, `p_k ≤ 1/Tr(Y⁻¹ρ_k)`.

Seja `Y = c(I + v·σ)/2`, `|v| < 1`, `c > 0`. Então `Y⁻¹ = (2/(cq))(I − v·σ)` e `Tr(Y⁻¹ρ_k) = 2d_k/(cq)`. Portanto `p_k ≤ c q/(2 d_k)`. Somando, `1 = Σp_k ≤ (c/2) q Σ 1/d_k = c F_n(v)/2`, isto é, **`Tr Y = c ≥ 2/F_n(v) ≥ 2/sup F_n`**. Todo `Y ≻ 0` tem essa forma (`v = w/c`).

## 5. Ramo singular e sua exclusão

`Y = 0` é inviável. Se `Y = λ|φ⟩⟨φ|`, `λ > 0`, então `p_k > 0` exige `ρ_k = |φ⟩⟨φ|` (para `ψ_k ∉ span φ` há `χ ⊥ φ` com `⟨χ|(Y − p_kρ_k)|χ⟩ = −p_k|⟨χ|ψ_k⟩|² < 0`). Logo `p` é suportado numa classe de estados idênticos, de tamanho `m ≤ 2` (a única colisão é `ρ_{n/4} = ρ_{3n/4}` quando `4 | n`, resultado Q1b), e `Tr Y = λ ≥ max_k p_k ≥ 1/m`. O valor do ramo singular é `≥ 1/2`, e `≥ 1` quando não há colisão.

Os valores interiores são menores: `F_n(0) = n` dá `2/n < 1/2` para `n ≥ 5`; n = 3: `F_3(0) = 3` dá `2/3 < 1`; n = 4: `F_4(v*) = 9/2` dá `4/9 < 1/2`. **Correção R01:** o ramo singular **não** é ótimo para n = 4 (o original o tratava como não excluído).

## 6. Concavidade e máximo interior único

**Identidade.** `q/d_k = 1 + v·b_k − (|v|² − (v·b_k)²)/d_k`. De fato, com `s = v·b_k`: `(1+s) − (|v|² − s²)/(1−s) = (1 − |v|²)/(1 − s)`. Como `|v|² − (v·b_k)² = |P_k v|²`, em que `P_k` projeta ortogonalmente a `b_k`, cada termo quadrático é `|P_k v|²/d_k`: quadrática sobre linear positiva, **convexa**. Logo `F_n = n + v·Σb_k − Σ_k |P_kv|²/d_k` é côncava.

**Estritamente côncava.** O Hessiano de `|x|²/y` anula-se somente em `(δx, δy) ∥ (x, y)`. Aqui isso significa `P_k u = −(b_k·u)P_k v/d_k`, ou seja `u = (b_k·u)(b_k − v)/d_k`. Uma direção nula `u ≠ 0` exigiria `b_k − v ∥ u` para todo `k`: todos os `b_k` estariam numa reta, que corta a esfera em `≤ 2` pontos. Mas há `≥ 3` vetores distintos para `n ≥ 3`. Logo não existe direção nula.

**Fronteira.** `2d_k − q = |b_k − v|² ≥ 0`, logo cada termo `q/d_k ≤ 2`. Quando `v → v̄`, `|v̄| = 1`, os termos com `b_k ≠ v̄` tendem a zero (`q → 0`, `d_k → 1 − v̄·b_k > 0`); os demais são `≤ 2` e há no máximo `m ≤ 2` deles. Portanto `limsup F_n ≤ 2m`. Como `F_n(0) = n > 2` para n = 3 (`m = 1`), `F_n(v*) = 9/2 > 4` para n = 4 (`m = 2`) e `F_n(0) = n ≥ 5 > 4` para n ≥ 5, o supremo não é atingido na fronteira. **O máximo é interior e, por estrita concavidade, único.**

## 7. Completude, otimalidade e unicidade

Sejam `S = Σ 1/d_k`, `B = Σ b_k/d_k²`, `H = Σ 1/d_k²`. Estacionariedade: `∇F = qB − 2Sv = 0`. Como `d_k + v·b_k = 1`, `H = S + v·B = S(1 + |v|²)/q`. Assim

`Σ ρ_k/d_k² = (H I + B·σ)/2 = S (I + v·σ)²/(2q)`.

Como `A(I + v·σ) = q I`, `Σ E_k = t A [Σ ρ_k/d_k²] A = t S q I/2 = I`, pois `t = 2/F` e `F = qS`.

**Acertos.** `s_k = t Tr(ρ_kAρ_kA)/d_k² = t (ψ_k†Aψ_k)²/d_k² = t` para todo `k`, pois `ψ_k†Aψ_k = 1 − v·b_k = d_k`.

**Dual.** `p_k ≥ 0` e `Σ p_k = qS/F = 1`. Além disso `Y − p_kρ_k = (tq/2) A^{−1/2}(I − P_k)A^{−1/2}`, com `P_k` o projetor sobre `A^{1/2}ψ_k/√d_k`; é `⪰ 0` de posto 1 e núcleo unidimensional gerado por `Aψ_k` (pois `A^{−1/2}x ∈ span(A^{1/2}ψ_k)` ⟺ `x ∈ span(Aψ_k)`). Também `E_k ∝ A^{1/2}P_kA^{1/2}`, então `(Y − p_kρ_k)E_k = 0` (complementaridade). `Tr Y = t = s_k`: primal e dual coincidem, logo ambos são ótimos e `P_minimax = t`.

**Unicidade primal.** Qualquer POVM ótima `E'` satisfaz, pela complementaridade com `p_k > 0`, `E'_k = α_k π_k`, `π_k` o projetor sobre o núcleo (dimensão 1). Os acertos `α_k Tr(ρ_kπ_k) = t`, com `Tr(ρ_kπ_k) > 0`, fixam `α_k`.

**Unicidade dual.** Pela seção 5, qualquer dual ótimo `(Y', p')` é interior, `Y' = c(I + v'·σ)/2`. Então `2/F(v*) = c ≥ 2/F(v') ≥ 2/F(v*)`: `F(v') = F(v*)`, logo `v' = v*` (unicidade do máximo), e as cotas `p'_k ≤ cq/(2d_k)` são todas saturadas (a soma é 1), o que fixa `p'_k = p_k`. **Saturação das cotas garante normalização e positividade.**

## 8. Simetrias

Antiunitária `U = σ_z K`: `U|ψ_k⟩ = |ψ_{−k}⟩`; em operadores, `T(A) = σ_zĀσ_z` reflete `x → −x` do vetor de Bloch e preserva PSD, `I` e o produto traço. Com a unicidade da seção 7, POVM, prior e `v*` são invariantes: `p_{−k} = p_k`, `v_x = 0`. Para n par a grade é também invariante sob a rotação de π em torno de `y`, `(x, y, z) → (−x, y, −z)`, com `k → n/2 − k`; junto com a unicidade, isso impõe `v_z = 0` (n par). Para n ímpar não há essa simetria, e `v_z ≠ 0` ocorre em n = 3 (`−1/5`) e nos valores numéricos de n = 5, 7 (OBSERVED), mas **não** se afirma nada geral sobre o sinal ou o valor de `v_z` para todos os ímpares.

## 9. Limite assintótico

Em `v = (0, a, 0)`, a média contínua de `F_n/n` é `(1 − a²)(1/2π)∫₀^{2π} dθ/(1 − a sin²θ) = (1 + a)√(1 − a)`, com máximo em `a = 1/3`, valor `(4/3)√(2/3)`. O gradiente completo da média contínua se anula em `v₀ = (0, 1/3, 0)`: as componentes `x` e `z` por simetria, `y` pelo máximo em `a`.

- **Cota inferior de `max F_n`:** `max F_n ≥ F_n(v₀)`, e `F_n(v₀)/n → (4/3)√(2/3)` (somas de Riemann de função periódica analítica).
- **Cota superior:** concavidade dá a desigualdade tangente `F_n(v) ≤ F_n(v₀) + ∇F_n(v₀)·(v − v₀)`. Em `|v| ≤ 1`, `|v − v₀| ≤ 4/3`, logo `max F_n/n ≤ F_n(v₀)/n + (4/3)|∇F_n(v₀)|/n`, e `∇F_n(v₀)/n → 0`.

Portanto `max F_n/n → (4/3)√(2/3)` e `n P_minimax = 2n/max F_n → 2/((4/3)√(2/3)) = 3√6/4`. A hipótese do original de que `limsup n P < 2` fica confirmada (o limite é `≈ 1,8371 < 2`).

## 10. Correções ao original (tentativa 2)

| Item | Afirmação do original | Correção Q2b |
|---|---|---|
| R01 | Ramo singular "não excluído", ativo em n = 4 | Para n = 4, o ramo singular vale `≥ 1/2 > 4/9`; não é ótimo (seção 5). |
| R02 | "Para n ≥ 4, a desigualdade estrita decorre de (B) com `p` uniforme" | A prior uniforme **não** demonstra isoladamente a desigualdade estrita; usa-se a unicidade da POVM de ótimo médio da Q1 (não tem acertos iguais para `n ≥ 3`) ou, agora, o valor exato. |
| R03 | Colisão `4 | n` tratada como ativa | A colisão só limita superiormente: `P_minimax ≤ 1/2`, dominado por `2/n` para `n ≥ 8` e inócuo para n = 4 (`4/9 < 1/2`). |
| n = 3 | Limites `[0,5295, 0,6062]` | Valor exato `3/5` (compatível com os limites do original). |
| n = 5, 7, 8 | Apenas limites | Valores calculados pela caracterização (OBSERVED, `reduced-results.json`); não há fórmula fechada. |
| Dual n = 4 | Unicidade do dual "não estabelecida" | Dual único (seção 7). |

A revisão numérica informal do original (valores decimais calculados à mão) **não** foi usada como evidência de SDP.

## 11. Implementação e validação numérica

Camadas separadas:

1. **Caracterização analítica** e otimização reduzida: `quantum/minimax_discrimination.py` (Newton amortecido numa maximização côncava; certificados).
2. **Validação independente por SDP:** `quantum/validate_minimax_discrimination.py`. Resolve (P) e (D) diretamente em CVXPY/Clarabel, e, como segundo solver, SCS, **sem impor** simetria, suporte, igualação, prior ou solução reduzida. Resolve também o SOCP de Bloch separadamente (rotulado como dependente da redução).
3. **Testes:** `tests/test_minimax_discrimination.py` (certificados 1e-12; n = 3, 4 em aritmética racional e algébrica; controles negativos).

Tolerâncias pré-registradas: `1e-12` (certificados analíticos), `1e-9` (soluções reparadas), largura `≤ 1e-7` para a resolução numérica. O reparo de viabilidade é: projeção PSD de cada `E_k` e normalização `S^{−1/2}E_kS^{−1/2}` (primal); normalização da prior e deslocamento `Y + (δ + 64ε)I` (dual). Os intervalos usam folga de `64·eps` em ponto flutuante; **não são aritmética de intervalos rigorosa**.

### Resultados (OBSERVED; ver `validation/`)

Grade SDP: `n = 1..32, 63, 64, 65`, codificações de referência e equatorial; grade reduzida `n = 1..32, 63, 64, 65, 128, 257, 512, 1024` (certificados analíticos e Newton, **não** SDP).

- **70 casos SDP** resolvidos (35 referência + 35 equatorial; a equatorial inclui n = 1). Todos têm intervalo `[primal reparado, dual reparado]` com largura **≤ 2,78e−8** (< 1e−7), contendo o valor analítico. Nenhum caso inconclusivo por esse critério.
- **Status dos solvers preservados:** Clarabel retornou `optimal_inaccurate` em 58 dos 70 casos para pelo menos um lado (primal: 56, dual: 40). O laço de resolução aceita `optimal_inaccurate` na primeira tentativa (tolerância 1e-11) sem repetir a 1e-9, como no protocolo Q1b; os demais casos são `optimal`. Nenhum status foi descartado. SOCP: `optimal` em todos. SCS (eps 1e-9): `optimal` em todos.
- **Diferenças máximas ao valor analítico:** primal `4,13e−8`, dual `1,10e−9`, SOCP `2,1e−12`, SCS primal `1,46e−9`, dual `1,26e−10`. Gap primal-dual máximo `4,13e−8`.
- **Resíduos:** reparo primal: completude `≤ 1,2e−15`, menor autovalor `≥ −6,3e−17`; folga dual reparada `≥ 1,4e−14` (positiva). Complementaridade bruta do solver `≤ 1,0e−6` e dispersão dos acertos no suporte `≤ 4,2e−8`: coerentes com soluções `optimal_inaccurate`, **não** com igualdade em precisão de máquina.
- **Certificados analíticos:** `n = 1..32, 63, 64, 65, 128, 257, 512, 1024` com resíduos `≤ 1,7e−15` (tolerância pré-registrada 1e−12); n = 3 e 4: `3/5` e `4/9` exatos (racional e, em sympy, algébrico).
- **Assintótica:** `n·P_minimax(n)` converge a `3√6/4` com diferença de `−8,5e−4` em n = 5, `−1,6e−5` em n = 7, `−4,0e−8` em n = 16 e, a partir de n = 32, no nível de precisão de máquina (convergência espectral por soma de Riemann periódica analítica). OBSERVED, consistente com a seção 9.

## 12. Classificação das afirmações

- **DERIVED** (nesta missão, por ferramentas, pendente de revisão independente e ratificação humana): seções 2 a 9.
- **OBSERVED:** resultados numéricos da seção 11; `v_z` para n = 5, 7; convergência da assintótica.
- **LITERATURE-SUPPORTED:** apenas Slater, minimax de von Neumann/Sion e Lema B da Q1b (PSD de 2×2).
- **HYPOTHESIS:** nenhuma afirmação de aplicação foi promovida. A equatorial ser preferível para equidade é consequência dos valores (n par ≥ 4: `2/n` contra `P_minimax`) e não de requisito de segurança.
- **NOT TESTED:** informação acessível, hardware, vantagem quântica, segurança, TRL, composição com quantizadores, M5c.

## 13. Limitações

- A demonstração não foi verificada em assistente de provas formal nem revisada por humano. A verificação algébrica de n = 3, 4 e a coerência numérica reduzem, mas não eliminam, o risco de erro de derivação.
- Concordância numérica não prova o teorema para todo n; os SDPs cobrem apenas as grades indicadas.
- Intervalos de ponto flutuante não são rigorosos; Clarabel retornou `optimal_inaccurate` na maioria dos casos.
- Originalidade bibliográfica pendente; não se afirma novidade.
- Não há fórmula elementar fechada geral; a caracterização exige uma maximização côncava em três variáveis.
- A suíte PQC com backend real não pôde ser executada localmente (sem `liboqs`); é executada pelo CI remoto.
