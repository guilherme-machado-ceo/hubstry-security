# HALE-Q: discriminação ótima de estados harmônicos (codificação de referência)

**Arquivo:** `hale-q-optimal-discrimination-2026-12.md`
**Organização:** Hubstry Deep Tech
**Pesquisador principal:** Guilherme Gonçalves Machado (ORCID 0009-0008-1083-0784)
**Natureza:** relatório de investigação matemática produzido numa única chamada à Anthropic Messages API, sem execução de código. Nenhum teste, SDP ou script foi executado nesta missão.
**Uso de IA:** o texto e as derivações foram gerados por um modelo de linguagem da Anthropic (Claude), usado como instrumento de assistência científica sob a direção do pesquisador principal. O identificador exato do modelo deve constar do registro de execução, não deste texto. A fórmula candidata da seção 6 é de origem anterior (derivação preliminar do ChatGPT). A tabela numérica da seção 6-A do prompt vem de execução anterior, externa a esta chamada. Todo o conteúdo exige revisão humana antes de ser incorporado ao repositório.

**Corpus:** repositório `hubstry-security`, `origin/main` em `787631f05420d1a587b9e9be90c332c2fdc59cd6`.

| Arquivo | Hash fornecido no corpus (rotulado `sha256`) |
|---|---|
| quantum/README.md | d48f6d317e672dca79f507d003f06187df4a70feebc0457008cb60d817094089 |
| quantum/harmonic_state.py | 6d711e60b2c5aa28b166f36a0108070db5d08236ceb144fa07de1b35f81bedaa |
| quantum/encoding_compare.py | f1258ad89612677ef263ccfacee53fc75064de7c1009047f6c141ec4c8289199 |
| quantum/capacity.py | 2030f4894cf2e2a1dbaf1016fbdde819d2cea8d2cc2133cbcaf968c1da272b77 |
| quantum/lattice64.py | d45e790537f896433c500c5c19efd9df29a22a8ee39d78466caf44a8eb3649f5 |
| quantum/quantizer_composition.py | 8ce62ed2f3cdf214ec793998b1ec8bf9e79cc64ffd0020ed24b48edc86286c90 |
| tests/test_capacity.py | e6dcf3c01ecdeb095c0344169a15a07260b415285a52280445ada8d3cecc58a7 |
| tests/test_encoding.py | cd9828e45d3c83f3ba857986f322a560804ec9422a1cdf1ea82a250648aeeba7 |
| tests/test_lattice64.py | c7b471e32e44196be420b119b5a3b520c5d6fda5e3f4f691c26636ac130db33b |
| docs/research/pr1-quantum-encoding.md | 2940320cc26d18225361b575bf750a966784b88f4b1cd47fb8c0033997a61dde |
| docs/research/hale-q-capacity-2026-10.md | bd06c6af17d601c5a682fb2f8847e15631657ea933ed43cf64b5747be11ffd80 |
| docs/research/quantizer-composition-2026-10.md | 3df6b9f5825a3c7e1a9d8e17c1229e18fc94ded4191b9f2ebebe58e308dacc2a |
| docs/research/hale-audit.md | 6fe9f56dd77465f4632f5b92ad6719760a4238b7394372d71d3d84d6719d5d73 |
| docs/IP.md | 5904c93a85d3a2edb79f51bfb782b01e6e7a002f37bffa9395f906139cd50154 |
| formal/lean/STATE.json | d6d62d7da74b5f0b390404ff5b62e47fc24fa0ddd828da46024bc51cb2366250 |

**Nota sobre os hashes.** O corpus fornece valores rotulados `sha256`. Nesta chamada não é possível recalcular nem conferir esses valores, nem os hashes SHA-1 de blob do Git. Eles são reproduzidos como recebidos.

**Nota sobre o snapshot.** O `docs/IP.md` usa como snapshot de referência o commit `e6fc0ce…`, diferente do SHA deste corpus. Isso não afeta as conclusões.

---

## 1. Resumo científico

Para os n estados equiprováveis da codificação de referência, |ψ_k⟩ = cos(θ_k/2)|0⟩ + e^{iθ_k} sin(θ_k/2)|1⟩ com θ_k = 2πk/n, este relatório resolve analiticamente o problema de discriminação de erro mínimo. São fornecidos certificados primal e dual explícitos e com valores iguais.

**Teorema principal [DERIVED].**

- n = 1: P_opt = 1.
- n par: P_opt = 2/n.
- n ímpar, n ≥ 3: P_opt = (1 + R_n)/n, com R_n = 1/√(1 + (1 − cos(π/n))²).

A fórmula candidata do E2 está **correta** em todos os casos.

**A demonstração dispensa dualidade forte.** Ela se apoia em quatro peças:

1. **Redução de Bloch.** Para qubits puros equiprováveis, a restrição dual Y ⪰ ρ_k/n equivale a uma restrição de bola em ℝ³.
2. **Geometria da curva.** Os vetores de Bloch da codificação de referência estão sobre a curva de Viviani, r(θ) = (½ sin 2θ, sin²θ, cos θ).
3. **Desigualdade-chave.** Para n ímpar, a pertinência dos pontos à bola ótima se reduz a (1 − cos θ_k)(cos θ_k + cos(π/n)) ≥ 0. Essa desigualdade vale porque min_k cos θ_k = −cos(π/n).
4. **Certificados.** Uma POVM explícita de três elementos atinge o valor do operador dual explícito, o que estabelece a otimalidade global.

**Resultados derivados adicionais [DERIVED].**

- **Unicidade.** A POVM ótima é única para todo n ≥ 2.
  - n par: {|0⟩⟨0| → k = 0, |1⟩⟨1| → k = n/2}; todos os demais elementos são nulos.
  - n ímpar ≥ 3: suporte em k ∈ {0, (n−1)/2, (n+1)/2}.
- **Endereços nunca decididos.** A medição que maximiza o acerto médio nunca decide n − 2 (par) ou n − 3 (ímpar) dos endereços.
- **SRM em forma fechada.** P_SRM = (14 + 5√3)/(12n) para n ≥ 3, n ≠ 4, e P_SRM(4) = (4 + √3)/12. Esses valores reproduzem a coluna SRM da tabela 6-A e a tabela do registro de capacidade de 21/10/2026.
- **Igualdade com a equatorial.** Para n par, o ótimo da codificação de referência é igual ao da equatorial (2/n). Para n ímpar, o déficit é (1 − R_n)/n = π⁴/(8n⁵) + O(n⁻⁷).
- **Não injetividade.** A codificação de referência não é injetiva: θ = π/2 e θ = 3π/2 produzem o mesmo raio. Para 4 | n, os endereços n/4 e 3n/4 são fisicamente idênticos (fidelidade 1).
- **Discriminação minimax.** Para todo n ≥ 3, o valor minimax (maior acerto garantido a cada endereço) satisfaz 4/(3n) ≤ P_minimax < P_opt.

O relatório não faz nenhuma afirmação de segurança, vantagem quântica, execução em hardware ou TRL.

## 2. Problema e lacuna anterior

O registro `docs/research/hale-q-capacity-2026-10.md` e o módulo `quantum/capacity.py` tratam a codificação de referência assim:

- reportam a probabilidade de acerto da SRM apenas como **limite inferior** do ótimo, porque a SRM só é garantidamente ótima para conjuntos simétricos (Ban et al. 1997; Eldar e Forney 2001, conforme citados no corpus);
- reportam χ = 2 − (3/4)log₂3 ≈ 0,8113 bit para n ≥ 3.

**Lacuna.** O valor ótimo de P_succ sobre POVMs arbitrárias, aplicado a uma única cópia, não estava determinado no repositório.

**Fechamento.** Este relatório fecha a lacuna para todo n ≥ 1. Uma consequência é que a coluna "Acerto" da referência no registro de 21/10/2026 deixa de precisar do rótulo "limite inferior": o ótimo para n = 8, 12, 64 e 256 é exatamente 2/n. O registro não é alterado aqui; trata-se de uma recomendação.

## 3. Definições

- p = 1/n (probabilidades a priori iguais). θ_k = 2πk/n, k = 0, …, n−1.
- ρ_k = |ψ_k⟩⟨ψ_k|, com |ψ_k⟩ dado na seção 4 do prompt, idêntico a `harmonic_state.harmonic_qubit` e a `capacity.reference_states`.
- **POVM:** família (E_k)_{k<n} de operadores hermitianos 2×2 com E_k ⪰ 0 e Σ_k E_k = I.
- **Acerto médio:** P[E] = p Σ_k Tr(ρ_k E_k).
- **Acerto individual:** P(k|k) = Tr(ρ_k E_k).
- **Matrizes de Pauli** σ = (σ_x, σ_y, σ_z). Todo operador hermitiano 2×2 escreve-se ½(aI + w·σ), com a ∈ ℝ e w ∈ ℝ³.
- **Vetor de Bloch:** ρ = ½(I + r·σ), |r| = 1 para estados puros.
- **Abreviações** (n ímpar ≥ 3): c_n = cos(π/n), s_n = sin(π/n), u_n = 1 − c_n ∈ (0, ½], R_n = (1 + u_n²)^{−1/2}.

## 4. Formulação primal e dual

**Primal (P).** maximizar p Σ_k Tr(ρ_k E_k) sujeito a E_k ⪰ 0 e Σ_k E_k = I.

**Dual (D).** minimizar Tr Y sujeito a Y = Y† e Y ⪰ pρ_k para todo k.

**Dualidade fraca [DERIVED, elementar].** Sejam (E_k) viável em (P) e Y viável em (D). Então

Tr Y − P[E] = Σ_k Tr((Y − pρ_k)E_k) ≥ 0,

porque o traço do produto de dois operadores positivos semidefinidos é não negativo. Logo **qualquer par viável com valores iguais é ótimo**. Este é o único fato de dualidade usado nas provas de valor.

**Dualidade forte [LITERATURE-SUPPORTED].** E_k = I/n é estritamente viável (Slater, interior relativo) e Y = I é estritamente viável em (D). Portanto não há salto de dualidade e o dual atinge seu valor. A dualidade forte só é usada no argumento de **unicidade** (seção 7.3).

**Condições de Holevo–Yuen–Kennedy–Lax [LITERATURE-SUPPORTED].** (E_k) é ótima se e somente se o operador Γ = Σ_k pρ_k E_k satisfaz:

- Γ = Γ†;
- Γ − pρ_k ⪰ 0 para todo k.

Nesse caso Y = Γ é ótimo para (D), e vale a folga complementar (Γ − pρ_k)E_k = 0.

## 5. Derivação geométrica

### 5.1 Vetores de Bloch e curva de Viviani [DERIVED]

Com a_0 = cos(θ/2) e a_1 = e^{iθ} sin(θ/2), tem-se a_0* a_1 = ½ e^{iθ} sin θ. O vetor de Bloch é

r(θ) = (2 Re(a_0* a_1), 2 Im(a_0* a_1), |a_0|² − |a_1|²) = (sin θ cos θ, sin²θ, cos θ) = (½ sin 2θ, ½(1 − cos 2θ), cos θ).

Esse vetor tem as seguintes propriedades:

- |r|² = sin²θ(cos²θ + sin²θ) + cos²θ = 1.
- x² + (y − ½)² = ¼.

Portanto r(θ) percorre a interseção da esfera unitária com o cilindro de raio ½ tangente ao eixo z, isto é, a **curva de Viviani**.

**Propriedades usadas adiante:**

- **(V1)** y = sin²θ ≥ 0, com igualdade se e somente se θ ∈ {0, π}.
- **(V2)** Simetria θ ↦ −θ: (x, y, z) ↦ (−x, y, z). Ela preserva a grade {θ_k}.
- **(V3)** **Ponto duplo.** r(θ) = r(θ′) com θ ≢ θ′ (mod 2π) exige cos θ = cos θ′, logo θ′ = −θ, e sin 2θ = 0. A única solução não trivial é {π/2, 3π/2}, com r = (0, 1, 0). Diretamente: |ψ(3π/2)⟩ = −(|0⟩ + i|1⟩)/√2 = −|ψ(π/2)⟩.
- **(V4)** **Fidelidade.** F(θ, θ′) = (1 + r·r′)/2, com r·r′ = sin θ sin θ′ cos(θ − θ′) + cos θ cos θ′.

**Estado médio.** Para n ≥ 3 as médias de sin 2θ_k, cos 2θ_k e cos θ_k sobre a grade se anulam. Logo r̄ = (0, ½, 0) e ρ̄ = [[½, −i/4], [i/4, ½]], com autovalores 3/4 e 1/4. Isso coincide com `capacity.reference_chi_closed_form`.

### 5.2 Redução de Bloch do dual [DERIVED; LITERATURE-SUPPORTED como fato geral]

**Lema B.** ½(aI + w·σ) ⪰ 0 se e somente se a ≥ |w|. Os autovalores são (a ± |w|)/2.

Escreva Y = ½(aI + w·σ), de modo que Tr Y = a. Então

Y − pρ_k = ½((a − p)I + (w − p r_k)·σ) ⪰ 0 ⟺ a ≥ p + |w − p r_k|.

Com w = p·C, o dual se torna

**P_opt = p·(1 + R*),** onde R* = min_C max_k |C − r_k|

é o raio da **menor bola que contém os vetores de Bloch** {r_k}.

**Lema O.** Para pontos da esfera unitária, R* = 1 se e somente se 0 ∈ conv{r_k}. Caso contrário, R* < 1.

- Se 0 = Σ λ_k r_k, então para todo C vale min_k C·r_k ≤ Σ λ_k C·r_k = 0. Logo max_k |C − r_k|² = 1 + |C|² − 2 min_k C·r_k ≥ 1.
- Se 0 ∉ conv{r_k}, existe C com C·r_k > 0 para todo k. Para t pequeno, max_k |tC − r_k|² < 1.

Este lema é usado apenas como guia geométrico. As provas da seção 7 são autocontidas.

### 5.3 Interpretação

P_opt − 1/n = R*/n mede quanto o conjunto de vetores de Bloch "cerca" a origem. O teto 2/n de qualquer ensemble de qubits equiprováveis (P ≤ p·Tr I = 2/n) é atingido se e somente se a origem está na envoltória convexa.

- **n par:** θ = π está na grade, r(0) = (0, 0, 1) e r(π) = (0, 0, −1) são antípodas, e a origem está na envoltória.
- **n ímpar:** π não está na grade. Por (V1), todos os pontos com y = 0 se reduzem a r(0). Logo a origem não está na envoltória e P_opt < 2/n. A bola ótima é a de raio R_n, apoiada no polo norte e nos dois pontos mais próximos do polo sul ausente.

## 6. Demonstração da hipótese candidata

| Caso | Valor | Situação |
|---|---|---|
| n = 1 | 1 (POVM {I}) | DERIVED, trivial |
| n = 2 | 1 (estados \|0⟩, −\|1⟩ ortogonais) | DERIVED; coincide com 2/n |
| n par geral | 2/n | DERIVED (Teorema 7.1) |
| n ímpar ≥ 3 | (1 + R_n)/n | DERIVED (Teorema 7.2) |
| n = 3 | (1 + 2/√5)/3 = (5 + 2√5)/15 ≈ 0,631476 | DERIVED |
| n = 5 | u = 1 − cos 36° ≈ 0,190983, R ≈ 0,982246, P ≈ 0,396449 | DERIVED (aritmética manual) |
| n = 7 | u ≈ 0,099031, R ≈ 0,995132, P ≈ 0,285019 | DERIVED (aritmética manual) |
| assintótico | ver seção 10 | DERIVED |

**Cálculo de n = 3.** u = ½, 1 + u² = 5/4, R_3 = 2/√5.

**Conferência com a evidência prévia.** Os valores de n = 9, 11 e 15, também calculados à mão (≈ 0,222021; 0,181744; 0,133317), coincidem com a tabela 6-A na 6ª casa decimal. A derivação **não diverge** dessa tabela em nenhum ponto. A tabela continua classificada como evidência numérica externa (OBSERVED fora desta chamada), não como prova.

A aritmética manual desta chamada não foi executada por software. Ela deve ser conferida no protocolo da seção 13.

## 7. Certificados de otimalidade

### 7.1 n par (n ≥ 2) [DERIVED]

**Primal.** E_0 = |0⟩⟨0|, E_{n/2} = |1⟩⟨1|, E_k = 0 nos demais índices.

- Os operadores são positivos e somam I.
- |ψ_0⟩ = |0⟩ e |ψ_{n/2}⟩ = −|1⟩.
- P = (1/n)(1 + 1) = 2/n.

**Dual.** Y = I/n, com Tr Y = 2/n.

- Y − ρ_k/n = (1/n)(I − ρ_k) = (1/n)|ψ_k^⊥⟩⟨ψ_k^⊥| ⪰ 0 para todo k.

Os valores primal e dual coincidem, portanto **P_opt = 2/n**.

### 7.2 n ímpar (n ≥ 3) [DERIVED]

Pontos de apoio:

- A = r(0) = (0, 0, 1);
- B_∓ = r(π ∓ π/n) = (∓ s_n c_n, s_n², −c_n).

O sinal de cima corresponde a k = (n−1)/2 e o de baixo a k = (n+1)/2. Esses ângulos pertencem à grade porque π ∓ π/n = 2π·((n ∓ 1)/2)/n.

Centro da bola:

C = (0, u/(1+u²), u²/(1+u²)), com u = u_n, de modo que |C|² = u²/(1+u²).

**Lema-chave (pertinência à bola).** Para todo θ,

|r(θ) − C|² − R_n² = −2 [u/(1+u²)] (1 − cos θ)(1 + cos θ − u).

*Prova.* Por um lado,

|r − C|² = 1 + |C|² − 2C·r = 1 + u²/(1+u²) − 2(u sin²θ + u² cos θ)/(1+u²).

Por outro, R_n² = 1/(1+u²) = 1 − u²/(1+u²). A diferença vale

2[u² − u sin²θ − u² cos θ]/(1+u²) = −2u[(1 − cos²θ) − u(1 − cos θ)]/(1+u²) = −2u(1 − cos θ)(1 + cos θ − u)/(1+u²). ∎

Como 1 − u = c_n, a pertinência |r_k − C| ≤ R_n equivale a cos θ_k = 1 ou cos θ_k ≥ −cos(π/n).

**Lema trigonométrico.** Para n ímpar e k inteiro, cos(2πk/n) ≥ −cos(π/n), com igualdade se e somente se k ≡ (n ± 1)/2 (mod n).

*Prova.* cos(2πk/n) = −cos(πj/n), com j = 2k − n ímpar. Reduzindo j módulo 2n e usando a paridade do cosseno, obtém-se |j′| ∈ {1, 3, …, n}, e cos(πj′/n) ≤ cos(π/n), com igualdade apenas para |j′| = 1. ∎

**Consequência.** Todos os r_k estão na bola fechada B(C, R_n). Estão sobre a fronteira **exatamente** A, B_− e B_+; para os demais índices a desigualdade é estrita.

**Dual.**

Y = (1/(2n))[(1 + R_n)I + C·σ] = (1/(2n))·[[1 + R_n + C_z, −iC_y], [iC_y, 1 + R_n − C_z]], com Tr Y = (1 + R_n)/n.

Y − ρ_k/n = (1/(2n))[R_n I + (C − r_k)·σ], que é ⪰ 0 pelo Lema B e pelo lema-chave.

**Primal.** Para k ∈ S = {0, (n−1)/2, (n+1)/2} defina

v_k = (r_k − C)/R_n (unitário) e E_k = (α_k/2)(I + v_k·σ),

com E_k = 0 para k ∉ S. Os pesos são

- α_0 = 2 − 2/((2−u)(1+u²));
- α_{(n±1)/2} = 1/((2−u)(1+u²)).

Verificações:

- **Positividade.** (2−u)(1+u²) − 1 = 1 − u + u²(2 − u) > 0 para u ∈ (0, 1]. Logo todos os α são positivos e E_k ⪰ 0.
- **Soma igual à identidade.** Σα = 2. Com λ = α/2, verifica-se C = λ_0 A + λ_− B_− + λ_+ B_+ usando s_n² = u(2−u):
  - componente x: cancela por simetria;
  - componente y: 2μ s² = u/(1+u²), com μ = 1/(2(2−u)(1+u²));
  - componente z: 1 − 2μ(1 + c) = 1 − 1/(1+u²) = u²/(1+u²).

  Daí Σ α_k v_k = (2/R_n)(Σ λ_k r_k − C) = 0, e portanto Σ E_k = I.
- **Valor.** Nos pontos de apoio, r_k·C = C_z = u²/(1+u²). Logo r_k·v_k = (1 − r_k·C)/R_n = R_n²/R_n = R_n e

  Tr(ρ_k E_k) = α_k(1 + R_n)/2, de modo que P = (1/n)·(1 + R_n)/2·Σα_k = (1 + R_n)/n.

Os valores primal e dual coincidem. Pela dualidade fraca, **P_opt = (1 + R_n)/n**. ∎

**Certificado exato para n = 3.**

| Grandeza | Valor |
|---|---|
| C | (0, 2/5, 1/5) |
| R | 2/√5 |
| α | (14/15, 8/15, 8/15) |
| v_0 | (0, −1/√5, 2/√5) |
| v_{1,2} | (∓√15/8, 0,35·√5/2, −0,7·√5/2) |
| Y | (1/6)[(1 + 2/√5)I + (2/5)σ_y + (1/5)σ_z] |
| P(0\|0) | (7/15)(1 + 2/√5) ≈ 0,884066 |
| P(1\|1) = P(2\|2) | (4/15)(1 + 2/√5) ≈ 0,505181 |

### 7.3 Unicidade [DERIVED, usando dualidade forte]

**Unicidade do dual.** O dual ótimo é único. Todo Y hermitiano 2×2 tem a forma ½(aI + pC·σ), e o valor ótimo exige que C seja o centro da menor bola envolvente. Esse centro é único: se houvesse dois centros, o ponto médio daria uma bola menor.

**Consequência para o primal.** Pela dualidade forte, toda POVM ótima satisfaz (Y − pρ_k)E_k = 0 com esse Y. Então:

- **n ímpar.** Y − pρ_k é definido positivo para k ∉ S, o que força E_k = 0. Para k ∈ S, o núcleo é |v_k⟩, logo E_k = α_k|v_k⟩⟨v_k|. A condição Σ E = I exige C = Σ λ_k r_k com Σλ = 1. Como A, B_± não são colineares, os λ são únicos, e a POVM é única.
- **n par.** Y = I/n, logo E_k = α_k ρ_k, com Σα = 2 e Σα_k r_k = 0. Por (V1), a componente y força α_k = 0 sempre que sin θ_k ≠ 0. Restam α_0 = α_{n/2} = 1, e a POVM é única.

**Endereços nunca decididos.** A POVM ótima atribui elementos nulos a n − 2 endereços (n par ≥ 4) ou a n − 3 endereços (n ímpar ≥ 5). Para esses endereços o acerto individual é zero. Para n = 3 todos os três endereços estão no suporte, mas com acertos desiguais (≈ 0,884; 0,505; 0,505).

**Consequência interpretativa.** O "acerto médio ótimo" é obtido abandonando quase todos os endereços. Ele mede distinguibilidade global do ensemble, não recuperabilidade de cada endereço.

## 8. Análise par versus ímpar

| Aspecto | n par | n ímpar ≥ 3 |
|---|---|---|
| Par ortogonal | k = 0 e k = n/2 (o único par ortogonal, por V1 e V4) | nenhum |
| Origem na envoltória de Bloch | sim | não, por (V1) |
| R* | 1 | R_n < 1 |
| Estados de apoio | 2 | 3 |
| POVM ótima | única, projetiva | única, de 3 elementos não projetiva (posto 1, não ortogonais) |
| Igualdade com a equatorial | sim (2/n) | não (déficit da seção 10) |

**Degenerescência em 4 | n** (pelo ponto duplo V3). Os endereços n/4 e 3n/4 têm o mesmo raio. Nenhuma medição os separa: P(n/4|n/4) + P(3n/4|3n/4) ≤ 1.

**Quase-colisões.** Mesmo quando 4 ∤ n, endereços próximos de π/2 e 3π/2, distantes entre si no círculo, têm fidelidade próxima de 1. A fidelidade da referência **não** é função da distância circular, ao contrário da equatorial, em que F = cos²(Δθ/2).

## 9. Casos especiais

- **n = 1:** a POVM {I} dá P = 1.
- **n = 2:** estados ortogonais, P_opt = P_SRM = 1, χ = 1 bit.
- **n = 3:** forma exata (5 + 2√5)/15 (seção 7.2).
- **n = 4:** os estados k = 1 e k = 3 coincidem. P_opt = ½ e P_SRM = (4 + √3)/12 ≈ 0,477671, que é o caso excepcional da fórmula da SRM. A fidelidade adjacente uniforme de 0,5 (`test_current_encoding_uniform_at_n4`) é compatível com isso.

**SRM em forma fechada [DERIVED].** Para n ≥ 3, (nρ̄)^{−1/2} = n^{−1/2}[(2/√3)Π_+ + 2Π_−], em que Π_± são os projetores sobre ±σ_y. Com y_k = sin²θ_k, o acerto individual da SRM é

P_SRM(k|k) = (1/n)[(1 + a) − (1 − a) y_k]², com a = 1/√3.

Usando Σ y_k = n/2 e Σ y_k² = 3n/8 (para n ≥ 3, n ≠ 4; para n = 4, Σ y_k² = n/2):

- P_SRM = (14 + 5√3)/(12n) para n ≥ 3, n ≠ 4;
- P_SRM(4) = (4 + √3)/12.

Esses valores reproduzem 0,629452 (n = 3), 0,377671 (n = 5), 0,269765 (n = 7) e 0,209817 (n = 9) da tabela 6-A, e 0,2360, 0,1574, 0,0295 e 0,0074 do registro de 21/10/2026. A coincidência com a tabela 6-A também é uma conferência cruzada do modelo de estados usado.

**Comparação SRM/ótimo:**

- n par ≥ 6: P_SRM/P_opt = (14 + 5√3)/24 ≈ 0,94418;
- n ímpar: a razão tende ao mesmo valor.

A SRM é estritamente subótima para todo n ≥ 3.

## 10. Comportamento assintótico [DERIVED]

Para n ímpar:

- u_n = π²/(2n²) − π⁴/(24n⁴) + O(n⁻⁶);
- R_n = 1 − u_n²/2 + O(u_n⁴) = 1 − π⁴/(8n⁴) + O(n⁻⁶);
- P_opt = 2/n − π⁴/(8n⁵) + O(n⁻⁷).

**Diferença referência − equatorial no acerto ótimo** (o ótimo equatorial é 2/n, conforme o corpus):

- 0 para n par;
- −π⁴/(8n⁵) + O(n⁻⁷) para n ímpar.

**Contraste com a quantidade de Holevo.** O déficit de χ é constante: 1 − (2 − (3/4)log₂3) ≈ 0,1887 bit para todo n ≥ 3. Logo **o acerto ótimo de uma cópia e a quantidade de Holevo ordenam as codificações de modos diferentes**. Para n par, as duas codificações empatam no primeiro critério e diferem no segundo.

## 11. Implicações para endereçamento harmônico

As grandezas abaixo são distintas e não devem ser confundidas:

| Grandeza | Referência | Equatorial |
|---|---|---|
| Acerto médio ótimo | 2/n (par); (1 + R_n)/n (ímpar) | 2/n |
| Acerto SRM | (14 + 5√3)/(12n) (n ≥ 3, n ≠ 4) | 2/n (ótimo) |
| χ (Holevo) | ≈ 0,8113 | 1 |
| Informação acessível I_acc | ≤ χ; **não calculada** (NOT TESTED). Exemplo de limite inferior: n = 4, medição em {\|0⟩, \|1⟩}, I = 1 − média de h(cos²(θ_k/2)) = 1 − ½ = ½ bit | ≤ 1 |
| Pior acerto individual da medição de acerto médio ótima | 0 (n ≥ 4) | 2/n com a medição covariante |
| Distinguibilidade local (fidelidade adjacente) | depende de k (forma fechada do corpus) | cos²(π/n), uniforme |
| Injetividade | falha em 4 \| n | injetiva para todo n |

**Medição de acerto médio versus endereçamento.** A medição que maximiza o acerto médio é inadequada como mecanismo de endereçamento: recupera só 2 ou 3 endereços.

**Problema minimax [DERIVED, resultados parciais].** O próximo problema natural é

P_minimax = max_E min_k P(k|k).

Tem-se:

- **Limite superior:** P_minimax ≤ P_opt, porque o mínimo não excede a média.
- **Desigualdade estrita:** a igualdade exigiria uma POVM de acerto médio ótima com acertos individuais iguais. A POVM ótima é única e não tem essa propriedade para n ≥ 3. Logo P_minimax < P_opt.
- **Limite inferior:** P_minimax ≥ min_k P_SRM(k|k) ≥ (1/n)(2a)² = 4/(3n), porque y_k ≤ 1.

O cálculo exato de P_minimax, ou de versões com restrição de equidade P(k|k) ≥ τ, fica em aberto e fora desta missão.

**Na equatorial**, a medição covariante dá 2/n a todos os endereços, de modo que minimax e acerto médio coincidem.

## 12. Relações com o ecossistema autoral (limitado a uma página)

**Relações demonstradas.** São demonstradas apenas as relações com módulos do corpus:

- Os estados estudados são os de `harmonic_state.py` e `capacity.reference_states`.
- O teorema fecha a lacuna "SRM é limite inferior" de `capacity.py` e do registro de capacidade.
- A rede de 64 perfis (`lattice64.py`) usa estados da base computacional, que são ortonormais. A discriminação é trivialmente perfeita (P = 1), como no qudit de dimensão 64. Isso não envolve a codificação de referência.

**Composição de quantizadores.** **Não há vínculo demonstrado.**

- A paridade relevante aqui é a de n, que decide se θ = π pertence à grade.
- A regra dos quantizadores depende da paridade da **razão** n/m. Exemplo: 36 → 12 é consistente (razão 3, ímpar), e n = 36 e m = 12 são ambos pares, com P_opt = 2/n nas duas grades.
- A coincidência de paridade não é evidência de relação.

**Aplicações potenciais [HYPOTHESIS].**

- **Grades de fase com a codificação de referência:**
  - grades pares atingem o teto de qubit, mas com POVM concentrada em dois endereços;
  - grades múltiplas de 4 produzem endereços fisicamente idênticos;
  - a escolha de grade em hierarquias HALE-Q poderia levar em conta essas duas propriedades.
- **Escolha da codificação.** A codificação equatorial ou o qudit continuam preferíveis para endereçamento, pela injetividade, pela uniformidade e pelo minimax.

**HPG, álgebra hexarrelacional e operador π-radical.** Os textos não estão no corpus. Nada é afirmado sobre eles; qualquer relação é HYPOTHESIS não formulada.

**Bloqueio do ρ₃.** O bloqueio é preservado. Nenhum resultado de `rho3_bound.py` foi usado.

## 13. Protocolo de validação computacional (proposto, NÃO executado)

**Escopo.** Um módulo novo, sugerido como `quantum/optimal_discrimination.py`, e um arquivo de testes, sugerido como `tests/test_optimal_discrimination.py`. Nenhum arquivo existente seria modificado.

1. **Formas fechadas em NumPy:**
   - `p_opt(n)`;
   - `r_n(n)`;
   - `center(n)`;
   - `primal_povm(n)`, que retorna (E_k) a partir de α e v;
   - `dual_operator(n)`;
   - `srm_closed_form(n)`.
2. **Certificados numéricos, para n = 1 a 257:**
   - min eig(E_k) ≥ −1e-12;
   - ‖Σ E_k − I‖ ≤ 1e-12;
   - min eig(Y − ρ_k/n) ≥ −1e-12 para todo k;
   - |Tr Y − P[E]| ≤ 1e-12;
   - |P[E] − p_opt(n)| ≤ 1e-12.
3. **SDP independente** (cvxpy, dependência opcional e marcada para pular se ausente), n ∈ {1, …, 31} ∪ {63, 64, 65}:
   - |SDP − p_opt| ≤ 1e-7;
   - registrar o solver, a versão e a tolerância.
4. **SRM:**
   - `capacity.srm_success_probability(reference_states(n))` igual à forma fechada com tolerância 1e-10, incluindo o caso n = 4;
   - P_SRM < P_opt para n ≥ 3.
5. **Casos pares e ímpares:**
   - unicidade testada pela folga estrita: min eig(Y − ρ_k/n) > 1e-9 para k fora do suporte (n ímpar);
   - suporte {0, n/2} (n par).
6. **Casos degenerados:**
   - n = 1 e n = 2;
   - n = 4 e n = 8: F(ψ_{n/4}, ψ_{3n/4}) = 1 com tolerância 1e-12.
7. **Acertos individuais:**
   - vetor P(k|k) da POVM ótima e da SRM;
   - limite inferior 4/(3n) do mínimo da SRM;
   - os valores exatos 14/15, 8/15 e (7/15)(1 + 2/√5) para n = 3.
8. **Invariância por fase global.** Multiplicar cada |ψ_k⟩ por e^{iφ_k} aleatório (semente fixa) e verificar que P_opt, os certificados e a SRM não se alteram (1e-12).
9. **Regressão:**
   - valores da tabela 6-A com tolerância 1e-6;
   - ponto duplo de Viviani;
   - lema-chave avaliado em grade densa de θ.
10. **Evidência bruta.** JSON por n, contendo:
    - P_opt, P_SRM, R_n e C;
    - α e autovalores mínimos;
    - folga de dualidade;
    - valor do SDP, versão do NumPy/cvxpy/solver e plataforma.

## 14. Proposta de formalização em Lean 4

Esta é uma proposta independente de `formal/lean/STATE.json`. Não altera os marcos existentes e não afirma nenhuma prova verificada. Sugere-se um marco separado, a ser aprovado pelo pesquisador principal.

**Definições necessárias:**

- `refState (n k) : Fin 2 → ℂ`;
- `rho := vecMulVec ψ (star ψ)`;
- `IsPOVM (E : Fin n → Matrix (Fin 2) (Fin 2) ℂ) := (∀ k, (E k).PosSemidef) ∧ ∑ k, E k = 1`;
- `succ E := (1/n) * ∑ k, (trace (rho k * E k)).re`;
- `Rn n := 1 / Real.sqrt (1 + (1 - Real.cos (π/n))^2)`.

**Enunciados propostos:**

1. **Q1.1 (limite superior, n par):** `IsPOVM E → succ E ≤ 2/n`.
2. **Q1.2 (atingido, n par):** `∃ E, IsPOVM E ∧ succ E = 2/n`.
3. **Q1.3 (limite superior, n ímpar ≥ 3):** `IsPOVM E → succ E ≤ (1 + Rn n)/n`.
4. **Q1.4 (atingido, n ímpar ≥ 3).**
5. **Q1.5 (opcional, difícil):** unicidade.
6. **Q1.6:** ponto duplo, ψ(3π/2) = −ψ(π/2).

**Lemas:**

- **(L1)** Tr(AB) ≥ 0 para A, B PSD. Verificar se já existe na Mathlib; caso contrário, provar via raiz quadrada PSD ou diretamente em dimensão 2.
- **(L2)** Critério PSD 2×2 ⟺ a ≥ |w|, ou, alternativamente, traço ≥ 0 e determinante ≥ 0.
- **(L3)** Identidade do lema-chave, provável por `ring_nf` / `nlinarith` após as substituições sin² = 1 − cos².
- **(L4)** Lema trigonométrico do cosseno mínimo para n ímpar: redução modular de j ímpar e monotonia de cos em [0, π].
- **(L5)** Positividade de (2−u)(1+u²) − 1.

**Condições de otimalidade.** Apenas a dualidade fraca é necessária para Q1.1–Q1.4. A dualidade forte e a folga complementar só são necessárias para Q1.5.

**Pontos de maior dificuldade:**

- manipulação de `Matrix.PosSemidef` com entradas complexas;
- raízes e `Real.cos (π/n)` com n ímpar genérico;
- a construção explícita de v_k, que envolve R_n no denominador.

**Recomendação.** Formalizar os enunciados diretamente em matrizes 2×2, com entradas reais e imaginárias explícitas, e evitar uma teoria geral de SDP.

## 15. Originalidade, evidências e limitações

**Matemática estabelecida [LITERATURE-SUPPORTED].**

- formulação SDP do problema de erro mínimo;
- condições de Holevo–Yuen–Kennedy–Lax;
- dualidade fraca e dualidade forte;
- teto 2/n para qubits;
- caracterização do ótimo para qubits puros equiprováveis pela menor bola envolvente dos vetores de Bloch (literatura de discriminação de qubits);
- SRM ótima para conjuntos simétricos (citada no corpus).

As referências específicas a verificar incluem Holevo (1973), Yuen, Kennedy e Lax (IEEE Trans. Inf. Theory, 1975), Helstrom (livro de 1976), Deconinck e Terhal (Phys. Rev. A, 2010) e Bae (New J. Phys., 2013). **Os detalhes bibliográficos não foram verificados nesta chamada** e devem ser confirmados antes de qualquer citação. A curva de Viviani é geometria clássica.

**Derivação específica para a codificação investigada [DERIVED nesta chamada, pendente de revisão humana].**

- identificação da curva de Viviani e do ponto duplo;
- certificados primal e dual exatos, com lema-chave e lema trigonométrico;
- unicidade da POVM ótima;
- forma fechada da SRM;
- expansão assintótica;
- limites do minimax.

**Hipótese de fonte anterior.** A fórmula candidata, proposta pelo ChatGPT, foi **confirmada**.

**Evidência numérica externa.** A tabela 6-A é OBSERVED fora desta chamada e é consistente com todas as formas fechadas daqui, inclusive a coluna SRM.

**Aplicação ao HALE.** A seção 12 contém apenas HYPOTHESIS.

**Originalidade.** Não verificada. A forma fechada desta codificação particular pode existir na literatura. Nenhuma prioridade é reivindicada para a Hubstry sobre resultados fundamentais.

**Limitações:**

- nenhuma conta foi verificada por software;
- I_acc não foi calculada (NOT TESTED);
- o minimax exato está em aberto;
- os resultados valem para uma cópia e prioris uniformes.

Não há afirmação de segurança, vantagem quântica, hardware ou TRL.

## 16. Conclusão

A probabilidade ótima de identificar o endereço k com uma única cópia da codificação de referência é:

- 1 para n = 1;
- 2/n para n par;
- [1 + (1 + (1 − cos(π/n))²)^{−1/2}]/n para n ímpar ≥ 3.

A demonstração usa certificados primal e dual explícitos com valores iguais. A fronteira entre os casos é geométrica: a origem pertence à envoltória dos vetores de Bloch se e somente se θ = π está na grade.

A medição ótima é única e decide apenas 2 ou 3 endereços. Por isso o acerto médio ótimo não é um critério adequado de endereçamento. O problema seguinte é a discriminação minimax, para a qual se estabeleceu 4/(3n) ≤ P_minimax < P_opt.

O registro de capacidade pode passar a reportar o ótimo exato da referência, após a validação computacional da seção 13 e a revisão humana.

HALE_Q1_DOCUMENT_COMPLETE