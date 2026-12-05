# HALE-Q Q2: discriminação minimax ótima de estados harmônicos (codificação de referência)

Arquivo: `hale-q-minimax-discrimination-2026-12.md`

---

## 1. Identificação e autoria

| Item | Valor |
|---|---|
| Missão | Q2, exclusivamente documental e matemática, posterior à Q1b (PR #38) |
| Base imutável | `30bec922c104ed71251240ed200e79a5a77d37dd` |
| Autor | Guilherme Gonçalves Machado (ORCID 0009-0008-1083-0784), autor único, autor do framework HALE e responsável pela direção científica |
| Ferramentas | Modelo de linguagem (Claude, Anthropic), usado como instrumento de derivação simbólica e redação. Não é coautor. |
| Situação | Rascunho. Nenhuma revisão pessoal do autor nem validação computacional foi realizada nesta chamada. A ratificação do autor é posterior. |

Nenhuma ferramenta, código ou rede foi executado nesta chamada.

**Origem dos conteúdos.**
- O enunciado e as pistas vêm do autor.
- As derivações das seções 6 a 11 foram produzidas pelo modelo nesta chamada e estão pendentes de revisão humana.
- Os dados OBSERVED vêm exclusivamente dos registros da Q1b no corpus.

**Hashes dos blobs fornecidos** (valores rotulados `sha256` no corpus; não recalculados nesta chamada):

| Arquivo | sha256 |
|---|---|
| quantum/README.md | 8f2c63857b586b7fcd7d4c5b47ba6bcbe7bea2b139ed6cd3ac314dd0c69463b7 |
| quantum/harmonic_state.py | 6d711e60b2c5aa28b166f36a0108070db5d08236ceb144fa07de1b35f81bedaa |
| quantum/encoding_compare.py | f1258ad89612677ef263ccfacee53fc75064de7c1009047f6c141ec4c8289199 |
| quantum/capacity.py | 2030f4894cf2e2a1dbaf1016fbdde819d2cea8d2cc2133cbcaf968c1da272b77 |
| quantum/lattice64.py | d45e790537f896433c500c5c19efd9df29a22a8ee39d78466caf44a8eb3649f5 |
| quantum/optimal_discrimination.py | 7989de59576ef4ccb3b8c8f19ed695a113197d6c4e514c64e0f5399b2db34751 |
| quantum/validate_optimal_discrimination.py | 28cb82ed50c1d17a2fe56a160268edd2d3008cbabcd24d3764576fb13738b088 |
| quantum/quantizer_composition.py | 8ce62ed2f3cdf214ec793998b1ec8bf9e79cc64ffd0020ed24b48edc86286c90 |
| tests/test_optimal_discrimination.py | 2096f938602165c27024fc5538636bfa59e60ab9f1ef5e244e047c77ed246a0e |
| docs/research/hale-q-optimal-discrimination-2026-12.md | 6dc193ecf4446095f1563136cfb2829fc4ce1e975b3f75b5dc9d437c04019a4b |
| docs/research/hale-q-capacity-2026-10.md | 6126b2f5701014d7fd02993a498978ff66f06812a89cfa312fad391afc74de2c |
| docs/research/quantizer-composition-2026-10.md | 3df6b9f5825a3c7e1a9d8e17c1229e18fc94ded4191b9f2ebebe58e308dacc2a |
| docs/research/evidence/hale-q-q1/validation/manifest.json | af8db39775686624a99d580dc09ff586dd3028023e325b25f91b7cf7f038aa00 |
| docs/research/evidence/hale-q-q1/validation/reproduction.md | acd4c893a278aa9d6088523abb717a9791396a2ff574ce3db4ffa3a546d23f73 |
| docs/IP.md | 5904c93a85d3a2edb79f51bfb782b01e6e7a002f37bffa9395f906139cd50154 |

Os blobs `certificates.json`, `sdp-results.json` e `run.log` não foram fornecidos. Seus hashes constam apenas como declarados no manifesto.

## 2. Resumo

Para a codificação de referência, define-se P_minimax(n) = max_E min_k Tr(ρ_k E_k).

**Resultados DERIVED nesta chamada:**
- **Formulação primal-dual.** Há dualidade forte, com atingimento dos dois lados.
- **Interpretação de jogo.** P_minimax = min_p P_opt(p).
- **Redução de Bloch do dual:**
  P_minimax(n) = min_{p∈Δ, w∈ℝ³} max_k [p_k + |w − p_k b_k|].
- **Simetria.** A reflexão x → −x é implementada por um operador antiunitário. Ela permite restringir a busca a p simétrico, E simétrica e w_x = 0.
- **Valores exatos.** P_minimax(1) = P_minimax(2) = 1 e **P_minimax(4) = 4/9**, com POVM minimax única e acertos igualados.
- **n = 3.** Limites rigorosos 0,5295 ≈ (1/3)(1 + a − (3/4)(1 − a))² ≤ P_minimax(3) ≤ 2/5 + √17/20 ≈ 0,6062, com a = 1/√3.
- **n ≥ 3 em geral.** 4/(3n) ≤ P_minimax(n) < P_opt(n) ≤ 2/n.
- **Equatorial.** P_minimax = 2/n para n ≥ 2, por prova elementar.

Não há forma fechada geral. Os casos n = 5, 7, 8 e a assintótica fina ficam em aberto.

## 3. Questão científica

Qual é o maior acerto que pode ser **garantido a todo endereço** com uma única cópia?

Essa grandeza difere de quatro outras:
- **Ótimo médio equiprovável** (Q1b): mede a média, não o pior endereço.
- **Informação acessível** e **quantidade de Holevo** χ: medem informação mútua, não acerto por endereço.
- **Fidelidade:** mede a semelhança de pares de estados, não um desempenho de medição.

## 4. Corpus e evidências Q1

As afirmações abaixo foram conferidas no texto do corpus.

**OBSERVED / DERIVED na Q1b** (documento `6dc193ec…`, testes `2096f938…`):
- P_opt = 1 para n = 1; 2/n para n par; (1 + R_n)/n para n ímpar ≥ 3.
- A POVM de ótimo médio é única para n ≥ 2.
- Para n ≥ 4, `test_individual_success_and_srm_minimax_lower_bound` exige `scores.min() == 0`.
- min_k P_SRM(k|k) ≥ 4/(3n) para n ≥ 3, via P_SRM(k|k) = (1/n)[(1 + a) − (1 − a) y_k]² com y_k = sin²θ_k ∈ [0, 1].
- Colisão: ρ_{n/4} = ρ_{3n/4} quando 4 | n, verificada em `test_reference_collision_and_equatorial_distinctness`.
- O lattice computacional é ortonormal (`lattice64.py`). Os estados de Fourier vivem em dimensão n. Nenhum dos dois se relaciona com a colisão da referência.

Não se reproduz aqui nenhuma prova da Q1.

## 5. Definições

- n ≥ 1, θ_k = 2πk/n, ρ_k = |ψ_k⟩⟨ψ_k|, b_k = (sin θ_k cos θ_k, sin²θ_k, cos θ_k).
- POVM: E_k ⪰ 0 e Σ_k E_k = I. Acerto individual: s_k(E) = Tr(ρ_k E_k).
- P_minimax(n) = max_E min_k s_k(E).
- O máximo existe: o conjunto de POVMs é compacto e o mínimo de funções lineares é contínuo.
- Δ_n é o simplex de distribuições p.
- P_opt(p) = max_E Σ_k p_k s_k(E) é o ótimo médio sob a prior p.
- Todo operador hermitiano 2×2 escreve-se Y = ½(cI + w·σ), e Y ⪰ 0 ⟺ c ≥ |w| (Lema B da Q1b).

## 6. Primal e dual

**(P)** maximizar t sujeito a Tr(ρ_k E_k) ≥ t, E_k ⪰ 0, Σ E_k = I.

**(D)** minimizar Tr Y sujeito a Y ⪰ p_k ρ_k, p_k ≥ 0, Σ p_k = 1.

**Derivação (lagrangiana) [DERIVED].** Associam-se multiplicadores p_k ≥ 0 às restrições de acerto e Y hermitiana à completude:

L = t + Σ p_k (Tr ρ_k E_k − t) + Tr Y(I − Σ E_k) = Tr Y + t(1 − Σ p_k) + Σ_k Tr[(p_k ρ_k − Y) E_k].

O supremo em t é finito apenas se Σp = 1. O supremo em E_k ⪰ 0 é finito apenas se Y − p_k ρ_k ⪰ 0, e então vale 0. Isso dá exatamente (D).

**Dualidade fraca [DERIVED].** Para quaisquer (t, E) e (Y, p) viáveis:

Tr Y − t = Σ_k Tr[(Y − p_k ρ_k) E_k] + Σ_k p_k (s_k − t) ≥ 0. (★)

**Dualidade forte [DERIVED com teorema-padrão LITERATURE-SUPPORTED: condição de Slater em programação cônica].**
- Hipótese: o ponto E_k = I/n, t = 0 é estritamente viável, com E_k ≻ 0 e s_k = 1/n > 0.
- Conclusão: os valores ótimos coincidem e o dual atinge seu ótimo.
- O primal atinge por compacidade.
- Vale para todo n ≥ 1.

**Complementaridade [DERIVED].** Em ótimos (t*, E*) e (Y*, p*), as duas somas em (★) se anulam, termo a termo:
- (Y* − p*_k ρ_k) E*_k = 0, porque Tr(AB) = ‖A^{1/2} B^{1/2}‖²_F para A, B ⪰ 0;
- p*_k > 0 ⇒ s_k(E*) = t*.

Portanto **todo endereço no suporte de uma prior menos favorável tem acerto igualado a t***. Isso não implica igualação fora do suporte.

**Interpretação de jogo [DERIVED; teorema minimax de von Neumann/Sion LITERATURE-SUPPORTED como fato-padrão].**
- min_k s_k = min_{p∈Δ} Σ p_k s_k.
- O payoff é bilinear em (p, E) sobre conjuntos convexos e compactos, logo max_E min_p = min_p max_E.
- Portanto **P_minimax = min_p P_opt(p)**.
- O mesmo resultado sai de (D): para p fixo, min Tr Y é o dual do ótimo médio com prior p.

**Y positiva definida [DERIVED].** Para Y ≻ 0 e ρ = |ψ⟩⟨ψ|:

Y − pρ ⪰ 0 ⟺ I − p Y^{−1/2}|ψ⟩⟨ψ|Y^{−1/2} ⪰ 0 ⟺ p ⟨ψ|Y^{−1}|ψ⟩ ≤ 1.

Isto é, p_k ≤ 1/Tr(Y^{−1}ρ_k). Como Σp = 1, o dual equivale a

min Tr Y sujeito a Σ_k 1/Tr(Y^{−1}ρ_k) ≥ 1, Y ≻ 0,

porque p pode ser reduzido até a normalização.

**Y singular [DERIVED].**
- Y = 0 é inviável, pois Σp = 1.
- Se Y = λ|φ⟩⟨φ| com λ > 0, então Y − p_k ρ_k ⪰ 0 exige p_k = 0 ou ρ_k = |φ⟩⟨φ|. De fato, se ψ_k ∉ span φ, existe χ ⊥ φ com ⟨χ|ψ_k⟩ ≠ 0, e então ⟨χ|(Y − p_kρ_k)|χ⟩ = −p_k|⟨χ|ψ_k⟩|² < 0.
- Logo p fica suportado numa classe de raios idênticos {k : ρ_k = |φ⟩⟨φ|}, com λ ≥ max_k p_k.
- Pela injetividade fora de {n/4, 3n/4} (ponto duplo V3 da Q1b), essas classes têm tamanho 1 ou 2. O valor do ramo singular é ≥ 1/2, e = 1/2 apenas quando 4 | n, com p = ½ em n/4 e em 3n/4.
- Este ramo **não é excluído**: ele dá o limite P_minimax ≤ 1/2 quando 4 | n, ativo apenas para n = 4, em que 2/n = 1/2. Para n = 1 o ramo singular Y = ρ_0 é ótimo.

**Redução de Bloch do dual [DERIVED].** Com Y = ½(cI + w·σ):

Y − p_k ρ_k = ½((c − p_k)I + (w − p_k b_k)·σ) ⪰ 0 ⟺ c ≥ p_k + |w − p_k b_k|.

Logo

**P_minimax(n) = min_{p∈Δ, w∈ℝ³} max_k [p_k + |w − p_k b_k|].** (B)

Índices com p_k = 0 contribuem com |w| ≤ c, que é a condição Y ⪰ 0.

Pela complementaridade, se E*_k ≠ 0 então c = p_k + |w − p_k b_k|, e E*_k = α_k · ½(I + v_k·σ) com v_k = (p_k b_k − w)/|p_k b_k − w|, quando o denominador é não nulo.

## 7. Reduções e simetrias

**Reflexão antiunitária [DERIVED].**
- Defina o antiunitário U = σ_z K, em que K é a conjugação complexa na base computacional.
- Ação no estado: U|ψ_k⟩ = (cos(θ/2), −e^{−iθ} sin(θ/2)) = |ψ_{−k}⟩, verificação direta.
- Ação nos operadores: T(A) = σ_z Ā σ_z. Para A hermitiana, Ā = Aᵀ, e o vetor de Bloch vai de (x, y, z) a (−x, y, z).

Propriedades de T:
- é linear sobre ℝ no espaço hermitiano;
- preserva o espectro, logo preserva PSD e I;
- Tr(T(A)T(B)) = Tr(AᵀBᵀ) = Tr(AB) para A, B hermitianas.

Não se pressupõe nenhuma simetria unitária física.

**Primal.** Se E é viável, então E′_k = T(E_{−k}) é viável e s_k(E′) = s_{−k}(E). Como min_k s_k é côncavo, E″ = (E + E′)/2 satisfaz min s(E″) ≥ min s(E). Logo existe uma POVM minimax com E_{−k} = T(E_k).

**Dual.** (Y, p) ↦ (T(Y), p_{−k}) preserva a viabilidade e o traço. Pela convexidade de (D), existe um ótimo com p_{−k} = p_k e w_x = 0.

**Limite da redução.** A simetria garante a *existência* de ótimos simétricos. Ela **não** implica que todo ótimo seja simétrico.

**Simetria adicional, apenas em n = 4 [DERIVED].** A rotação unitária de π em torno de y leva (x, y, z) a (−x, y, −z). Ela permuta b_0 ↔ b_2 e fixa b_1 = b_3 = (0, 1, 0). Isso é específico de n = 4 e **não** se generaliza: em geral a curva de Viviani amostrada não é invariante.

## 8. Teoremas e demonstrações

**T1 (equatorial, n ≥ 2) [DERIVED, prova elementar; não depende de literatura].**
- Limite superior: Σ_k Tr(ρ_k E_k) ≤ Σ_k Tr E_k = 2, logo min ≤ 2/n.
- Atingimento: os estados equatoriais têm b_k = (cos θ_k, sin θ_k, 0), e Σ b_k = 0 para n ≥ 2. Logo Σ ρ_k = (n/2)I.
- A POVM E_k = (2/n)ρ_k é válida e dá s_k = 2/n para todo k.
- Portanto P_minimax^eq = 2/n. Para n = 1, o valor é 1.

**T2 (limites gerais para a referência, n ≥ 3) [DERIVED].**
- 4/(3n) ≤ P_minimax(n): é o mínimo da SRM, conforme o corpus.
- P_minimax(n) < P_opt(n) ≤ 2/n.
- Estrita: a igualdade exigiria uma POVM de ótimo médio com min = média, isto é, com acertos iguais. A POVM de ótimo médio é única (Q1b) e não tem acertos iguais: há zeros para n ≥ 4 e os valores ≈ 0,884 e 0,505 para n = 3.
- Para n ≥ 4 a desigualdade estrita também decorre de (B) com p uniforme, cujo valor é P_opt.

**T3 (colisão, 4 | n) [DERIVED].** s_{n/4} + s_{3n/4} = Tr ρ_{n/4}(E_{n/4} + E_{3n/4}) ≤ 1, logo P_minimax ≤ 1/2. Para n ≥ 8 o limite já é dominado por 2/n.

**T4 (n = 4) [DERIVED]. P_minimax(4) = 4/9. A POVM minimax é única.** A prova está na seção 10. Para comparação: 4/(3n) = 1/3 e P_opt = 1/2.

**T5 (n = 1, 2) [DERIVED].**
- n = 1: {I}, valor 1.
- n = 2: ψ_0 = |0⟩ e ψ_1 = −|1⟩ são ortogonais. {|0⟩⟨0|, |1⟩⟨1|} dá 1 a ambos.
- Unicidade em n = 2: s_0 = 1 força ⟨0|E_1|0⟩ = 0, logo E_1 ∝ |1⟩⟨1|. Simetricamente para E_0. A POVM é única.

## 9. Casos particulares

| n | P_minimax | Situação |
|---|---|---|
| 1 | 1 | DERIVED |
| 2 | 1 | DERIVED, POVM única |
| 3 | ∈ [0,52950, 0,60616] | DERIVED, limites; valor exato em aberto |
| 4 | 4/9 ≈ 0,4444 | DERIVED, exato, POVM única |
| 5 | ∈ [4/15, P_opt(5) ≈ 0,396449) | DERIVED, apenas limites |
| 7 | ∈ [4/21, ≈ 0,285019) | DERIVED, apenas limites |
| 8 | ∈ [1/6, 1/4) | DERIVED, apenas limites |

Para n = 7 o limite superior é P_opt(7) = (1 + R_7)/7.

**n = 3: limite inferior.** O acerto SRM do endereço 0 vale (1 + a)²/3 ≈ 0,8293. O dos endereços 1 e 2 vale (1/3)(1 + a − (1 − a)·3/4)² ≈ 0,5295. A média ≈ 0,6294 coincide com o valor SRM registrado no corpus (0,629452).

**n = 3: limite superior.** É um certificado dual explícito, apresentado na seção 10.

**Paridade.** Para n par, P_opt = 2/n coincide com o teto de qubit. Ainda assim, o exemplo n = 4 mostra minimax estritamente menor. A paridade não decide o minimax como decide o ótimo médio. Isso é uma observação, não um teorema geral.

## 10. Certificados

**n = 4, dual.** Tome p = (1/6, 1/3, 1/6, 1/3), w = (0, 2/9, 0), c = 4/9, isto é, Y = ½((4/9)I + (2/9)σ_y). Verificação de cada restrição de (B):
- k = 0 e k = 2: 1/6 + |(0, 2/9, ∓1/6)| = 1/6 + √(4/81 + 1/36) = 1/6 + 5/18 = 4/9.
- k = 1 e k = 3: 1/3 + |w − (1/3)e_y| = 1/3 + 1/9 = 4/9.
- Y ⪰ 0: |w| = 2/9 ≤ 4/9.

**Origem do certificado.** O dual foi obtido minimizando (B) na família simétrica (seção 7) com w = (0, w, 0) e p = (a, b, a, b), 2a + 2b = 1. Igualar os dois ramos dá c(s) = 2/9 + 2s/9 + 1/(18s), com s = 1 − 3a, minimizado em s = ½. A otimalidade global, porém, decorre apenas do primal abaixo e da dualidade fraca.

**n = 4, primal.** As direções de núcleo são v_0 = (0, −4/5, 3/5), v_2 = (0, −4/5, −3/5) e v_1 = v_3 = e_y. A POVM é:
- E_0 = (5/9)·½(I + v_0·σ);
- E_2 = (5/9)·½(I + v_2·σ);
- E_1 = E_3 = (4/9)|ψ_1⟩⟨ψ_1|, com |ψ_1⟩ ∝ (|0⟩ + i|1⟩)/√2.

Verificações:
- Completude: Σα = 2·(5/9) + 2·(4/9) = 2. Componente y: 2(5/9)(−4/5) + 2(4/9) = 0. Componente z: cancela.
- Acertos: s_0 = (5/9)(1 + 3/5)/2 = 4/9 = s_2, e s_1 = s_3 = 4/9.
- Os valores primal e dual coincidem em 4/9, logo o par é ótimo. ∎

**Unicidade da POVM em n = 4.**
- Contra este dual, com p_k > 0 para todo k, qualquer POVM minimax satisfaz (★) com igualdade.
- Então E_k ∝ ½(I + v_k·σ), e cada acerto é igual a 4/9.
- Os acertos fixam os pesos: α_0 = α_2 = 5/9 e β_1 = β_3 = 4/9.
- A POVM é única.

**O que não está estabelecido.** A unicidade do dual (p, Y) **não** foi demonstrada. A unicidade da POVM não a implica.

**Leitura.** Os endereços colidentes 1 e 3 compartilham o mesmo efeito, com acerto 4/9 cada. A colisão não reduz o minimax abaixo do limite de T3 em n = 4, mas força a divisão do efeito.

**n = 3, dual (limite superior rigoroso).** Tome p = (1/5, 2/5, 2/5) e w = (0, 1/4, −1/10). Com b_1 = (−√3/4, 3/4, −1/2):
- |w − (2/5)b_1|² = 3/100 + 1/400 + 1/100 = 17/400;
- |w − (1/5)e_z|² = 1/16 + 9/100 = 61/400.

Logo c = max(1/5 + √61/20, 2/5 + √17/20) = 2/5 + √17/20 ≈ 0,60616. Também |w| < c. Portanto P_minimax(3) ≤ 2/5 + √17/20.

Os parâmetros vieram de busca manual. Não se afirma otimalidade.

## 11. Limites e assintótica

- **Ordem de grandeza.** Para n ≥ 3: 4/3 ≤ n·P_minimax(n) < n·P_opt(n) ≤ 2. Logo P_minimax = Θ(1/n) [DERIVED].
- **Ponto conhecido.** Em n = 4, n·P = 16/9 ≈ 1,778.
- **Em aberto.** A existência de lim n·P_minimax(n) e seu valor ficam em aberto.
- **HYPOTHESIS, não demonstrada.** Que lim sup n·P_minimax < 2, isto é, que o déficit minimax em relação a 2/n seja de ordem 1/n. Isso contrastaria com o déficit médio de ordem n⁻⁵ da Q1b. A motivação é que os estados próximos de b ≈ (0, 1, 0) são quase idênticos e concentrados, mas isso não é prova.
- **Igualdades versus desigualdades.** São igualdades apenas os valores de n = 1, 2, 4 e o caso equatorial. Todas as demais afirmações quantitativas são desigualdades.

## 12. Comparação

| Grandeza (n ≥ 3) | Referência | Equatorial |
|---|---|---|
| Ótimo médio | 2/n (par); (1 + R_n)/n (ímpar) | 2/n |
| Minimax | [4/(3n), P_opt); 4/9 em n = 4 | 2/n (T1) |
| χ (Holevo) | ≈ 0,8113 bit (corpus) | 1 bit |
| Informação acessível | NOT TESTED | NOT TESTED |

**Conclusões da comparação:**
- Para n par ≥ 4, as codificações empatam no acerto médio, mas a equatorial é estritamente superior no minimax. Em n = 4: 1/2 contra 4/9.
- A fidelidade adjacente não determina o minimax.
- Fourier e lattice são ortonormais (minimax 1) e escapam a esta comparação de qubit. A colisão da referência não se transfere a eles.

## 13. Implicações para endereçamento

**Implicações derivadas [DERIVED]:**
- A POVM de ótimo médio é inadequada para garantir recuperação por endereço.
- A POVM minimax de n = 4 atende todos os endereços com 4/9, ao custo de 1/18 no acerto médio em relação a 1/2.

**Hipóteses de aplicação [HYPOTHESIS]:**
- Em requisitos de equidade, a codificação equatorial é preferível entre as de qubit.
- Endereços colidentes (4 | n) devem ser evitados se a identificação individual for necessária.

**Não há** afirmação de segurança, vantagem quântica, hardware ou TRL. Não há relação demonstrada com a composição de quantizadores.

## 14. Questões abertas

1. Valor exato de P_minimax(3). Uma possível rota é resolver as condições de complementaridade da seção 6 com p simétrico.
2. Valores exatos de P_minimax para n = 5, 7, 8 e o caso geral, incluindo uma possível dependência de paridade.
3. Suporte da prior menos favorável: p* > 0 em todos os índices? Há igualação total dos acertos em geral?
4. Unicidade do dual em n = 4 e, em geral, unicidade da POVM minimax.
5. Existência e valor de lim n·P_minimax.
6. Versões com restrição de equidade P(k|k) ≥ τ e a fronteira de Pareto entre média e mínimo.

## 15. Protocolo Q2b (proposto, não iniciado)

**1. Solvers independentes.**
- Resolver (P) e (D) como SDPs complexos hermitianos, sem ponto inicial analítico nem suporte imposto. Proposta: CVXPY com Clarabel e um segundo solver.
- Resolver também a formulação de Bloch (B) como SOCP, rotulada como dependente da redução.
- Grade: n = 1…32, 63, 64, 65.

**2. Certificados exatos.**
- Verificar em aritmética racional ou algébrica os pares de n = 4 (valor 4/9) e o dual de n = 3.
- Esses pares servem de testes de regressão.

**3. Resíduos a registrar.**
- Completude (norma espectral).
- Menor autovalor primal.
- Folga dual min eig(Y − p_k ρ_k).
- Gap.
- Complementaridade ‖(Y − p_kρ_k)E_k‖_F.
- Dispersão dos acertos no suporte de p.

**4. Tolerâncias pré-definidas.**
- 10⁻¹² para certificados analíticos.
- 10⁻⁹ para soluções de solver, após reparo de viabilidade como na Q1b.
- Intervalo [primal reparado, dual reparado] com largura ≤ 10⁻⁷ para declarar "resolvido".

**5. Controles negativos (devem falhar).**
- Afirmar 1/2 para n = 4.
- Afirmar 2/n para n = 4.
- Usar uma POVM com peso perturbado.
- Usar um dual com p não normalizada.
- Afirmar 2/n − ε para a equatorial.

**6. Evidência reproduzível.**
- Manifesto com hashes, versões, plataforma e parâmetros.
- Separar status do solver, concordância de valor e critério de resolução.
- Não usar valores numéricos como prova.

## 16. Limitações e originalidade

- Todas as derivações são desta chamada e não foram revisadas pelo autor. Nenhum cálculo numérico foi executado. Os valores decimais foram obtidos à mão e são aproximados.
- **LITERATURE-SUPPORTED:** apenas os fatos-padrão de dualidade de Slater e o teorema minimax. Nenhuma referência específica sobre discriminação minimax foi consultada nesta chamada, e nenhuma é citada como conferida.
- A originalidade bibliográfica está pendente. Resultados como P_minimax(4) = 4/9 podem existir na literatura. Não se reivindica prioridade nem novidade.

**Classificação das evidências:**
- OBSERVED: somente o que vem dos registros da Q1b.
- DERIVED: seções 6 a 11.
- HYPOTHESIS: seções 11 e 13.
- NOT TESTED: informação acessível, Q2b, hardware.

## 17. Conclusão

**Resultados estabelecidos:**
- O problema minimax tem dualidade forte, com P_minimax = min_p P_opt(p).
- Ele se reduz à forma de Bloch (B), com ótimos simétricos sob a reflexão antiunitária σ_z K.
- Há resolução exata para n = 1, 2 e 4. Em n = 4, P_minimax = 4/9, com POVM única e acertos igualados.
- Há limites rigorosos para n = 3 e para o caso geral: 4/(3n) ≤ P_minimax < P_opt ≤ 2/n.
- Na equatorial, P_minimax = 2/n, o que torna a equatorial estritamente superior no critério equitativo para n = 4.

**Em aberto:** a fórmula geral, os casos n = 3, 5, 7, 8 e a assintótica fina.

A campanha Q2b está apenas proposta. A ratificação científica cabe a Guilherme Gonçalves Machado.

HALE_Q2_DOCUMENT_COMPLETE